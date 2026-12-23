# Data and code for: Attentional engagement selectively modulates subsequent subjective recognition

This package reconstructs the trial tables, model results, figures and supplementary analyses for two studies. The default input is the unfiltered set of gaze measurements and behavioral task records supplied in each study. The two studies use separate participant identifiers and separate pools of viewers.

## How to cite

Article: Gulka, O., Nakamura, T., Cortese, A., Lau, H., & Liu, K. (2026). Attentional engagement selectively modulates subsequent subjective recognition. Unpublished manuscript.

Data and code: Gulka, O., Nakamura, T., Cortese, A., Lau, H., & Liu, K. (2026). Data and code for: Attentional engagement selectively modulates subsequent subjective recognition (Version 1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23208293

Contact: Olga Gulka, olga.gulka@skku.edu

##  control study - aligning stimuli in Witness 

In this revision the 2AFC-only study uses the same ordinal Witness correspondence as the main study for segments 34–59. The movie-matching filenames run from frame 35 to frame 60, while task images run from frame 34 to frame 59. The correction changes which responses are attached to gaze and restores 27 complete cases. It preserves the original gaze windows and participant selections. [Control methods and checks](2AFC_only_study/README.md) describe the independent benchmark.

## Nonresponses are excluded

Trials without a key press within 3 s are now treated as missing in all models and accuracy summaries. Earlier versions counted them as incorrect in Figures 3, 5 and S2. Figures 4, S1 and S3 already excluded them and are unchanged. The archived trial tables still contain every trial. The earlier estimates are kept in each study's reference_results/nonresponses_as_incorrect folder.

## Run the complete analysis

Extract the ZIP, open a terminal in the directory containing this file and follow [environment setup](environment/README.md) for Python and R. With the dependencies available, run

```sh
python run_all.py --verify-files
```

The command checks file hashes, processes each study, compares every archived trial column, fits eight binomial mixed-effects models, creates figures and compares the results with the study-specific reference exports. It writes to a new timestamped directory under outputs. The archived files stay unchanged. No GitHub checkout, computer-specific paths, previous notebook state or network connection is required during analysis.

| Command | Purpose |
| --- | --- |
| python run_all.py --preprocess-only | Rebuild both trial tables and compare them to the four archived CSVs using Python |
| python run_all.py --study main | Main study, including Figures 3, 4 and S1–S3 |
| python run_all.py --study control | Independent control analysis and Figure 5 |
| python run_all.py --from-ready | Start with the archived trial tables and run both downstream analyses |
| python run_all.py --out my_run | Write to a new or empty folder of your choice |

For Jupyter, open either [main](YN_2AFC_study/code/Reproduce.ipynb) or [control](2AFC_only_study/code/Reproduce.ipynb) and run the cells in order. Both notebooks call the same editable scripts in code. The optional checksum check is intended for an unedited copy. Edited analyses may differ from the frozen reference data and trigger a validation error.

## Expected checkpoints

| Study | Primary recordings | Task files | Trial rows | Rows with synchrony | Participants in full task models |
| --- | ---: | ---: | ---: | ---: | ---: |
| [YN and 2AFC](YN_2AFC_study/README.md) | 255 | 127 | 6,004 | 6,004 | 30 |
| [2AFC only](2AFC_only_study/README.md) | 250 | 126 | 6,170 | 5,966 | 32 |

Read each study README before interpreting exclusions and task-to-segment mappings. The control Witness alignment is corrected. The other historical selections are preserved, including known issues that need scientific review. Matching the reference files establishes computational agreement and does not settle those methodological questions.

## Where to look

- **data/primary** contains all rows from selected movie-viewing exports and task files, including available excluded recordings. Only fields needed for this workflow are retained. Ticks are relative to the first recorded sample. Task times are relative to the first trial. The gaze inputs have no smoothing, trimming, interpolation or quality exclusions applied.
- **metadata** contains the run inventory, analysis exclusions, segment times and stimulus crosswalk. Timing and annotation decisions are inputs. Original videos, images, computer paths, calendar dates, absolute system clocks, task-viewing gaze, fixation exports and unused hardware channels are omitted. Matching movie frames to video and acquiring data are outside the reproducible scope. The optional code/extract_primary.py documents extraction from device and task CSVs.
- **data/intermediate** holds example regenerated synchrony and quality-control tables. **data/analysis_ready** holds the original main-study snapshots and corrected control trial table. The default path never substitutes these files for regenerated measurements. It reads snapshots for validation only.
- **reference_results** holds the model estimates used for comparison and the original main-study criterion table. The estimates for Figures 3, 5 and S2 come from the analysis without nonresponses. Those for Figure 4 are the historical exports. Its reproduced subdirectory contains regenerated tables, diagnostics and plots for direct inspection. A new run writes its own versions under outputs.
- **code/preprocess.py** aligns, filters, segments, computes Pearson correlations, links behavior and calculates leave-one-out accuracy. **code/models.R** fits models. **code/figures.py** runs supplementary analyses and saves separate PDF, PNG and CSV files. **code/validate.py** implements the comparisons.
- [Analysis map](ANALYSIS_MAP.csv) links each panel to the data and outputs. [Data dictionary](DATA_DICTIONARY.csv) describes the fields. [Processing details](METHODS.md) explains the transformations. FILE_MANIFEST.csv contains byte counts and SHA-256 checksums for all supplied archive files except itself, this README and the licence files, so these documents can be edited without breaking the checksum check.

## Agreement with the published figures

- **Figures 3, 5 and S2.** These were re-estimated without nonresponses. Manuscript versions made before this change show the earlier estimates.
- **Figure 4.** The regenerated estimates and 95% confidence intervals match the plotted values in the manuscript figure to within 0.001 percentage points. The manuscript version uses different labels and an x-axis from −10 to 10. The code for that layout is not included.
- **Figure 2B.** The Witness example (participant pilot_10) reproduces the individual-to-group series exactly. All models use the METHODS.md definition.
- **Figures 1 and 2A.** These manually composed layouts and movie images are outside this package.

Figure styling can vary slightly across platforms.

## Interpreting verification

Trial validation requires unique matching participant, movie and segment keys, equal missingness and absolute numerical differences no greater than 1e-8. Each model is compared by term to estimates, SEs, confidence limits and p values from the archived export. Tolerances are 0.00005 in probability units and 0.0005 for p values. These are computational tolerances for software and optimizer differences. Consult model_checks.csv as well as model_validation.csv. A warning or changed exclusion deserves review even if rounded results agree. The complete original criterion table is checked separately. Additional regression tests check switch counts and both median-tie rules.

## Data, ethics and licence

Participants are identified only by study codes (pilot_NN in the main study, sub_NN in the control study). The package contains no names, contact details, testing dates, computer paths, videos or images.

The study was approved by the Institutional Review Board of Sungkyunkwan University. Informed consent procedures are described in the associated article. For further information, use the contact under How to cite.

Code (run_all.py, code, environment and the two notebooks) is released under the MIT License (LICENSE-CODE). Data, metadata, reference results and documentation are released under the Creative Commons Attribution 4.0 International licence (LICENSE-DATA).
