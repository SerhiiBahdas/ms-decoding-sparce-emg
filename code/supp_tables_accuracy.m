%% S1 Table to S4 Table. Participant-level and repetition-level accuracy, decoder settings, template of another task
% Data files: data/fig06_phase_rmse.mat, data/fig07_predicted_distal.mat, data/fig08_predicted_proximal.mat,
%             data/sensitivity_phase_rmse.mat, data/template_mismatch.mat
%
% S1 Table. Phase-decoding error (RMSE, n.u.) for every channel configuration, participant and
%   task: number of repetitions, median with its 95% confidence interval (percentile bootstrap,
%   10,000 resamples of the repetitions, fixed seed), first and third quartile, mean, s.d.,
%   minimum and maximum. Rows labelled "subjects 1-3 pooled" give the pooled values quoted in the
%   Results. The last four columns give the number of movements, median and quartiles when the
%   repetitions that were excluded during standardization of the repetition count are included.
% S2 Table. Accuracy of the reconstructed muscle activity in the unobserved participant
%   (subject 4), computed for each of the 25 repetitions separately. For every muscle and task
%   the table lists the median with its 95% confidence interval (percentile bootstrap, 10,000
%   resamples of the repetitions, fixed seed), quartiles, mean and s.d. of the per-repetition
%   correlation coefficient r and RMSE, next to the r and RMSE of the mean traces shown in
%   Figs 7 and 8.
%   A repetition has no r when the measured or the predicted trace is constant; n_r counts the
%   repetitions that entered the summary of r.
% S3 Table. Phase-decoding error under varied decoder settings. One setting is changed at a time:
%   packet duration, decoding window, template search segment, sampling interval of window and
%   template, and a one-packet delay of the output. For every setting the table lists the median
%   and quartiles of the per-repetition RMSE, pooled over the three tasks, for subjects 1-3 and
%   for subject 4 and for each channel configuration.
% S4 Table. Decoding with the template of another task. Every test trial was decoded with the
%   template and the scaling factors of each of the three tasks. Sheet "phase" lists, for every
%   channel configuration, participant, performed task and template task, the median and
%   quartiles of the per-repetition phase RMSE. Sheet "muscle activity" lists, for every
%   reconstructed muscle of subject 4, performed task and template task, the median and
%   quartiles of the per-repetition r and RMSE between the measured activity and the activity
%   read from the template that the decoder was given. The columns that end in
%   _template_alone give the medians when the template was exchanged and the EMG kept the
%   scaling factors of the performed task.
% The tables are written to output/ as CSV and as S1_Table.xlsx to S4_Table.xlsx (S4 Table has
% two sheets and two CSV files).

here   = fileparts(mfilename('fullpath'));
outDir = fullfile(here, 'output');
if ~exist(outDir, 'dir'), mkdir(outDir); end
q = @(v, p) quantile_linear(v, p);

%% ------------------------------------------------------------------ S1 Table
S = load(fullfile(here, 'data', 'fig06_phase_rmse.mat'));
T = struct2table(S.rmse);
Q = load(fullfile(here, 'data', 'sensitivity_phase_rmse.mat'));
A = struct2table(Q.all_repetitions);       % every movement, excluded repetitions included
rng(1, 'twister');                         % fixed seed for the bootstrap of the median
configs  = {'all', 'proximal', 'distal'};
cfgLabel = {'all 15 muscles', 'proximal muscles only', 'distal muscles only'};
tasks    = {'grasp', 'grip', 'pronate'};
groups   = {'subject 1', 2; 'subject 2', 3; 'subject 3', 5; 'subjects 1-3 pooled', [2 3 5]; 'subject 4 (unobserved)', 1};
rows = {};
for ic = 1:numel(configs)
    for ig = 1:size(groups, 1)
        for it = 1:numel(tasks)
            k = strcmp(T.config, configs{ic}) & ismember(T.subject_id, groups{ig, 2}) & strcmp(T.task, tasks{it});
            v = double(T.rmse(k));
            w = double(A.rmse(strcmp(A.config, configs{ic}) & ismember(A.subject_id, groups{ig, 2}) & strcmp(A.task, tasks{it})));
            ci = median_ci(v, 10000);
            rows(end + 1, :) = {cfgLabel{ic}, groups{ig, 1}, tasks{it}, numel(v), median(v), ci(1), ci(2), ...
                                q(v, 0.25), q(v, 0.75), mean(v), std(v), min(v), max(v), ...
                                numel(w), median(w), q(w, 0.25), q(w, 0.75)}; %#ok<SAGROW>
        end
    end
