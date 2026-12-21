"""Rebuild trial-level data from run-level gaze and task records."""
from pathlib import Path
import numpy as np
import pandas as pd

RUN = ["participant", "movie", "movie_part"]
TRIAL = ["participant_id", "movie", "segment_num"]
TICKS = 10_000_000


def read_part(base, row):
    eye = pd.read_csv(base / "data/primary/eye_tracking" / row.file)
    ticks = eye.tick.to_numpy()
    if len(eye) != row.rows or np.any(np.diff(ticks) < 0):
        raise ValueError(f"Unexpected gaze stream in {row.file}")
    # Where the onset is unavailable, the historical trim is a documented input.
    start = (int(np.argmin(abs(ticks - row.onset_tick))) if pd.notna(row.onset_tick)
             else int(row.first_row))
    if start != row.first_row or ticks[start] != row.first_tick:
        raise ValueError(f"Onset mismatch in {row.file}, computed {start}, expected {row.first_row}")
    if pd.notna(row.onset_tick) and max(0, -row.onset_tick) != row.delay_ticks:
        raise ValueError(f"Unexpected delay in {row.file}")
    t = (ticks[start:] - ticks[start] + row.delay_ticks) / TICKS
    n = np.searchsorted(t, row.trim_seconds, side="right")
    if n != row.keep_rows or n > len(t):
        raise ValueError(f"Duration mismatch in {row.file}: {n} vs {row.keep_rows}")
    raw = eye.iloc[start:start+n][["FPOGX", "FPOGY"]]
    invalid = (raw > 1) | (raw <= 0) | raw.isna()
    xy = raw.mask(invalid).interpolate(limit_direction="both").to_numpy()
    xy[:, 0] *= 1024
    xy[:, 1] = (1 - xy[:, 1]) * 768
    return t[:n], xy, invalid.mean().values


def pair_statistics(traces, movie, segment):
    """Match pair lengths before concatenating x followed by y. Average raw r."""
    keys = sorted(traces)
    lens = np.array([len(traces[k]) for k in keys])
    matrix = np.full((len(keys), len(keys)), np.nan)
    for length in np.unique(lens):
        if length < 2:
            continue
        ix = np.flatnonzero(lens >= length)
        if len(ix) < 2:
            continue
        vectors = np.stack([traces[keys[i]][:length].T.ravel() for i in ix])
        with np.errstate(invalid="ignore"):
            corr = np.corrcoef(vectors)
        local = np.flatnonzero(lens[ix] == length)
        matrix[np.ix_(ix[local], ix)] = corr[local]
        matrix[np.ix_(ix, ix[local])] = corr[:, local]
    np.fill_diagonal(matrix, np.nan)
    total = np.nansum(matrix) / 2
    pairs = np.isfinite(matrix).sum() // 2
    for i, key in enumerate(keys):
        count = np.isfinite(matrix[i]).sum()
        subtotal = np.nansum(matrix[i])
        if count and pairs > count:
            yield (key, movie, segment, subtotal / count, (total-subtotal) / (pairs-count),
                   lens[i], count, pairs-count)


def synchrony(base, manifest, annotations, main, dest, excluded):
    traces, qc = {}, []
    for r in manifest.query("status == 'Retained'").itertuples():
        t, xy, invalid = read_part(base, r)
        pid = int(r.participant[-2:]) if main else r.participant
        a = annotations[(annotations.movie == r.movie) & (annotations.movie_part == r.movie_part)]
        labels = np.zeros(len(t), dtype=int)
        for s in a.itertuples():
            if not main and (r.movie, s.segment_num) in excluded:
                continue
            # Later target windows take precedence when annotation windows overlap.
            mask = (t >= s.match_timestamp_sec - 1.5) & (t <= s.match_timestamp_sec + 1.5)
            labels[mask] = s.segment_num
        for seg in np.unique(labels):
            key = (r.movie, seg)
            if not seg or key in excluded:
                continue
            arr = xy[labels == seg]
            traces.setdefault(key, {})[pid] = arr[np.isfinite(arr).all(axis=1)]
        qc.append((r.participant, r.movie, r.movie_part, len(t), t[0], t[-1], *invalid))
    pd.DataFrame(qc, columns=RUN+["n", "first_s", "last_s", "invalid_x", "invalid_y"]).to_csv(
        dest / "gaze_qc.csv", index=False)
    rows = [r for (m, s), v in sorted(traces.items()) for r in pair_statistics(v, m, s)]
    sync = pd.DataFrame(rows, columns=TRIAL + ["pilot_mean", "group_mean", "samples",
                                              "individual_pairs", "other_pairs"])
    sync.to_csv(dest / "synchrony.csv", index=False)
    return sync[TRIAL + ["pilot_mean", "group_mean"]]


