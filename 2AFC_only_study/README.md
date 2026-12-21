# Control study · 2AFC only

From the package root run `python run_all.py --study control` or open code/Reproduce.ipynb.

## Inclusion and inputs

There are 32 participants, 250 available movie-viewing recordings out of 256 possible parts, and 126 of 128 possible behavioral files. The two missing task files are Guest and Witness for sub_15. The six missing recordings are listed in metadata/recording_manifest.csv with blank filenames. The User 1 exports for Sprout part 1 of sub_03 and sub_26 were selected by the original source records. Time origins are taken from the recorded system-time movie onsets in the preprocessing records and rebased to each export's first tick.

The status in the recording manifest specifies the historical selection.

| Status | Parts | Treatment |
| --- | ---: | --- |
| Retained | 230 | Eligible for gaze and task processing |
| Excluded part | 19 | Removed by the behavioral preprocessing list across 11 participants |
| No synchrony | 6 | Task data retained, no corresponding part in the saved synchrony results |
| No task file | 1 | Guest part 1 for sub_15 has a recording but no corresponding task file or archived pair results |

The six parts with task data but no historical synchrony are Prayer parts 1 and 2 for sub_05, Guest part 1 for sub_12, Prayer part 2 for sub_13, and Witness part 1 for sub_14 and sub_24. No new quality threshold was inferred. Review these omissions before describing their cause.

## Witness alignment correction

The control study was reprocessed using a consistent mapping across the full movie. The source matching files skip frame 34. The behavioral images use consecutive numbers. Matching and task filenames therefore diverge after segment 33.

| Segment | Movie-matching image number | Task trial and image number |
| --- | ---: | ---: |
| 33 | 33 | 33 |
| 34 | 35 | 34 |
| 35 | 36 | 35 |
| 36 | 37 | 36 |
| 58 | 59 | 58 |
| 59 | 60 | 59 |

The earlier behavioral notebook changed only segment 34. For segments 35–58 this paired each gaze segment with the next trial and left no trial attached to segment 59. The corrected join uses the behavioral image corresponding to the segment number for all 26 segments from 34 through 59. Sprout 26 and Prayer 22 remain excluded. No additional movie, participant, timing or validity decisions have changed.

All 31 available Witness task files contain 59 trials with consecutive image numbers. All map successfully before the prespecified part exclusions. Both studies' task logs use the same target filenames. The file content comparison used the available post-pilot-06 stimulus set, as documented in the main crosswalk. A separate copy of the original acquisition computer's control stimuli was unavailable for byte-level verification.

There are 1,704 retained Witness behavioral rows and 1,603 matched observations. The corrected join restores 27 usable rows at segment 59. Among 624 previously modeled rows whose source trial changed, 236 have a different correctness score. The recorded answers themselves are unchanged. Segment 38 remains in the behavioral data but has no gaze window because its annotated target exceeds the assigned part duration.

## Analysis and validation

Peer accuracy is calculated before the left join to synchrony. Of 6,170 task rows (including 499 nonresponses coded incorrect), 204 lack synchrony. These comprise 177 rows from the six parts above and 27 at Witness 38. The complete-case GLMM uses 5,966 rows from 32 participants. There are 870 matched Guest trials, 1,438 Prayer trials, 2,055 Sprout trials and 1,603 Witness trials.

The analysis-ready CSV is a separate run of the corrected behavioral notebook on the original task exports and study synchrony files. The source_file column containing machine paths has been removed. The default pipeline independently reconstructs the trial data from primary measurements. It verifies all trial keys and 15 non-key fields against the reference. The regenerated witness_alignment.csv lists trial numbers, task images, retained counts and gaze coverage by segment. The unmatched-trial report is empty.

The control reference AMEs were computed in a separate R fit on that corrected notebook output, using the original 0–100 difficulty covariate and accuracy as the response. The portable pipeline estimates the equivalent model on regenerated data with internally standardized difficulty and converts estimates back to the original units. The control benchmark is for numerical comparison of the two routes. It replaces the earlier Figure 5 estimates only in this revision.
