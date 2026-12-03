function replay_sensitivity(dbFile, dataDir, templateFile, outFile)
% REPLAY_SENSITIVITY  Phase-decoding error under varied decoder settings and with all repetitions.
%
%   replay_sensitivity(dbFile, dataDir, templateFile, outFile)
%
%   dbFile        path to dbData.mat (boxsci study database)
%   dataDir       folder with the 35 trial files
%   templateFile  task templates (code/data/task_templates.mat)
%   outFile       output (code/data/sensitivity_phase_rmse.mat)
%
%   Part 1 repeats the deterministic replay of replay_decoding.m with one decoder setting
%   changed at a time: the packet duration, the decoding window, the template search segment
%   and the sampling interval of window and template (subsampling factor 3, 6 or 12 with a
%   template of 2000, 1000 or 500 samples, so that window and template keep the same time
%   scale). One further setting holds each decoded value until the next packet has been
%   decoded, which delays the output by one packet. For every setting it stores the
%   root-mean-square error between decoded and reference phase of every retained repetition
%   of the test trials (the 15-repetition trials of Subjects 1-3 and the 30-repetition trials
%   of Subject 4), computed as in export_figure_data.m.
%
%   Part 2 uses the default setting and stores the error of every movement that the on/off
%   signal contains, including the repetitions that were excluded when the number of
%   repetitions per trial was standardized.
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