end
S1 = cell2table(rows, 'VariableNames', {'channels_used', 'participant', 'task', 'n_repetitions', ...
    'median', 'median_CI95_low', 'median_CI95_high', 'Q1', 'Q3', 'mean', 'sd', 'min', 'max', ...
    'n_with_excluded', 'median_with_excluded', 'Q1_with_excluded', 'Q3_with_excluded'});
S1{:, [5:13, 15:17]} = round(S1{:, [5:13, 15:17]}, 3);
writetable(S1, fullfile(outDir, 'S1_Table.csv'));
write_xlsx(S1, fullfile(outDir, 'S1_Table.xlsx'));
fprintf('\nS1 Table. Phase-decoding RMSE (n.u.) by channel configuration, participant and task\n');
disp(S1);
pooled = S1(strcmp(S1.participant, 'subjects 1-3 pooled') | strcmp(S1.participant, 'subject 4 (unobserved)'), :);
single = S1(~strcmp(S1.participant, 'subjects 1-3 pooled'), :);
fprintf('medians, subjects 1-3 pooled or subject 4: %.3f to %.3f\n', min(pooled.median), max(pooled.median));
fprintf('medians of the single participants:       %.3f to %.3f\n', min(single.median), max(single.median));
s4 = S1(strcmp(S1.participant, 'subject 4 (unobserved)') & ~strcmp(S1.channels_used, 'all 15 muscles'), :);
fprintf('medians of subject 4, reduced channel sets: %.3f to %.3f\n', min(s4.median), max(s4.median));
fprintf('largest change of a median when the excluded repetitions are included (pooled or subject 4): %.3f\n', ...
        max(abs(pooled.median_with_excluded - pooled.median)));
fprintf('largest median with the excluded repetitions included (pooled or subject 4): %.3f\n', max(pooled.median_with_excluded));

%% ------------------------------------------------------------------ S2 Table
sets = {'fig07_predicted_distal',   'distal muscle predicted from proximal EMG (Fig 7)';
        'fig08_predicted_proximal', 'proximal muscle predicted from distal EMG (Fig 8)'};
paperName = containers.Map( ...
    {'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT', 'ADP'}, ...
    {'DeltA',  'DeltM',  'DeltP',  'BicSh',  'BicLo',  'TriLat',  'APB'});   % database name -> manuscript name
rows = {};
rng(2, 'twister');                         % fixed seed for the bootstrap of the medians
for is = 1:size(sets, 1)
    D = load(fullfile(here, 'data', [sets{is, 1} '.mat']));
    for im = 1:numel(D.muscles)
        name = D.muscles{im};
        label = name;
        if isKey(paperName, name), label = paperName(name); end
        for it = 1:numel(tasks)
            M = double(D.measured.(tasks{it}).(name));
            P = double(D.predicted.(tasks{it}).(name));
            nRep = size(M, 2);
            r = nan(nRep, 1); e = nan(nRep, 1);
            for k = 1:nRep
                e(k) = sqrt(mean((M(:, k) - P(:, k)).^2));
                if std(M(:, k)) > 0 && std(P(:, k)) > 0
                    c = corrcoef(M(:, k), P(:, k)); r(k) = c(1, 2);
                end
            end
            c = corrcoef(mean(M, 2), mean(P, 2));
            rv = r(~isnan(r));
            ciR = median_ci(rv, 10000);
            ciE = median_ci(e, 10000);
            rows(end + 1, :) = {sets{is, 2}, label, tasks{it}, nRep, numel(rv), ...
                median(rv), ciR(1), ciR(2), q(rv, 0.25), q(rv, 0.75), mean(rv), std(rv), ...
                median(e), ciE(1), ciE(2), q(e, 0.25), q(e, 0.75), mean(e), std(e), ...
                c(1, 2), sqrt(mean((mean(M, 2) - mean(P, 2)).^2))}; %#ok<SAGROW>
        end
    end
end
S2 = cell2table(rows, 'VariableNames', {'prediction', 'muscle', 'task', 'n_repetitions', 'n_r', ...
    'r_median', 'r_median_CI95_low', 'r_median_CI95_high', 'r_Q1', 'r_Q3', 'r_mean', 'r_sd', ...
    'RMSE_median', 'RMSE_median_CI95_low', 'RMSE_median_CI95_high', 'RMSE_Q1', 'RMSE_Q3', 'RMSE_mean', 'RMSE_sd', ...
    'r_of_mean_traces', 'RMSE_of_mean_traces'});
