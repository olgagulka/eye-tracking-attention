"""Compare every archived trial field and archived model estimate by key."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from preprocess import TRIAL


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_files(root):
    files = pd.read_csv(root / "FILE_MANIFEST.csv")
    errors = [r.path for r in files.itertuples()
              if not (root/r.path).is_file() or digest(root/r.path) != r.sha256]
    if errors:
        raise RuntimeError(f"Missing or altered files: {errors}")
    print(f"Verified {len(files)} file checksums.")


def compare_trials(base, data, dest):
    x = data.set_index(TRIAL, verify_integrity=True).sort_index()
    if base.name == "2AFC_only_study":
        w = data.loc[data.movie.eq("witness")]
        if not w.source_trial.eq(w.segment_num).all():
            raise ValueError("Witness trial number differs from the gaze segment.")
        cols = ["accuracy","pilot_mean","group_mean","mean_correct_2AFC_LOO"]
        counts = (len(data), len(data.dropna(subset=cols)), len(w), len(w.dropna(subset=cols)))
        if counts != (6170, 5966, 1704, 1603):
            raise ValueError(f"Unexpected control sample sizes {counts}.")
        by_segment = w.groupby("segment_num").agg(
            source_trial=("source_trial","first"), behavioral_target_image=("behavioral_target_image","first"),
            n_behavior=("participant_id","size"), n_with_gaze=("pilot_mean","count"))
        if list(by_segment.index) != list(range(1,60)):
            raise ValueError("Missing Witness segment in the behavioral table.")
        if by_segment.loc[38,"n_with_gaze"] != 0 or by_segment.loc[59,"n_with_gaze"] != 27:
            raise ValueError("Check coverage at Witness segments 38 and 59.")
        by_segment.to_csv(dest/"witness_alignment.csv")
        print("Witness alignment passed for all 59 task numbers.")
    results = []
    for file in sorted((base / "data/analysis_ready").glob("*.csv")):
        ref = pd.read_csv(file).set_index(TRIAL, verify_integrity=True).sort_index()
        if not ref.index.equals(x.index):
            raise ValueError(f"Trial keys differ in {file.name}. "
                             f"{len(ref.index.difference(x.index))} missing, "
                             f"{len(x.index.difference(ref.index))} extra.")
        normalized = x.copy()
        # This particular archival export stores only the two unconditional LOOs as proportions.
        if "with_signal_present_LOO" in file.name:
            normalized[["mean_correct_YN_LOO","mean_correct_2AFC_LOO"]] /= 100
        for key in ref:
            a, b = ref[key], normalized[key]
            if pd.api.types.is_numeric_dtype(a):
                match = np.isclose(a,b,rtol=0,atol=1e-8,equal_nan=True)
                err = (a.astype(float)-b.astype(float)).abs().max()
            else:
                match = (a == b) | (a.isna() & b.isna())
                err = None
            results.append((file.name,key,len(a),int((~match).sum()),err))
    if not results:
        raise ValueError("No trial references found.")
    checks = pd.DataFrame(results,columns=["file","field","n","mismatches","max_abs_error"])
    checks.to_csv(dest/"trial_validation.csv",index=False)
    if checks.mismatches.sum():
        raise ValueError(f"Trial comparison failed. Inspect {dest/'trial_validation.csv'}")
    print(f"Trial validation passed for {len(x):,} keys and {len(checks)} file/column comparisons.")


def compare_models(base, dest):
    checks = []
    for file in sorted((base/"reference_results").glob("fig*.csv")):
        a = pd.read_csv(file).set_index("Predictor",verify_integrity=True).sort_index()
        b = pd.read_csv(dest/file.name).set_index("Predictor",verify_integrity=True).sort_index()
        if not a.index.equals(b.index):
            raise ValueError(f"Predictors differ in {file.name}")
        for key in ["AME","SE","CI_low","CI_high","p_value"]:
            tol = .0005 if key == "p_value" else .00005
            for term in a.index:
                old, new = a.at[term,key], b.at[term,key]
                delta = abs(new-old)
                checks.append((file.stem,term,key,old,new,delta,tol,delta<=tol))
    if not checks:
        raise ValueError("No model references found.")
    tab = pd.DataFrame(checks,columns=["model","term","field","reference","regenerated",
                                        "abs_difference","tolerance","passed"])
    tab.to_csv(dest/"model_validation.csv",index=False)
    diagnostics = pd.read_csv(dest/"model_checks.csv")
    if diagnostics.messages.notna().any() or diagnostics.singular.any() or (diagnostics.optimizer_code!=0).any():
        print("Review fit diagnostics in model_checks.csv before interpreting results.")
    if not tab.passed.all():
        raise ValueError(f"Model results differ. Inspect {dest/'model_validation.csv'}")
    print(f"All {len(tab)} model comparisons passed. Maximum AME difference "
          f"{tab[tab.field=='AME'].abs_difference.max():.3g} in probability units.")


def check_supplement(base,dest):
    ref = pd.read_csv(base/"reference_results/criterion_YN_2x2_IGSxGS.csv").rename(
        columns={"IGS_bin":"IGS","GS_bin":"OVS","H":"Hit","M":"Miss","FA":"False alarm","CR":"Correct rejection"})
    keys = ["participant_id","IGS","OVS"]
    rebuilt = pd.read_csv(dest/"criterion_by_participant.csv").set_index(keys).sort_index()
    ref = ref.set_index(keys).sort_index()
    pd.testing.assert_frame_equal(rebuilt[ref.columns],ref,rtol=0,atol=1e-10,check_dtype=False)
    print(f"Matched all {len(ref)} participant-by-bin records in the original criterion table.")
    keys = ["estimate","SE","p"]
    a, b = [pd.read_csv(d/"signal_interaction.csv").set_index("term") for d in (base/"reference_results",dest)]
    if not a.index.equals(b.index) or not np.allclose(a[keys],b[keys],rtol=0,atol=.0005):
        raise ValueError("The IGS by signal interaction model differs from its reference.")
    print("IGS by signal interaction model passed.")
    switches = pd.read_csv(dest/"FigureS1_table.csv")
    stats = pd.read_csv(dest/"criterion_anova.csv")
    low = pd.read_csv(dest/"S3_notebook_ties_low/criterion_anova.csv")
    observed = [*switches.changed,*switches.total,*stats.F,*low.F]
    expected = [262,92,268,1000,2541,1425,360,1544,.84946170,.33481510,5.01898852,
                .70796142,.39101600,4.83299392]
    # Regression checks from the audited rerun, not independent validation of the choice of split.
    if not np.allclose(observed,expected,rtol=0,atol=1e-6):
        raise ValueError("Check S1 counts and S3 median-split outputs against the reference run.")
    print("S1 counts and both S3 tie conventions passed regression checks.")