sSignalList = {'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT', 'TRI_LO', ...
               'BRR', 'FCR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'ADP', 'FSR'};
muscles     = sSignalList(1:15);
nRate = 1925.925926;                   % EMG sampling rate, Hz
nMA   = 300;                           % moving-average window, samples

% Templates of 500 and 2000 samples for the settings that change the sampling interval
Signal1 = struct('sTable', 'accproc10Hz', 'sSignal', 'ADP_y');
Signal2 = struct('sTable', 'emgraw',      'sSignal', 'FSR');
Signal  = struct('sTable', 'emg_smooth_mean300thresholded_rm_outliers_scaled', 'sSignal', '');
extra   = tmpsearch.get_templates([2, 3, 5], [500, 2000], {'GRASP25', 'GRIP25', 'PRONATE25'}, ...
                                  sSignalList, T.phase_percent, Signal, Signal1, Signal2);
template = T.TEMPLATE.template;
template.TMP500  = extra.TMP500;
template.TMP2000 = extra.TMP2000;

% name, packet (ms), window (ms), segment (ms), subsampling factor, template samples, output delay (packets)
settings = { ...
    'default',                 14,  50, 150,  6, 1000, 0; ...
    'packet 7 ms',              7,  50, 150,  6, 1000, 0; ...
    'packet 28 ms',            28,  50, 150,  6, 1000, 0; ...
    'packet 56 ms',            56,  50, 150,  6, 1000, 0; ...
    'window 25 ms',            14,  25, 150,  6, 1000, 0; ...
    'window 100 ms',           14, 100, 150,  6, 1000, 0; ...
    'segment 100 ms',          14,  50, 100,  6, 1000, 0; ...
    'segment 300 ms',          14,  50, 300,  6, 1000, 0; ...
    'sampling interval 1.6 ms', 14, 50, 150,  3, 2000, 0; ...
    'sampling interval 6.2 ms', 14, 50, 150, 12,  500, 0; ...
    'output delayed by one packet', 14, 50, 150, 6, 1000, 1};

configs = {'all', 1:15; 'proximal', 1:7; 'distal', 8:15};
groups  = {[2 3 5], {'GRASP10', 'GRIP10', 'PRONATE10'};
           1,       {'GRASP25', 'GRIP25', 'PRONATE25'}};
rmsefun = @(x, y) sqrt(mean((x(:) - y(:)).^2));

rows = {}; rowsAll = {};
for ig = 1:size(groups, 1)
    for idSubject = groups{ig, 1}
        for it = 1:numel(groups{ig, 2})
            sTrialType = groups{ig, 2}{it};
            sTask      = regexprep(sTrialType, '\d+$', '');
            task       = lower(sTask);
            idTrial    = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubject), 'idTrial');
            idTrial25  = getMeta('metaTrial', qry('sTrialType', [sTask '25'], 'idSubject', idSubject), 'idTrial');
            sKey = sprintf('S%d', idSubject);
            tKey = sprintf('TRIAL%d', idTrial25);
            [X, sw] = replay.process_trial(idTrial, sKey, tKey, muscles, F, nMA);

            nRef  = getSignal(idTrial, struct('sTable', 'state', 'sSignal', 'phase'), []);            nRef(isnan(nRef)) = [];
            bKept = getSignal(idTrial, struct('sTable', 'refined_state', 'sSignal', 'switch'), []);   bKept(isnan(bKept)) = [];
            bAll  = getSignal(idTrial, struct('sTable', 'state', 'sSignal', 'switch'), []);           bAll(isnan(bAll)) = [];

            for is = 1:size(settings, 1)
                nPacket = round(settings{is, 2} * 1e-3 * nRate);
                nHist   = round(settings{is, 3} * 1e-3 * nRate);
                nSkip   = settings{is, 5};
                nSearch = round(settings{is, 4} * 1e-3 * nRate / nSkip);
                nTmp    = settings{is, 6};
                TM = zeros(numel(muscles), nTmp);
                for im = 1:numel(muscles)
                    TM(im, :) = template.(sprintf('TMP%d', nTmp)).([sTask '25']).(muscles{im});
                end
                for ic = 1:size(configs, 1)
                    idx   = configs{ic, 2};
                    phase = replay.decode_phase(X(idx, :), sw, TM(idx, :), nPacket, nHist, nSkip, nSearch);
                    if settings{is, 7} > 0
                        phase = [zeros(1, settings{is, 7}, 'single'), phase(1:end - settings{is, 7})];
                    end
                    nPred = repelem(double(phase), nPacket);
                    xRef  = linspace(0, 1, numel(nRef));
                    xPred = linspace(0, 1, numel(nPred));
                    ref   = interp1(xRef, nRef(:)', xPred);
                    [a, b] = bounds_of(interp1(xRef, bKept(:)', xPred));
                    for iRep = 1:numel(a)
                        rows(end + 1, :) = {settings{is, 1}, configs{ic, 1}, idSubject, task, iRep, ...
                                            rmsefun(ref(a(iRep):b(iRep)), nPred(a(iRep):b(iRep)))}; %#ok<AGROW>
                    end
                    if is == 1
                        [aAll, bAll2] = bounds_of(interp1(xRef, bAll(:)', xPred));
                        for iRep = 1:numel(aAll)
                            bRetained = any(a >= aAll(iRep) - round(0.2 * nRate) & a <= bAll2(iRep));
                            rowsAll(end + 1, :) = {configs{ic, 1}, idSubject, task, iRep, bRetained, ...
                                                   rmsefun(ref(aAll(iRep):bAll2(iRep)), nPred(aAll(iRep):bAll2(iRep)))}; %#ok<AGROW>
                        end
                    end
                end
            end
            fprintf('done %s %s\n', sKey, sTrialType);
        end
    end
end

sens = struct('setting', {rows(:, 1)}, 'config', {rows(:, 2)}, 'subject_id', cell2mat(rows(:, 3)), ...
              'task', {rows(:, 4)}, 'repetition', cell2mat(rows(:, 5)), 'rmse', cell2mat(rows(:, 6)));
all_repetitions = struct('config', {rowsAll(:, 1)}, 'subject_id', cell2mat(rowsAll(:, 2)), 'task', {rowsAll(:, 3)}, ...
              'movement', cell2mat(rowsAll(:, 4)), 'retained', cell2mat(rowsAll(:, 5)), 'rmse', cell2mat(rowsAll(:, 6)));
settings_table = struct('setting', {settings(:, 1)}, 'packet_ms', cell2mat(settings(:, 2)), 'window_ms', cell2mat(settings(:, 3)), ...
              'segment_ms', cell2mat(settings(:, 4)), 'subsampling', cell2mat(settings(:, 5)), ...
              'template_samples', cell2mat(settings(:, 6)), 'output_delay_packets', cell2mat(settings(:, 7)));
readme = ['sens: struct of column arrays, one entry per retained repetition, decoder setting and channel set ' ...
          '(struct2table(sens) gives a table). setting = name of the decoder setting listed in settings_table; ' ...
          'config = channels used (all, proximal, distal); subject_id = database id (2, 3, 5 = manuscript ' ...
          'Subjects 1-3; 1 = Subject 4); rmse = root-mean-square error between decoded and reference phase (n.u.). ' ...
          'all_repetitions: the same error with the default setting for every movement in the on/off signal; ' ...
          'retained = false marks repetitions excluded when the number of repetitions was standardized. ' ...
          'Produced by provenance/pipeline/replay_sensitivity.m.'];
save(outFile, 'sens', 'all_repetitions', 'settings_table', 'readme');
fprintf('sensitivity results written to %s\n', outFile);
end

function [a, b] = bounds_of(sw)
% Start and end sample of every movement in an on/off signal (as in export_figure_data.m).
sw = double(sw > 0);
a = find(diff([0, sw]) > 0);
b = find(diff([0, sw]) < 0);
if numel(b) < numel(a), b(end + 1) = numel(sw); end
end