S2{:, 6:end} = round(S2{:, 6:end}, 3);
writetable(S2, fullfile(outDir, 'S2_Table.csv'));
write_xlsx(S2, fullfile(outDir, 'S2_Table.xlsx'));
fprintf('\nS2 Table. Per-repetition accuracy of reconstructed muscle activity, subject 4\n');
disp(S2);
fprintf('per-repetition median r:    range %.2f to %.2f, median across muscle-task pairs %.2f\n', ...
    min(S2.r_median), max(S2.r_median), median(S2.r_median));
fprintf('per-repetition median RMSE: range %.2f to %.2f, median across muscle-task pairs %.2f\n', ...
    min(S2.RMSE_median), max(S2.RMSE_median), median(S2.RMSE_median));
fprintf('mean-trace r:               range %.2f to %.2f\n', min(S2.r_of_mean_traces), max(S2.r_of_mean_traces));
fprintf('mean-trace RMSE:            range %.2f to %.2f\n', min(S2.RMSE_of_mean_traces), max(S2.RMSE_of_mean_traces));
fprintf('repetitions without r (constant trace): %d of %d\n', sum(S2.n_repetitions - S2.n_r), sum(S2.n_repetitions));
fprintf('median across muscle-task pairs of the mean-trace values: r %.2f, RMSE %.2f\n', ...
    median(S2.r_of_mean_traces), median(S2.RMSE_of_mean_traces));
cr = corrcoef(avg_rank(S2.r_median), avg_rank(S2.r_of_mean_traces));
ce = corrcoef(avg_rank(S2.RMSE_median), avg_rank(S2.RMSE_of_mean_traces));
fprintf('Spearman correlation between per-repetition medians and mean-trace values: r %.2f, RMSE %.2f (n = %d pairs)\n', ...
    cr(1, 2), ce(1, 2), height(S2));

%% ------------------------------------------------------------------ S3 Table
G = struct2table(Q.sens);
P = struct2table(Q.settings_table);
grp  = {'subjects1to3', [2 3 5]; 'subject4', 1};
rows = {};
names = {'setting', 'packet_ms', 'window_ms', 'segment_ms', 'sampling_interval_ms', 'template_samples', 'output_delay_packets'};
for is = 1:height(P)
    row = {P.setting{is}, P.packet_ms(is), P.window_ms(is), P.segment_ms(is), ...
           round(1000 * P.subsampling(is) / 1925.925926, 1), P.template_samples(is), P.output_delay_packets(is)};
    for ig = 1:size(grp, 1)
        for ic = 1:numel(configs)
            v = double(G.rmse(strcmp(G.setting, P.setting{is}) & strcmp(G.config, configs{ic}) & ismember(G.subject_id, grp{ig, 2})));
            row = [row, {round(median(v), 3), round(q(v, 0.25), 3), round(q(v, 0.75), 3)}]; %#ok<AGROW>
            if is == 1
                names = [names, strcat(grp{ig, 1}, '_', configs{ic}, {'_median', '_Q1', '_Q3'})]; %#ok<AGROW>
            end
        end
    end
    rows(end + 1, :) = row; %#ok<SAGROW>
end
S3 = cell2table(rows, 'VariableNames', names);
writetable(S3, fullfile(outDir, 'S3_Table.csv'));
write_xlsx(S3, fullfile(outDir, 'S3_Table.xlsx'));
fprintf('\nS3 Table. Phase-decoding RMSE (n.u., median over repetitions and tasks) under varied decoder settings\n');
disp(S3(:, [1, 8:3:end]));

%% ------------------------------------------------------------------ S4 Table
X  = load(fullfile(here, 'data', 'template_mismatch.mat'));
PH = struct2table(X.phase);
AC = struct2table(X.activity);
yn = {'no', 'yes'};
rows = {};
for ic = 1:numel(configs)
    for ig = 1:size(groups, 1)
        for it = 1:numel(tasks)
            for iy = 1:numel(tasks)
                k = strcmp(PH.config, configs{ic}) & ismember(PH.subject_id, groups{ig, 2}) & ...
                    strcmp(PH.task, tasks{it}) & strcmp(PH.template_task, tasks{iy});
                v = double(PH.rmse(k));
                w = double(PH.rmse_scaling_of_performed_task(k));
                rows(end + 1, :) = {cfgLabel{ic}, groups{ig, 1}, tasks{it}, tasks{iy}, yn{1 + (it == iy)}, numel(v), ...
                                    median(v), q(v, 0.25), q(v, 0.75), median(w)}; %#ok<SAGROW>
            end
        end
    end
