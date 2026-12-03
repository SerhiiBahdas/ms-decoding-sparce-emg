# A phase decoder for reconstructing missing muscle activity

Serhii Bahdasariants and Sergiy Yakovenko

This repository holds the data, the code and the figures of the paper. It lets a reader regenerate every data figure (Figs 3 to 10), every supporting table (S1 to S4 Tables) and every statistic that the paper reports. Figs 1 and 2 and S1 Fig are illustrations with no data behind them. S2 Fig is a workflow diagram drawn with example recordings.

An archived copy of the data and the code is deposited at Zenodo, https://doi.org/10.5281/zenodo.24766034.

## What is where

| Path | Content |
|---|---|
| `code/data/` | The data behind every figure, table and statistic, in 16 MATLAB files. `code/README.md` lists the variables of each file. |
| `code/` | One script per figure, one script for the four supporting tables and one script for the movement counts. Each script reads its data file from `code/data/`, draws the figure or writes the table, and prints the statistics that the paper quotes. |
| `code/output/` | The output of these scripts, kept for comparison. It holds the figure panels as PNG and S1 to S4 Tables as XLSX and CSV. Running the scripts writes the same files again. |
| `figures/` | The figures of the paper, `Fig1.tif` to `Fig10.tif`, `S1_Fig.tif` and `S2_Fig.tif` (RGB, LZW, 600 dpi). |
| `figures/build/` | The Python scripts that draw the published artwork of Figs 4 to 8, Fig 10 and S2 Fig from the same data files. |
| `figures/source/` | The vector versions of the figures (PDF). |
| `code/provenance/` | How the data files were derived from the recordings. It holds the processing and decoding pipeline, the export scripts and a description of the dataset (`DATASET.md`). This part needs the study database, which is not deposited. |
| `CITATION.cff`, `LICENSE` | How to cite the repository, and the licences of the code and the data. |

## How to reproduce the results

Steps 1 to 3 need nothing but this repository. Each script reads only files from `code/data/`.

### Step 1. Figs 3 to 9 and their statistics (MATLAB)

Use MATLAB R2024b or newer. The Statistics and Machine Learning Toolbox provides the Kruskal-Wallis and Tukey-Kramer tests, and the scripts skip these tests when the toolbox is absent.

```matlab
cd code
run_all_figures
```

The run writes Fig3ab, Fig3cde, TMP100 and TMP1000 (Fig 4) and Fig5 to Fig9 as PNG and PDF into `code/output/`. Each script prints the statistics of its figure in the command window. These are the mean and s.d. of the phase RMSE, the lead and lag of the decoded phase, the r and RMSE of every reconstructed muscle, and the processing and decoding times with their percentiles. The run takes about two minutes on a laptop.

### Step 2. Supporting tables and movement counts (MATLAB)

```matlab
supp_tables_accuracy
repetition_counts
```

`supp_tables_accuracy` writes S1_Table to S4_Table as XLSX and CSV into `code/output/` and prints every number that the text quotes from them. `repetition_counts` prints the detected, retained and excluded movements of every trial (Methods, Data exclusion).

### Step 3. Fig 10 and its statistics (Python)

Use Python 3.13.5 with the pinned packages in `code/requirements.txt`. `code/environment.yml` creates the same environment with conda.

```bash
cd code
pip install -r requirements.txt
python fig10_pca_umap.py
```

The script writes `Fig10.pdf`, `Fig10.png` and the overlap matrices into `code/output/`. It prints Bartlett's test, the KMO values, the shared occupancy bins of the PCA and UMAP projections, and the shared bins of the UMAP projection for random seeds 1 to 10. UMAP results depend on the library version, so the published numbers require the pinned versions.

### Step 4. Published artwork (Python, optional)

The scripts in `figures/build/` draw the artwork of Figs 4 to 8, Fig 10 and S2 Fig as it appears in the paper. They read the same data files and need matplotlib, numpy, scipy and Pillow.

```bash
python figures/build/build_fig06.py
```

Each script writes its figure into `figures/` as TIFF and into `figures/source/` as PDF. The scripts are `build_fig04.py`, `build_fig05.py`, `build_fig06.py`, `build_fig07_fig08.py`, `build_fig10.py` and `build_s2_fig.py`.

## Which script and which data file belong to which figure

