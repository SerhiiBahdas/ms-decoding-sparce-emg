function replay_decoding(dbFile, dataDir, templateFile, replayFile, bBuildTemplates)
% REPLAY_DECODING  Build the task templates and replay the phase decoder packet by packet.
%
%   replay_decoding(dbFile, dataDir, templateFile, replayFile)
%   replay_decoding(dbFile, dataDir, templateFile, replayFile, false)
%
%   dbFile           path to dbData.mat (boxsci study database)
%   dataDir          folder with the 35 trial files
%   templateFile     task templates (code/data/task_templates.mat), written by Part 1
%   replayFile       output, decoded phase of every test trial (code/data/replay_decoded_phase.mat)
%   bBuildTemplates  optional, default true. Pass false to skip Part 1 and replay with the
%                    templates already stored in templateFile.
%
%   Part 1 builds the templates. The Reach, Transfer and Return proportions and the templates
%   are averages across the retained repetitions of the 30-repetition trials of database
%   subjects 2, 3 and 5 (manuscript Subjects 1-3; 25 repetitions each, 75 per task).
%
%   Part 2 replays the recorded raw EMG of every test trial in 14 ms packets and decodes the
%   phase after each packet (replay.process_trial and replay.decode_phase, which follow
%   offlinetest.dls_decode and offlinetest.locatesignal), with three channel sets: all 15 muscles, the 7 proximal muscles,
%   the 8 distal muscles. Test trials are the 15-repetition trials of Subjects 1-3 and the
%   30-repetition trials of Subject 4 (database subject 1), whose data are in no template.
%   The replay is deterministic: it steps through the recording sample by sample instead of
%   relying on MATLAB timers, so it gives the same result on every run.
%
%   Online processing of each packet (Steps 1-6 of Fig 2): subtract the resting mean, rectify,
%   300-sample causal moving average, set values below the noise threshold to zero, divide by
%   the scaling factor, clip at 1. The constants come from FILTER.mat: the resting mean and
%   the noise threshold of each participant and channel, and the scaling factor of each
%   participant, channel and task (mean plus four s.d. of the 30-repetition trial).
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

sSignalList = {'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT', 'TRI_LO', ...
               'BRR', 'FCR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'ADP', 'FSR'};
muscles     = sSignalList(1:15);
idProxList  = 1:7;
idDistList  = 8:15;

%% ------------------------------------------------------------------ Part 1. Templates
idSubjectList  = [2, 3, 5];
sTrialTypeList = {'GRASP25', 'GRIP25', 'PRONATE25'};
Signal1      = struct('sTable', 'accproc10Hz', 'sSignal', 'ADP_y');   % movement start and end
SignalBackup = struct('sTable', 'accproc10Hz', 'sSignal', 'FDS_y');
Signal2      = struct('sTable', 'emgraw',      'sSignal', 'FSR');     % object contact and release
Signal       = struct('sTable', 'emg_smooth_mean300thresholded_rm_outliers_scaled', 'sSignal', '');

if nargin < 5, bBuildTemplates = true; end
if bBuildTemplates
relative_phase_duration = tmpsearch.compute_relative_phase_duration(idSubjectList, sTrialTypeList, Signal1, Signal2, SignalBackup);
phase_percent           = tmpsearch.compute_average_phase_duration(relative_phase_duration);
template                = tmpsearch.get_templates(idSubjectList, [100, 1000], sTrialTypeList, sSignalList, phase_percent, Signal, Signal1, Signal2);

TEMPLATE = struct('template', template, 'sSignalList', string(sSignalList), ...
                  'idProxList', idProxList, 'idDistList', idDistList);
readme = ['TEMPLATE.template.TMP1000.(task).(channel) and TMP100: task templates (n.u.), the average across ' ...
          'the 75 retained repetitions (25 per participant) of the 30-repetition trials of database subjects ' ...
          '2, 3 and 5 (manuscript Subjects 1-3), after rescaling Reach, Transfer and Return to the proportions ' ...
          'in phase_percent. TMP1000 is used by the decoder; TMP100 reads out the reconstructed activity.'];
save(templateFile, 'TEMPLATE', 'phase_percent', 'readme');
fprintf('templates written to %s\n', templateFile);
else
    T = load(templateFile);
    template = T.TEMPLATE.template;
    fprintf('templates read from %s\n', templateFile);
end

%% ------------------------------------------------------------------ Part 2. Replay
nRate   = 1925.925926;                 % EMG sampling rate, Hz
nPacket = round(14e-3 * nRate);        % samples per 14 ms packet (27)
nHist   = round(50e-3 * nRate);        % decoding window, samples (96)
nSkip   = 6;                           % subsampling of the decoding window
nSearch = round(150e-3 * nRate / nSkip);   % search segment, template samples (48)
nMA     = 300;                         % moving-average window, samples

configs = {'all', 1:15; 'proximal', idProxList; 'distal', idDistList};
groups  = {[2 3 5], {'GRASP10', 'GRIP10', 'PRONATE10'};
           1,       {'GRASP25', 'GRIP25', 'PRONATE25'}};

pred = struct();
for ig = 1:size(groups, 1)
    for idSubject = groups{ig, 1}
        for it = 1:numel(groups{ig, 2})
            sTrialType = groups{ig, 2}{it};
            sTask      = regexprep(sTrialType, '\d+$', '');
            idTrial    = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubject), 'idTrial');
            idTrial25  = getMeta('metaTrial', qry('sTrialType', [sTask '25'], 'idSubject', idSubject), 'idTrial');
            sKey = sprintf('S%d', idSubject);
            tKey = sprintf('TRIAL%d', idTrial25);

            % Online processing (Steps 1-6) and the movement on/off signal that starts and
            % resets the decoder
            [X, sw] = replay.process_trial(idTrial, sKey, tKey, muscles, F, nMA);

            TM = zeros(numel(muscles), 1000);
            for is = 1:numel(muscles)
                TM(is, :) = template.TMP1000.([sTask '25']).(muscles{is});
            end

            for ic = 1:size(configs, 1)
                idx   = configs{ic, 2};
                phase = replay.decode_phase(X(idx, :), sw, TM(idx, :), nPacket, nHist, nSkip, nSearch);
                nPh   = numel(phase);
                pred.(configs{ic, 1}).(sKey).(sTrialType) = phase;
                fprintf('replayed %-8s %s %-10s %6d packets\n', configs{ic, 1}, sKey, sTrialType, nPh);
            end
        end
    end
end
packet_samples = nPacket; rate_hz = nRate;
readme = ['pred.(config).(S<database id>).(trial type): decoded phase (n.u.), one value per 14 ms packet ' ...
          '(packet_samples EMG samples at rate_hz). config = channels used for decoding (all 15 muscles, 7 proximal, ' ...
          '8 distal). Zero between movements. Produced by provenance/pipeline/replay_decoding.m.'];
save(replayFile, 'pred', 'packet_samples', 'rate_hz', 'readme');
fprintf('decoded phase written to %s\n', replayFile);
end
