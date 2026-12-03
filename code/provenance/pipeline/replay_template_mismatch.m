function replay_template_mismatch(dbFile, dataDir, templateFile, outFile)
% REPLAY_TEMPLATE_MISMATCH  Decode every test trial with the template of each of the three tasks.
%
%   replay_template_mismatch(dbFile, dataDir, templateFile, outFile)
%
%   dbFile        path to dbData.mat (boxsci study database)
%   dataDir       folder with the 35 trial files
%   templateFile  task templates (code/data/task_templates.mat)
%   outFile       output (code/data/template_mismatch.mat)
%
%   The decoder of the paper receives the template of the task that is performed. This script
%   repeats the deterministic replay of replay_decoding.m and gives the decoder, in turn, the
%   template of each of the three tasks, so that every test trial is decoded once with the
%   template of the performed task and twice with the template of another task. Test trials
%   are the 15-repetition trials of Subjects 1-3 and the 30-repetition trials of Subject 4.
%   The three channel sets of the paper are used (all 15 muscles, 7 proximal, 8 distal).
%
%   A decoder that is given the template of another task also normalizes the EMG with the
%   scaling factor that belongs to that task (Step 6 of Fig 2, one factor per participant,
%   channel and task). The main result therefore exchanges the template together with the
%   scaling factor. A second result exchanges the template alone and keeps the scaling factor
%   of the performed task. The two coincide when the template is that of the performed task.
%
%   Part 1 stores the root-mean-square error between decoded and reference phase of every
%   retained repetition, computed as in export_figure_data.m (Fig 6).
%
%   Part 2 concerns Subject 4. The activity of the muscles that the decoder does not see is
%   read from the template that the decoder was given, at the decoded phase, and compared with
%   the measured activity of each repetition, as in export_figure_data.m (Figs 7 and 8) and
%   supp_tables_accuracy.m (S2 Table): correlation coefficient r and RMSE of the 100-point traces.
%
%   Requires the boxsci toolbox on the path (https://github.com/Neural-Engineering-Laboratory/boxsci).

here = fileparts(mfilename('fullpath'));
addpath(here);
global dbData
S = load(dbFile);
dbData = S.dbData;
dbData.metaFile.sPath(:) = {dataDir};
tables = fieldnames(dbData.metaLoad);
for i = 1:numel(tables)
    dbData.metaLoad.(tables{i})(:) = false;   % force reading from the trial files
end
F = load(fullfile(here, 'FILTER.mat'));
T = load(templateFile);
template = T.TEMPLATE.template;

sSignalList = {'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT', 'TRI_LO', ...
               'BRR', 'FCR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'ADP', 'FSR'};
muscles = sSignalList(1:15);
nRate   = 1925.925926;                 % EMG sampling rate, Hz
nPacket = round(14e-3 * nRate);        % samples per 14 ms packet (27)
nHist   = round(50e-3 * nRate);        % decoding window, samples (96)
nSkip   = 6;                           % subsampling of the decoding window
nSearch = round(150e-3 * nRate / nSkip);   % search segment, template samples (48)
nMA     = 300;                         % moving-average window, samples
nSigLen = 100;                         % samples per repetition for the muscle activity

configs = {'all', 1:15; 'proximal', 1:7; 'distal', 8:15};
tasks   = {'GRASP', 'GRIP', 'PRONATE'};
groups  = {[2 3 5], '10';              % Subjects 1-3, 15-repetition trials
           1,       '25'};             % Subject 4, 30-repetition trials
subjectLabel = containers.Map({2, 3, 5, 1}, {'subject 1', 'subject 2', 'subject 3', 'subject 4 (unobserved)'});
% Muscles read from the template in Subject 4 (the muscles of Figs 7 and 8)
recon = struct('proximal', {{'BRR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'ADP'}}, ...
               'distal',   {{'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT'}});
rmsefun       = @(x, y) sqrt(mean((x(:) - y(:)).^2));
Signal_switch = struct('sTable', 'refined_state', 'sSignal', 'switch');   % retained repetitions
Signal_EMG    = struct('sTable', 'emg_smooth_mean300thresholded_rm_outliers_scaled', 'sSignal', '');

rowsP = {}; rowsA = {};
for ig = 1:size(groups, 1)
    for idSubject = groups{ig, 1}
        sKey = sprintf('S%d', idSubject);
        for it = 1:numel(tasks)
            sTrialType = [tasks{it} groups{ig, 2}];
            idTrial    = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubject), 'idTrial');

            % Processed EMG of the trial with the scaling factor of each task
            X = cell(1, numel(tasks));
            for iy = 1:numel(tasks)
                idTrial25 = getMeta('metaTrial', qry('sTrialType', [tasks{iy} '25'], 'idSubject', idSubject), 'idTrial');
                [X{iy}, sw] = replay.process_trial(idTrial, sKey, sprintf('TRIAL%d', idTrial25), muscles, F, nMA);
            end

            % Reference phase and retained repetitions on the time base of the decoded phase
            nRef  = getSignal(idTrial, struct('sTable', 'state', 'sSignal', 'phase'), []);   nRef(isnan(nRef)) = [];
            bKept = getSignal(idTrial, Signal_switch, []);                                  bKept(isnan(bKept)) = [];
            nSamples = floor(size(X{1}, 2) / nPacket) * nPacket;
            xRef  = linspace(0, 1, numel(nRef));
            xPred = linspace(0, 1, nSamples);
            ref   = interp1(xRef, nRef(:)', xPred);
            kept  = interp1(xRef, bKept(:)', xPred);  kept(kept > 0) = 1;
            a = find(diff([0, kept]) > 0);
            b = find(diff([0, kept]) < 0);

            % Measured activity and repetition boundaries for the reconstruction (Subject 4)
            if idSubject == 1
                tEvent = getEvent(idTrial, Signal_switch, 1, []);  aE = round(tEvent * nRate);
                tEvent = getEvent(idTrial, Signal_switch, 2, []);  bE = round(tEvent * nRate);
                names = [recon.proximal, recon.distal];
                emg = struct();
                for im = 1:numel(names)
                    Signal_EMG.sSignal = names{im};
                    x = getSignal(idTrial, Signal_EMG, []);  x(isnan(x)) = [];
                    emg.(names{im}) = interp1(linspace(0, 1, numel(x)), x(:)', linspace(0, 1, nSamples));
                end
            end

            for iy = 1:numel(tasks)
                TM = zeros(numel(muscles), 1000);
                for im = 1:numel(muscles)
                    TM(im, :) = template.TMP1000.([tasks{iy} '25']).(muscles{im});
                end
                for ic = 1:size(configs, 1)
                    cfg = configs{ic, 1};
                    idx = configs{ic, 2};
                    % column 1: template and scaling factor of task iy; column 2: template of
                    % task iy with the scaling factor of the performed task
                    nPred = zeros(2, nSamples);
                    nPred(1, :) = repelem(double(replay.decode_phase(X{iy}(idx, :), sw, TM(idx, :), nPacket, nHist, nSkip, nSearch)), nPacket);
                    if iy == it
                        nPred(2, :) = nPred(1, :);
                    else
                        nPred(2, :) = repelem(double(replay.decode_phase(X{it}(idx, :), sw, TM(idx, :), nPacket, nHist, nSkip, nSearch)), nPacket);
                    end

                    for iRep = 1:numel(a)
                        rowsP(end + 1, :) = {cfg, idSubject, subjectLabel(idSubject), lower(tasks{it}), lower(tasks{iy}), iRep, ...
                                             rmsefun(ref(a(iRep):b(iRep)), nPred(1, a(iRep):b(iRep))), ...
                                             rmsefun(ref(a(iRep):b(iRep)), nPred(2, a(iRep):b(iRep)))}; %#ok<AGROW>
                    end

                    if idSubject == 1 && isfield(recon, cfg)
                        names = recon.(cfg);
                        for im = 1:numel(names)
                            nTemplate = template.TMP100.([tasks{iy} '25']).(names{im});
                            for iRep = 1:numel(aE)
                                i1 = aE(iRep); i2 = min(bE(iRep), nSamples);
                                n  = numel(i1:i2); newPoints = linspace(1, n, nSigLen);
                                m  = interp1(1:n, emg.(names{im})(i1:i2), newPoints, 'linear');
                                rr = nan(1, 2); ee = nan(1, 2);
                                for iv = 1:2
                                    ph = interp1(1:n, nPred(iv, i1:i2), newPoints, 'linear');
                                    p  = nTemplate(min(nSigLen, round(ph * nSigLen) + 1));
                                    p(p > 1) = 1;
                                    ee(iv) = rmsefun(m, p);
                                    if std(m) > 0 && std(p) > 0
                                        c = corrcoef(m(:), p(:)); rr(iv) = c(1, 2);
                                    end
                                end
                                rowsA(end + 1, :) = {cfg, names{im}, lower(tasks{it}), lower(tasks{iy}), iRep, ...
                                                     rr(1), ee(1), rr(2), ee(2)}; %#ok<AGROW>
                            end
                        end
                    end
                end
            end
            fprintf('done %s %s\n', sKey, sTrialType);
        end
    end
end

phase = struct('config', {rowsP(:, 1)}, 'subject_id', cell2mat(rowsP(:, 2)), 'subject', {rowsP(:, 3)}, ...
               'task', {rowsP(:, 4)}, 'template_task', {rowsP(:, 5)}, 'repetition', cell2mat(rowsP(:, 6)), ...
               'rmse', cell2mat(rowsP(:, 7)), 'rmse_scaling_of_performed_task', cell2mat(rowsP(:, 8)));
activity = struct('decoded_from', {rowsA(:, 1)}, 'muscle', {rowsA(:, 2)}, 'task', {rowsA(:, 3)}, ...
               'template_task', {rowsA(:, 4)}, 'repetition', cell2mat(rowsA(:, 5)), ...
               'r', cell2mat(rowsA(:, 6)), 'rmse', cell2mat(rowsA(:, 7)), ...
               'r_scaling_of_performed_task', cell2mat(rowsA(:, 8)), 'rmse_scaling_of_performed_task', cell2mat(rowsA(:, 9)));
readme = ['phase: struct of column arrays, one entry per retained repetition, channel set and template ' ...
          '(struct2table(phase) gives a table). config = channels used for decoding (all, proximal, distal); ' ...
          'subject_id = database id (2, 3, 5 = manuscript Subjects 1-3; 1 = Subject 4); task = task that was ' ...
          'performed; template_task = task whose template the decoder was given; rmse = root-mean-square error ' ...
          'between decoded and reference phase (n.u.) when the decoder used the template and the scaling factor ' ...
          'of template_task; rmse_scaling_of_performed_task = the same error when the template alone was ' ...
          'exchanged and the EMG kept the scaling factor of the performed task. Rows with template_task equal ' ...
          'to task repeat the values of fig06_phase_rmse.mat. ' ...
          'activity: Subject 4, one entry per repetition, muscle and template. decoded_from = channels used for ' ...
          'decoding (proximal or distal); muscle = muscle read from the template (database name, ADP = APB); ' ...
          'r and rmse = correlation coefficient and root-mean-square error between the measured activity and the ' ...
          'activity read from the template of template_task at the decoded phase (100 samples per repetition, ' ...
          'n.u.); r is NaN when one of the two traces is constant. The columns that end in ' ...
          '_scaling_of_performed_task hold the same values for the second variant. ' ...
          'Produced by provenance/pipeline/replay_template_mismatch.m.'];
save(outFile, 'phase', 'activity', 'readme');
fprintf('template mismatch results written to %s\n', outFile);
end