| Figure or table | Script in `code/` | Data file(s) in `code/data/` | Content |
|---|---|---|---|
| 3a, b | `fig03ab_events.m` | `fig03ab_events.mat` | accelerometer (stored in g, plotted in m/s^2) and contact force (% full scale) of 25 repetitions, reach and return shading from grasp and release times |
| 3c to e | `fig03cde_chunk_durations.m` | `fig03cde_chunk_durations.mat` | chunk durations per subject and task, Kruskal-Wallis and Tukey-Kramer p values |
| 4 | `fig04_templates.m` | `task_templates.mat` | task templates of all 16 recorded channels (TMP1000 is the 1000-sample template of the paper) |
| 5 | `fig05_phase_traces.m` | `fig05_phase_traces.mat` | decoded versus reference phase, 3 channel configurations x 4 subjects |
| 6 | `fig06_phase_rmse.m` | `fig06_phase_rmse.mat` | per-repetition phase RMSE, with the mean and s.d. values of the Results |
| 7, 8 | `fig07_fig08_predicted_activity.m` | `fig07_predicted_distal.mat`, `fig08_predicted_proximal.mat` | measured versus predicted activity of the unobserved participant, with r and RMSE of every panel |
| 9 | `fig09_timing.m` | `fig09_timing_*.mat` | processing and decoding time per 14 ms packet |
| 10 | `fig10_pca_umap.py` | `task_templates.mat` | PCA and UMAP projections of the seven proximal-muscle templates, Bartlett, KMO and shared bins |
| S1 Table | `supp_tables_accuracy.m` | `fig06_phase_rmse.mat`, `sensitivity_phase_rmse.mat` | phase RMSE per participant, task and channel configuration, with the 95% confidence interval of the median, and the values with the excluded repetitions included |
| S2 Table | `supp_tables_accuracy.m` | `fig07_predicted_distal.mat`, `fig08_predicted_proximal.mat` | r and RMSE of the reconstructed activity computed for each repetition, summarized per muscle and task with the 95% confidence interval of the median |
| S3 Table | `supp_tables_accuracy.m` | `sensitivity_phase_rmse.mat` | phase RMSE under varied decoder settings |
| S4 Table | `supp_tables_accuracy.m` | `template_mismatch.mat` | phase RMSE of every test trial, and r and RMSE of the reconstructed activity of Subject 4, when the decoder is given the template of each of the three tasks |
| Methods, Data exclusion | `repetition_counts.m` | `repetition_counts.mat` | movements detected, retained and excluded in each of the 24 task trials (538 detected, 118 excluded) |
| S2 Fig | `figures/build/build_s2_fig.py` | `figS2_workflow_example.mat` | workflow diagram with one example repetition for template construction (Subject 1, BicLo, grasp task) and one example packet for decoding (Subject 4, proximal channels, grasp task) |

`code/data/replay_decoded_phase.mat` holds the decoded phase of every test trial, one value per 14 ms packet. The data files of Figs 5 and 6 were cut from it.

The vector files in `figures/source/` are named as follows. Figs 1 to 3 are `figure1.pdf` to `figure3.pdf`. Figs 4 to 8 and Fig 10 are the files that end in `_regenerated.pdf`. Fig 9 is `figure7.pdf`, S1 Fig is `figure11_S1.pdf` and S2 Fig is `figure_S2.pdf`.

## Names inside the data

The database numbers participants differently from the paper. Database ids 2, 3 and 5 are Subjects 1, 2 and 3 of the paper (the template participants), and database id 1 is Subject 4, the unobserved participant. Trial types that end in 25 are the 30-repetition trials reduced to 25 repetitions, and those that end in 10 are the 15-repetition trials reduced to 10. The database calls the abductor pollicis brevis channel `ADP`, and `FSR` is the force-sensitive resistor. The decoded channel configurations are `all`, `proximal` (7 channels) and `distal` (8 channels).

## Notes on single figures

- Figs 3 and 9 were assembled from the MATLAB panels in a graphics editor, where colours, layout and labels were set. For these two figures the scripts reproduce the content and the numbers, and the artwork differs.
- Figs 4 to 8, Fig 10 and S2 Fig are drawn directly by the scripts in `figures/build/`.
- Fig 10 shows the UMAP projection with random seed 2 (umap-learn 0.5.12), in which no two task templates share an occupancy bin. For seeds 1 to 10 the grasp and grip templates share zero to five bins and neither shares a bin with the pronate template.
- FCR and TriLo are absent from Figs 7 and 8. In the unobserved participant the TriLo recordings of all tasks and the FCR recording of the grip task contained no activity above the noise threshold, as the Methods state.
- The timing data of Fig 9 were recorded with the timer-driven implementation of the decoder in `code/provenance/pipeline/+offlinetest`.

## How the data files were derived

The task templates are the average of the pooled repetitions of the three template participants (75 repetitions per task). The decoded phase comes from a replay of the decoder over the recorded EMG in 14 ms packets (`code/provenance/pipeline/replay_decoding.m`), which returns the same result on every run. `code/provenance/DATASET.md` describes the study database, the pipeline and the export scripts that wrote the files in `code/data/`.

## What is not deposited

The raw Delsys recordings, the per-trial processed data and the study database (`dbData.mat`) are not part of this repository. The only raw signals here are the short excerpts of two repetitions drawn in S2 Fig (`figS2_workflow_example.mat`).

## Citing

Please cite the paper named in the title and the archived record, https://doi.org/10.5281/zenodo.24766034. `CITATION.cff` carries the authors, ORCID iDs and keywords in a machine-readable form, and GitHub shows it under "Cite this repository".

## Licence

Code is released under the MIT licence. Data and figures are released under CC BY 4.0. See `LICENSE`.
