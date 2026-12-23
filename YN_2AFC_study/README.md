# Main study · YN followed by 2AFC

From the package root run `python run_all.py --study main` or open code/Reproduce.ipynb.

## Inclusion and inputs

Pilots 07–38 used the later design. The inventory covers 32 participants and eight movie parts each. Earlier pilots used a different design and are outside the analysis cohort. Of 256 possible movies-by-participant parts, 255 have viewing recordings. Of 128 participant-by-movie task files, 127 are available.

- Pilots 08 and 13 were excluded for chance-level performance. Thirty participants contribute to the main analysis. The remaining exclusions affect individual movies.
- Prayer for pilot 14 and Guest for pilot 15 were excluded for onset-recording problems. Witness for pilot 16 was excluded for eye-tracking quality. The missing files are Guest part 1 gaze for pilot 15 and the Witness task for pilot 16. Both belong to excluded movies.
- The retained 234 parts use User 0_all_gaze.csv except pilot 26, Guest part 2, where User 1_all_gaze.csv is the confirmed source. Pilot 08, Sprout part 2 also has a User 1 export, included as excluded primary data only. There are no fixation or task-viewing gaze files.

## Timing and trial matching

The main onset table is derived from the movie-start logs. Duplicate identical event records for pilot 22 were resolved once. For pilot 25, both Guest and both Sprout parts lack a matching start log. Their zero-based start rows were recovered by matching the original filtered sequences against the raw measurements. For pilot 37, Prayer part 1, the first sample starts 3.2269514 s after the logged onset. The delay is retained without inventing samples for the missing interval.

Two pilot 18 parts in the archived filtered data end at approximately 496.29 s. The historical cutoff of 496.299 s is reproduced for Sprout part 1 and Witness part 2 even though their nominal durations are 503.868 and 782.476 s. This preserves all target windows for Sprout part 1 and drops Witness segments 54–59 for this pilot. The reason for the historical trim is unconfirmed. The primary files retain the full recorded streams.

Behavior is matched by participant, movie and task trial number to the ordinal annotation segment. Only matched rows are retained before calculating LOO. The historical selections remove Sprout 26 and Prayer 22. Witness 16 is absent from the original main pairwise results even though annotated. Its reason is unconfirmed and it is explicitly listed in metadata/segment_exclusions.csv. Witness 38 is assigned to part 2 at 863.394 s, beyond its 782.476 s duration. The window is empty.

The stimulus crosswalk records comparisons of the historical matching images and task images. Witness matching frames 35–60 correspond to task frames 34–59. The ordinal join already accounts for this. In Sprout the contents for frames 3 and 4 are reversed between the two image sets. The archived trial-number join is preserved. Review the intended stimulus identity before changing alignment. No image assets are supplied.

## Checks

The derived table has 6,004 rows across Guest (870), Prayer (1,537), Sprout (1,950) and Witness (1,647). It includes 90 YN and 46 2AFC nonresponses coded incorrect. The models exclude them, leaving 5,914 YN and 5,958 2AFC trials. The valid signal subsets contain 2,922 signal-present and 2,992 signal-absent trials. The paired-response analysis contains 5,870 trials.

The three supplied analysis-ready files are preserved. The signal-absent file contains the full set of covariates. In the signal-present file only, the two unconditional LOO columns use proportions. Validation converts the corresponding regenerated values for this comparison only. Conditional LOO is expressed as percentages throughout.

Each figure table is saved separately. The archived criterion table uses GS_bin for OVS. Its 120 participant-by-bin records are compared with the regenerated counts, rates, accuracy and criterion values.