def behavior(base, manifest, annotations, main, dest, excluded):
    tables = []
    for f in sorted((base / "data/primary/behavior").glob("*.csv")):
        participant, movie = f.stem.rsplit("_", 1)
        b = pd.read_csv(f)
        b["participant"], b["movie"] = participant, movie
        b["participant_id"] = int(participant[-2:]) if main else participant
        tables.append(b)
    b = pd.concat(tables, ignore_index=True)
    rt = b.final_choice_s - b.stim_onset_afc_s
    if main:
        b["YN_RT"] = b.response_occlusion_time_s - b.stim_onset_yn_s
        b["AFC_RT"] = rt
        b["segment_num"] = b.trial
        keep = ["correct_response_occlusion", "correct_response", "response_occlusion",
                "final_choice", "target_on_left", "occluded_image", "YN_RT", "AFC_RT"]
    else:
        b["responded"] = b.final_choice.isin(["left", "right"])
        b["response_time_seconds"] = rt.where(b.responded & (rt > 0))
        b["rt_qc_flag"] = np.select([~b.responded, rt < .1], ["no_response", "very_fast_lt_0.100s"], "ok")
        b = b.rename(columns={"trial":"source_trial", "image1":"behavioral_target_image",
                              "correct_response":"accuracy"})
        cross = pd.read_csv(base / "metadata/stimulus_crosswalk.csv").rename(
            columns={"behavior_image":"behavioral_target_image"})
        # Witness match filenames skip 34. Task filenames do not skip a number.
        # Check the declared crosswalk against the annotation and the task files.
        targets = annotations[["movie","segment_num","target_image"]].copy()
        targets["behavioral_target_image"] = targets["target_image"]
        is_witness = targets.movie.eq("witness")
        nums = targets.loc[is_witness,"segment_num"]
        if set(nums) != set(range(1,60)):
            raise ValueError("Unexpected Witness schedule")
        for seg in range(34,60):
            mask = is_witness & targets.segment_num.eq(seg)
            if targets.loc[mask,"target_image"].item() != f"frame_{seg+1:02d}_witness.jpg":
                raise ValueError(f"Unexpected Witness annotation for segment {seg}")
            targets.loc[mask,"behavioral_target_image"] = f"frame_{seg:02d}_witness.jpg"
        keys = ["movie","segment_num"]
        pd.testing.assert_frame_equal(targets.sort_values(keys).reset_index(drop=True),
                                      cross.sort_values(keys).reset_index(drop=True))
        b = b.merge(cross, on=["movie","behavioral_target_image"], how="left", validate="many_to_one")
        b.loc[b.segment_num.isna()].to_csv(dest / "unmapped_trials.csv", index=False)
        if b.segment_num.isna().any():
            raise ValueError("Task image has no segment. Inspect unmapped_trials.csv.")
        witness = b[b.movie.eq("witness")]
        if not witness.source_trial.eq(witness.segment_num).all():
            raise ValueError("Witness trial numbers and gaze segments differ.")
        if not witness.groupby("participant_id").segment_num.apply(
                lambda x: sorted(x) == list(range(1,60))).all():
            raise ValueError("An available Witness task file is incomplete or duplicated.")
        b["segment_num"] = b.segment_num.astype(int)
        b["segment_id"] = "seg_" + b.segment_num.astype(str)
        b["segment_label"] = "seg_" + b.segment_num.astype(str).str.zfill(2)
        keep = ["movie_part","segment_id","segment_label","source_trial","accuracy",
                "response_time_seconds","responded","rt_qc_flag","final_choice","target_on_left",
                "behavioral_target_image"]
    b = b.merge(annotations[["movie","segment_num","movie_part"]], on=["movie","segment_num"],
                validate="many_to_one", how="left")
    b = b.merge(manifest[RUN + ["status"]], on=RUN, how="left", validate="many_to_one")
    valid = b.status.isin(["Retained", "No synchrony"])
    for movie, seg in excluded:
        valid &= ~((b.movie == movie) & (b.segment_num == seg))
    return b.loc[valid, TRIAL + keep].copy()


def add_loo(b, outcome, label, sums, counts):
    g = b.groupby(["movie","segment_num"])[outcome]
    b[sums] = g.transform("sum")
    b[counts] = g.transform("count")
    b[label] = 100 * (b[sums] - b[outcome]) / (b[counts] - 1).where(b[counts] > 1)


def process(base, dest):
    main = base.name == "YN_2AFC_study"
    dest.mkdir(parents=True, exist_ok=True)
    meta = base / "metadata"
    ann = pd.read_csv(meta / "segment_annotations.csv")
    manifest = pd.read_csv(meta / "recording_manifest.csv").merge(
        pd.read_csv(base / "data/primary/timing_logs/onsets.csv"), on=RUN, validate="one_to_one")
    cuts = pd.read_csv(meta / "segment_exclusions.csv")
    excluded = set(zip(cuts.movie, cuts.segment_num))
    b = behavior(base, manifest, ann, main, dest, excluded)
    sync = synchrony(base, manifest, ann, main, dest, excluded)
    if main:
        b = b.merge(sync, on=TRIAL, validate="one_to_one")
        add_loo(b, "correct_response", "mean_correct_2AFC_LOO", "sum_correct_2AFC", "n_participants")
        add_loo(b, "correct_response_occlusion", "mean_correct_YN_LOO", "sum_correct_YN", "n_participants")
        yn = b.correct_response_occlusion
        valid = b.response_occlusion.isin(["left","right"])
        present = b.response_occlusion.eq("left") == yn.eq(1)
        b["signal_present"] = yn.where(valid & present)
        b["signal_absent"] = yn.where(valid & ~present)
        add_loo(b, "signal_present", "mean_correct_YN_LOO_signal_present", "sum_hits_SP", "n_participants_SP")
        add_loo(b, "signal_absent", "mean_correct_YN_LOO_signal_absent", "sum_CR_SA", "n_participants_SA")
    else:
        add_loo(b, "accuracy", "mean_correct_2AFC_LOO", "total", "n")
        b["n_other_2AFC_LOO"] = b.n - 1
        b = b.drop(columns=["n","total"]).merge(sync, on=TRIAL, how="left", validate="one_to_one")
    b = b.sort_values(TRIAL).reset_index(drop=True)
    b.to_csv(dest / "trials.csv", index=False)
    print(base.name, len(b), "trials,", b.pilot_mean.count(), "with gaze,", b.participant_id.nunique(), "participants")
    return b