end
S4a = cell2table(rows, 'VariableNames', {'channels_used', 'participant', 'performed_task', 'template_task', ...
    'template_of_performed_task', 'n_repetitions', 'median', 'Q1', 'Q3', 'median_template_alone'});
S4a{:, 7:10} = round(S4a{:, 7:10}, 3);

predLabel = containers.Map({'proximal', 'distal'}, {sets{1, 2}, sets{2, 2}});
rows = {};
decoded = unique(AC.decoded_from, 'stable');
for id = 1:numel(decoded)
    names = unique(AC.muscle(strcmp(AC.decoded_from, decoded{id})), 'stable');
    for im = 1:numel(names)
        label = names{im};
        if isKey(paperName, label), label = paperName(label); end
        for it = 1:numel(tasks)
            for iy = 1:numel(tasks)
                k = strcmp(AC.decoded_from, decoded{id}) & strcmp(AC.muscle, names{im}) & ...
                    strcmp(AC.task, tasks{it}) & strcmp(AC.template_task, tasks{iy});
                r = AC.r(k); r = r(~isnan(r)); e = AC.rmse(k);
                r2 = AC.r_scaling_of_performed_task(k); r2 = r2(~isnan(r2)); e2 = AC.rmse_scaling_of_performed_task(k);
                rows(end + 1, :) = {predLabel(decoded{id}), label, tasks{it}, tasks{iy}, yn{1 + (it == iy)}, sum(k), numel(r), ...
                                    median(r), q(r, 0.25), q(r, 0.75), median(e), q(e, 0.25), q(e, 0.75), ...
                                    median(r2), median(e2)}; %#ok<SAGROW>
            end
        end
    end
end
S4b = cell2table(rows, 'VariableNames', {'prediction', 'muscle', 'performed_task', 'template_task', ...
    'template_of_performed_task', 'n_repetitions', 'n_r', 'r_median', 'r_Q1', 'r_Q3', ...
    'RMSE_median', 'RMSE_Q1', 'RMSE_Q3', 'r_median_template_alone', 'RMSE_median_template_alone'});
S4b{:, 8:15} = round(S4b{:, 8:15}, 3);

writetable(S4a, fullfile(outDir, 'S4_Table_phase.csv'));
writetable(S4b, fullfile(outDir, 'S4_Table_muscle_activity.csv'));
file = fullfile(outDir, 'S4_Table.xlsx');
if exist(file, 'file'), delete(file); end
try
    writetable(S4a, file, 'Sheet', 'phase');
    writetable(S4b, file, 'Sheet', 'muscle activity');
catch err
    fprintf('xlsx not written (%s); the CSV files hold the same tables.\n', err.message);
end
fprintf('\nS4 Table. Decoding with the template of another task\n');
fprintf('sheet "phase": %d rows; sheet "muscle activity": %d rows\n', height(S4a), height(S4b));

% Phase. Groups are subjects 1-3 pooled and subject 4, for each task and channel configuration.
g  = S4a(strcmp(S4a.participant, 'subjects 1-3 pooled') | strcmp(S4a.participant, 'subject 4 (unobserved)'), :);
gm = g(strcmp(g.template_of_performed_task, 'yes'), :);
go = g(strcmp(g.template_of_performed_task, 'no'), :);
base = zeros(height(go), 1);
for i = 1:height(go)
    base(i) = gm.median(strcmp(gm.channels_used, go.channels_used{i}) & strcmp(gm.participant, go.participant{i}) & ...
                        strcmp(gm.performed_task, go.performed_task{i}));
end
fprintf('phase RMSE, medians of subjects 1-3 pooled or subject 4 (per task and channel configuration):\n');
fprintf('  template of the performed task: %.3f to %.3f (%d groups)\n', min(gm.median), max(gm.median), height(gm));
fprintf('  template of another task:       %.3f to %.3f (%d comparisons)\n', min(go.median), max(go.median), height(go));
fprintf('  change of the median: %+.3f to %+.3f; higher in %d of %d comparisons, lower in %d\n', ...
        min(go.median - base), max(go.median - base), sum(go.median > base), height(go), sum(go.median < base));
