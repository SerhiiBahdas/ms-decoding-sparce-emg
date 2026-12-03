# Dataset and provenance

## What the study recorded

Five healthy adults (database ids 1 to 5; the manuscript uses ids 2, 3, 5 as subjects 1 to 3 and id 1 as subject 4; id 4 was not used) performed three object-transfer tasks (grasp, grip, pronate) in two trials each, of 15 and 30 repetitions. Sixteen Delsys Trigno sensors recorded surface EMG (15 muscles) plus a force-sensitive resistor on the object, with the sensors' accelerometers. Raw recordings, one `_emg_` and one `_acc_` file per trial, sit in per-subject folders (`S01_2024_11_17`, `S02_2024_11_15`, `S03_2024_11_17`, `S04_2024_11_27`, `S05_2024_11_28`; about 0.9 GB).

## The study database (boxsci)

The analysis used the boxsci toolbox (MATLAB, https://github.com/Neural-Engineering-Laboratory/boxsci), which keeps metadata in `dbData.mat` (32 kB) and signals in one file per trial, `S0x_YYYY_MM_DD_TrialN.mat` (35 files, 1.7 GB). Each trial file stores named tables, each a struct with one field per channel:

| Table | Content |
|---|---|
| `emgraw`, `accraw` | raw EMG (1925.9 Hz) and accelerometer (148.15 Hz) |
| `accproc10Hz` | accelerometer low-pass filtered at 10 Hz |
| `emg_smooth_mean300`, `..._thresholded`, `..._rm_outliers`, `..._scaled` | the processing steps of Fig 2 (demean, rectify, smooth, threshold, artifact removal, scaling) |
| `state` | reference phase (`phase`) and the on/off `switch` marking each repetition |
| `refined_state` | the switch signal used to cut repetitions |
| `prediction`, `refined_prediction` | decoded phase with all channels, as stored by the timer-driven implementation |
| `refined_prediction_only_prox`, `refined_prediction_only_dist` | the same with proximal or distal channels only |

Trial types are `GRASP10`, `GRIP10`, `PRONATE10` (first trials, 15 repetitions reduced to 10) and `GRASP25`, `GRIP25`, `PRONATE25` (second trials, 30 reduced to 25), plus `RELAX` (resting baseline). Channel names: `DELT_A`, `DELT_M`, `DELT_P`, `BIC_SH`, `BIC_LO`, `TRI_LAT`, `TRI_LO`, `BRR`, `FCR`, `FDS`, `FCU`, `ECR`, `EDC`, `ECU`, `ADP` (= APB) and `FSR`.

## Regenerating the figure data

Six steps lead from the database to the files in `code/data/`:

```matlab
addpath(genpath('/path/to/boxsci'))
cd pipeline
replay_decoding('/path/to/dbData.mat', '/path/to/trial_files', '../../data/task_templates.mat', '../../data/replay_decoded_phase.mat')
replay_sensitivity('/path/to/dbData.mat', '/path/to/trial_files', '../../data/task_templates.mat', '../../data/sensitivity_phase_rmse.mat')
replay_template_mismatch('/path/to/dbData.mat', '/path/to/trial_files', '../../data/task_templates.mat', '../../data/template_mismatch.mat')
cd ..
export_figure_data('/path/to/dbData.mat', '/path/to/trial_files', '../data/task_templates.mat', '../data/replay_decoded_phase.mat', '../data')
export_s2_fig_data('/path/to/dbData.mat', '/path/to/trial_files', '../data/task_templates.mat', '../data/figS2_workflow_example.mat')
export_repetition_counts('/path/to/dbData.mat', '/path/to/trial_files', '../data/repetition_counts.mat')
```

`replay_decoding.m` builds the task templates from the 75 retained repetitions of the 30-repetition trials of database subjects 2, 3 and 5 and writes `task_templates.mat`. It then replays the raw EMG of every test trial in 14 ms packets, decodes the phase after each packet with all, proximal or distal channels, and writes `replay_decoded_phase.mat`. The replay steps through the samples and uses no timers, so every run gives the same result. `replay_sensitivity.m` repeats the replay with one decoder setting changed at a time and with the excluded repetitions included, and writes `sensitivity_phase_rmse.mat`. `replay_template_mismatch.m` repeats the replay with the template and the scaling factors of each of the three tasks, so that every test trial is also decoded with the template of another task, and writes `template_mismatch.mat`. `export_figure_data.m` combines the decoded phase with the reference phase, the repetition boundaries and the measured activity of the database and writes `fig05_phase_traces.mat`, `fig06_phase_rmse.mat`, `fig07_predicted_distal.mat` and `fig08_predicted_proximal.mat`. `export_s2_fig_data.m` extracts the example drawn in S2 Fig, one repetition for the construction of a template and one packet for the decoding, by running the same processing and decoding functions, and writes `figS2_workflow_example.mat`. It checks that the average of the 75 time-normalized repetitions equals the stored template. `export_repetition_counts.m` counts, for each of the 24 task trials, the movements in the on/off signal (`state`) and those retained after standardization (`refined_state`), and writes `repetition_counts.mat`.

All six need the boxsci toolbox, `dbData.mat` and the 35 trial files. The remaining data files (`fig03ab`, `fig03cde`, `fig09`) were saved by the original pipeline and are included as is.

## Pipeline code

`pipeline/` contains the MATLAB packages used to process the recordings and run the decoder: `+utils` (reformatting, demeaning, moving-average, denoising and scaling), `+tmpsearch` (EMG processing, thresholds, template construction, chunk durations), `+replay` (the packet-by-packet processing and decoding used by `replay_decoding.m`, `replay_sensitivity.m` and `replay_template_mismatch.m`), `+offlinetest` (the timer-driven stream and phase decoder, `dls_decode.m` and `decode_phase_object.m`, which `+replay` follows), `+plotting` and `+delcity` (helpers), with the driver scripts `replay_decoding.m`, `replay_sensitivity.m`, `replay_template_mismatch.m`, `compute_templates.m`, `test_decoding_in_rt.m`, `test_decoding_in_rt_time_tracking.m` (timing data of Fig 9) and `create_on_off_switch_signal.m`, and the filter file they read (`FILTER.mat`, the resting mean, noise threshold and scaling factor of every participant and channel). They are provided for inspection; running them requires the database and the boxsci toolbox.

`+tmpsearch/get_templates.m` averages the pooled repetitions of all template participants.