same = strcmp(PH.task, PH.template_task);
fprintf('  all repetitions: median %.3f with the template of the performed task (n = %d), %.3f with the template of another task (n = %d)\n', ...
        median(double(PH.rmse(same))), sum(same), median(double(PH.rmse(~same))), sum(~same));
for ic = 1:numel(configs)
    k1 = strcmp(gm.channels_used, cfgLabel{ic}); k2 = strcmp(go.channels_used, cfgLabel{ic});
    fprintf('  %-22s template of the performed task %.3f to %.3f, of another task %.3f to %.3f, higher in %d of %d comparisons, lower in %d\n', ...
            [cfgLabel{ic} ':'], min(gm.median(k1)), max(gm.median(k1)), min(go.median(k2)), max(go.median(k2)), ...
            sum(go.median(k2) > base(k2)), sum(k2), sum(go.median(k2) < base(k2)));
end
fprintf('  largest difference of a group median between the two variants (template with or without the scaling factors): %.3f\n', ...
        max(abs(go.median - go.median_template_alone)));

% Muscle activity of subject 4. Each muscle and task forms one pair, as in S2 Table.
am = S4b(strcmp(S4b.template_of_performed_task, 'yes'), :);
ao = S4b(strcmp(S4b.template_of_performed_task, 'no'), :);
br = zeros(height(ao), 1); be = zeros(height(ao), 1);
for i = 1:height(ao)
    k = strcmp(am.prediction, ao.prediction{i}) & strcmp(am.muscle, ao.muscle{i}) & strcmp(am.performed_task, ao.performed_task{i});
    br(i) = am.r_median(k); be(i) = am.RMSE_median(k);
end
fprintf('reconstructed activity of subject 4, per-repetition medians of the muscle-task pairs:\n');
fprintf('  template of the performed task: r %.2f to %.2f (median %.2f), RMSE %.2f to %.2f (median %.2f), %d pairs\n', ...
        min(am.r_median), max(am.r_median), median(am.r_median), min(am.RMSE_median), max(am.RMSE_median), median(am.RMSE_median), height(am));
fprintf('  template of another task:       r %.2f to %.2f (median %.2f), RMSE %.2f to %.2f (median %.2f), %d comparisons\n', ...
        min(ao.r_median), max(ao.r_median), median(ao.r_median), min(ao.RMSE_median), max(ao.RMSE_median), median(ao.RMSE_median), height(ao));
fprintf('  r lower in %d of %d comparisons, RMSE higher in %d of %d\n', sum(ao.r_median < br), height(ao), sum(ao.RMSE_median > be), height(ao));
for id = 1:numel(decoded)
    k1 = strcmp(am.prediction, predLabel(decoded{id})); k2 = strcmp(ao.prediction, predLabel(decoded{id}));
    fprintf('  %s: median r %.2f and RMSE %.2f with the template of the performed task, r %.2f and RMSE %.2f with the template of another task\n', ...
            predLabel(decoded{id}), median(am.r_median(k1)), median(am.RMSE_median(k1)), median(ao.r_median(k2)), median(ao.RMSE_median(k2)));
end

%% ------------------------------------------------------------------ helpers
function v = quantile_linear(x, p)
% Quantile by linear interpolation of the sorted sample (no toolbox needed).
x = sort(x(~isnan(x)));
n = numel(x);
if n == 0, v = NaN; return, end
pos = p * (n - 1) + 1;
lo = floor(pos); hi = ceil(pos);
v = x(lo) + (pos - lo) * (x(hi) - x(lo));
end

function ci = median_ci(x, nBoot)
% 95% confidence interval of the median, percentile bootstrap over the repetitions.
x = x(~isnan(x));
n = numel(x);
m = zeros(nBoot, 1);
for b = 1:nBoot
    m(b) = median(x(randi(n, n, 1)));
end
ci = [quantile_linear(m, 0.025), quantile_linear(m, 0.975)];
end

function r = avg_rank(x)
% Ranks with ties given their average rank (Spearman correlation without a toolbox).
x = x(:); [xs, order] = sort(x); r = zeros(size(x)); i = 1;
while i <= numel(xs)
    j = i;
    while j < numel(xs) && xs(j + 1) == xs(i), j = j + 1; end
    r(order(i:j)) = (i + j) / 2;
    i = j + 1;
end
end

function write_xlsx(T, file)
if exist(file, 'file'), delete(file); end
try
    writetable(T, file);
catch err
    fprintf('xlsx not written (%s); the CSV holds the same table.\n', err.message);
end
end
