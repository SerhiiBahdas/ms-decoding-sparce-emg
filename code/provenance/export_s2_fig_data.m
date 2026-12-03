function export_s2_fig_data(dbFile, dataDir, templateFile, outFile)
% EXPORT_S2_FIG_DATA  Assemble the example recordings drawn in S2 Fig.
%
%   export_s2_fig_data(dbFile, dataDir, templateFile, outFile)
%
%   This is a provenance script. It reads from the study database the recordings that the
%   workflow diagram (S2 Fig) shows, one movement repetition for each panel, and writes the
%   small .mat file that figures/build/build_s2_fig.py draws. Running it requires the boxsci
%   toolbox (https://github.com/Neural-Engineering-Laboratory/boxsci), the study database
%   (dbData.mat) and the 35 trial files (S0x_YYYY_MM_DD_TrialN.mat).
%
%   dbFile        path to dbData.mat
%   dataDir       folder with the trial files
%   templateFile  task_templates.mat (code/data) holding TEMPLATE.template.TMP1000 and phase_percent
%   outFile       destination, code/data/figS2_workflow_example.mat
%
%   Panel a, template construction. One repetition of one muscle of a template participant
%   (raw EMG, processed activity, accelerometer and force-sensor signals, the four events),
%   the same repetition after its Reach, Transfer and Return chunks were rescaled, the 75
%   resampled repetitions of that muscle and task, and their average, the template. The
%   rescaling repeats tmpsearch.get_templates.
%
%   Panel b, decoding. One repetition of the unobserved participant decoded from the seven
%   proximal channels, and one 14 ms packet of that repetition in detail (the raw EMG that
%   ends with the packet, the processed activity, the decoding window, the template segment,
%   the similarity of every portion of the segment and the resulting index). The decoding
%   repeats replay.decode_phase and is checked against it.
%
%   Subject ids in the database map onto the manuscript as follows:
%   id 2 -> subject 1, id 3 -> subject 2, id 5 -> subject 3 (templates built from
%   their 25-repetition trials) and id 1 -> subject 4, the unobserved participant.
%   The database calls APB "ADP".

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, 'pipeline'));
global dbData
S = load(dbFile);
dbData = S.dbData;
dbData.metaFile.sPath(:) = {dataDir};
tables = fieldnames(dbData.metaLoad);
for i = 1:numel(tables)
    dbData.metaLoad.(tables{i})(:) = false;   % force reading from the trial files
end
F = load(fullfile(here, 'pipeline', 'FILTER.mat'));
T = load(templateFile);

% Examples shown in the figure
sTrialType  = 'GRASP25';     % task of both panels (grasp)
idSubjectA  = 2;             % panel a, manuscript subject 1
sMuscleA    = 'BIC_LO';      % panel a, muscle
iRepA       = 5;             % panel a, retained repetition
idSubjectB  = 1;             % panel b, manuscript subject 4
iRepB       = 5;             % panel b, retained repetition
sMissing    = 'FDS';         % panel b, missing distal muscle that is read from the template
phaseTarget = 0.40;          % panel b, the example packet is the first one past this reference phase
tMargin     = 0.5;           % s of recording kept before and after the repetition
tStretch    = 0.4;           % s of recording kept before the end of the example packet

sSignalList = {'DELT_A', 'DELT_M', 'DELT_P', 'BIC_SH', 'BIC_LO', 'TRI_LAT', 'TRI_LO', ...
               'BRR', 'FCR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'ADP'};
sLabelList  = {'DeltA', 'DeltM', 'DeltP', 'BicSh', 'BicLo', 'TriLat', 'TriLo', ...
               'BRR', 'FCR', 'FDS', 'FCU', 'ECR', 'EDC', 'ECU', 'APB'};
idProxList  = 1:7;

Signal_acc      = struct('sTable', 'accproc10Hz', 'sSignal', 'ADP_y');   % movement start and end
Signal_fsr      = struct('sTable', 'emgraw',      'sSignal', 'FSR');     % object contact and release
sTableProcessed = 'emg_smooth_mean300thresholded_rm_outliers_scaled';
nRate           = 1925.925926;                                           % EMG sampling rate, Hz

%% ---------------------------------------------------------------- Panel a
idSubjectList = [2, 3, 5];
share      = T.phase_percent.(sTrialType);          % mean share of Reach, Transfer and Return
Signal_emg = struct('sTable', sTableProcessed, 'sSignal', sMuscleA);
Signal_raw = struct('sTable', 'emgraw',        'sSignal', sMuscleA);

reps1000 = []; reps_subject = [];
panel_a  = struct();
for idSubject = idSubjectList
    idTrial = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubject), 'idTrial');
    tEvents = repetition_events(idTrial, Signal_acc, Signal_fsr);
    for iRep = 1:size(tEvents, 1)
        [rep1000, rescaled, nChunk] = rescale_repetition(idTrial, Signal_emg, tEvents(iRep, :), share, 1000);
        reps1000(end + 1, :)     = rep1000;   %#ok<AGROW>
        reps_subject(end + 1, 1) = idSubject; %#ok<AGROW>
        if idSubject == idSubjectA && iRep == iRepA
            tEv  = tEvents(iRep, :);
            tLim = [tEv(1) - tMargin, tEv(4) + tMargin];
            raw  = getSignal(idTrial, Signal_raw, tLim);
            proc = getSignal(idTrial, Signal_emg, tLim);
            acc  = getSignal(idTrial, Signal_acc, tLim);
            fsr  = getSignal(idTrial, Signal_fsr, tLim);
            panel_a.subject_id     = idSubject;
            panel_a.subject        = 'Subject 1';
            panel_a.trial_id       = idTrial;
            panel_a.trial_type     = sTrialType;
            panel_a.task           = 'grasp';
            panel_a.muscle         = sLabelList{strcmp(sSignalList, sMuscleA)};
            panel_a.repetition     = iRep;
            panel_a.rep_row        = size(reps1000, 1);
            panel_a.t_events       = tEv - tEv(1);                 % start, contact, release, end
            panel_a.t_raw          = time_axis(tLim, raw) - tEv(1);
            panel_a.raw            = single(raw(:)');
            panel_a.t_processed    = time_axis(tLim, proc) - tEv(1);
            panel_a.processed      = single(proc(:)');
            panel_a.t_acc          = time_axis(tLim, acc) - tEv(1);
            panel_a.acc            = single(acc(:)');
            panel_a.t_force        = time_axis(tLim, fsr) - tEv(1);
            panel_a.force          = single(fsr(:)');
            panel_a.rescaled       = single(rescaled);
            panel_a.chunk_samples  = nChunk;
            panel_a.rep1000        = single(rep1000);
        end
    end
    fprintf('panel a  subject id %d  %2d repetitions\n', idSubject, size(tEvents, 1));
end
panel_a.share        = share;
panel_a.reps1000     = single(reps1000);
panel_a.reps_subject = reps_subject;
panel_a.template     = mean(reps1000, 1);
nDeviation = max(abs(panel_a.template - T.TEMPLATE.template.TMP1000.(sTrialType).(sMuscleA)));
fprintf('panel a  average of %d repetitions departs from the stored template by at most %.2g\n', ...
        size(reps1000, 1), nDeviation);

%% ---------------------------------------------------------------- Panel b
nPacket = round(14e-3 * nRate);            % samples per 14 ms packet (27)
nHist   = round(50e-3 * nRate);            % decoding window, samples (96)
nSkip   = 6;                               % subsampling of the decoding window
nSearch = round(150e-3 * nRate / nSkip);   % search segment, template samples (48)
nMA     = 300;                             % moving-average window, samples

idTrial = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubjectB), 'idTrial');
sKey    = sprintf('S%d', idSubjectB);
tKey    = sprintf('TRIAL%d', idTrial);
[X, sw] = replay.process_trial(idTrial, sKey, tKey, sSignalList, F, nMA);
N       = size(X, 2);
TM      = zeros(numel(sSignalList), 1000);
for is = 1:numel(sSignalList)
    TM(is, :) = T.TEMPLATE.template.TMP1000.(sTrialType).(sSignalList{is});
end
Xp  = X(idProxList, :);
TMp = TM(idProxList, :);

[phase, K, J, NW] = decode_with_details(Xp, sw, TMp, nPacket, nHist, nSkip, nSearch, []);
assert(isequal(phase, replay.decode_phase(Xp, sw, TMp, nPacket, nHist, nSkip, nSearch)), ...
       'decode_with_details departs from replay.decode_phase');

% Reference phase and the retained repetition
ref = getSignal(idTrial, struct('sTable', 'state', 'sSignal', 'phase'), []);
ref = ref(~isnan(ref));
ref = interp1(linspace(0, 1, numel(ref)), ref(:)', linspace(0, 1, N));
Signal_rep = struct('sTable', 'refined_state', 'sSignal', 'switch');
tOn  = getEvent(idTrial, Signal_rep, 1, []);
tOff = getEvent(idTrial, Signal_rep, 2, []);
tRep = [tOn(iRepB), tOff(iRepB)];
tPacket = (1:numel(phase)) * nPacket / nRate;          % time of the last sample of every packet

% Example packet: the first packet of the repetition past phaseTarget at which the index
% advances and the best-matching portion lies strictly inside the search segment
ipRep = find(tPacket >= tRep(1) & tPacket <= tRep(2));
bPast = ref(ipRep * nPacket) >= phaseTarget & K(ipRep) > 0;
bIn   = J(ipRep) > 1 & J(ipRep) < NW(ipRep) & K(ipRep) > K(ipRep - 1);
ipB   = ipRep(find(bPast & bIn, 1));
if isempty(ipB), ipB = ipRep(find(bPast, 1)); end
[~, ~, ~, ~, D] = decode_with_details(Xp, sw, TMp, nPacket, nHist, nSkip, nSearch, ipB);

iEnd     = ipB * nPacket;                              % last sample of the example packet
nStretch = round(tStretch * nRate);
idx      = iEnd - nStretch + 1:iEnd;
raw      = zeros(numel(idProxList), nStretch);
for is = 1:numel(idProxList)
    x = getSignal(idTrial, struct('sTable', 'emgraw', 'sSignal', sSignalList{idProxList(is)}), []);
    x = x(~isnan(x));
    raw(is, :) = x(idx);
end

% The whole repetition, one value per packet
ipSpan  = find(tPacket >= tRep(1) - tMargin & tPacket <= tRep(2) + tMargin);
iSpan   = ipSpan * nPacket;
nMeas   = getSignal(idTrial, struct('sTable', sTableProcessed, 'sSignal', sMissing), []);
nMeas   = nMeas(~isnan(nMeas));
nMeas   = interp1(linspace(0, 1, numel(nMeas)), nMeas(:)', linspace(0, 1, N));
TMm     = TM(strcmp(sSignalList, sMissing), :);
readout = zeros(1, numel(ipSpan));
bOn     = K(ipSpan) > 0;
readout(bOn) = TMm(min(K(ipSpan(bOn)), size(TM, 2)));
tLim    = [tRep(1) - tMargin, tRep(2) + tMargin];
acc     = getSignal(idTrial, Signal_acc, tLim);

panel_b = struct();
panel_b.subject_id       = idSubjectB;
panel_b.subject          = 'Subject 4';
panel_b.trial_id         = idTrial;
panel_b.trial_type       = sTrialType;
panel_b.task             = 'grasp';
panel_b.repetition       = iRepB;
panel_b.channels         = sLabelList(idProxList);
panel_b.packet           = ipB;                                   % packet number within the trial
panel_b.packet_in_rep    = ipB - ipRep(1) + 1;                    % packet number within the repetition
panel_b.rate_hz          = nRate;
panel_b.packet_samples   = nPacket;
panel_b.window_samples   = nHist;
panel_b.skip             = nSkip;
panel_b.t_packet         = tPacket(ipB) - tRep(1);                % s after movement start
panel_b.t_rep            = tRep - tRep(1);
panel_b.t_stretch        = (idx - iEnd) / nRate;                  % s before the end of the packet
panel_b.raw              = single(raw);                           % channels x samples
panel_b.processed        = single(Xp(:, idx));                    % channels x samples
panel_b.window           = D.win;                                 % channels x L
panel_b.window_t         = (D.iwin - iEnd) / nRate;               % s before the end of the packet
panel_b.L                = size(D.win, 2);
panel_b.segment          = D.seg;                                 % channels x segment samples
panel_b.segment_index    = D.a:D.b;                               % template samples of the segment
panel_b.r                = D.r;                                   % similarity of every portion
panel_b.r_index          = D.a + (0:numel(D.r) - 1);              % template sample where the portion starts
panel_b.i_star           = D.a + D.j - 1;
panel_b.k_prev           = D.kPrev;
panel_b.k_t              = D.k;
panel_b.phase_t          = D.k / size(TMp, 2);
panel_b.n_active         = sum(any(D.win ~= 0, 2));               % channels with activity in the window
panel_b.t_span           = tPacket(ipSpan) - tRep(1);             % s after movement start, one per packet
panel_b.on_off           = double(sw(iSpan));
panel_b.phase_decoded    = double(phase(ipSpan));
panel_b.phase_reference  = ref(iSpan);
panel_b.t_acc            = time_axis(tLim, acc) - tRep(1);
panel_b.acc              = single(acc(:)');
panel_b.missing_muscle   = sLabelList{strcmp(sSignalList, sMissing)};
panel_b.missing_readout  = readout;
panel_b.missing_measured = nMeas(iSpan);
fprintf('panel b  packet %d of the trial, %d of repetition %d, i* = %d, k_t = %d, k_(t-1) = %d\n', ...
        ipB, panel_b.packet_in_rep, iRepB, panel_b.i_star, panel_b.k_t, panel_b.k_prev);

readme = ['Recordings drawn in S2 Fig, grasp task. panel_a: template construction, one repetition of one muscle of a ' ...
          'template participant (database subject 2, manuscript Subject 1). raw and processed (n.u., Steps 1-7 of ' ...
          'Fig 2) activity, accelerometer (acc) and force-sensor (force) signals on their time axes (t_*, s after ' ...
          'movement start); t_events = movement start, object contact, object release, movement end (s); rescaled = ' ...
          'the repetition after its Reach, Transfer and Return chunks were rescaled to the mean shares in share ' ...
          '(chunk_samples samples each); rep1000 = the same resampled to 1000 samples; reps1000 = all resampled ' ...
          'repetitions of that muscle (rows; reps_subject = database subject of each row; rep_row = row of the example); ' ...
          'template = their average. panel_b: decoding of one repetition of the unobserved participant (database ' ...
          'subject 1, manuscript Subject 4) from the seven proximal channels (channels). The example packet is number ' ...
          'packet of the trial. raw and processed (Steps 1-6): channels x samples that end with the packet (t_stretch, s); ' ...
          'window = decoding window x_m(s), L samples (window_t, s); segment = template segment (template samples ' ...
          'segment_index, centred on k_prev); r = similarity of the portion that starts at template sample r_index; ' ...
          'i_star = start of the best-matching portion; k_t = i_star + L = decoded index; phase_t = k_t / 1000. ' ...
          't_span, on_off, phase_decoded, phase_reference, missing_readout, missing_measured: one value per packet ' ...
          'across the repetition (movement on/off signal, decoded and reference phase, template read-out and measured ' ...
          'activity of the missing muscle missing_muscle); acc, t_acc: accelerometer signal over the same period.'];
save(outFile, 'panel_a', 'panel_b', 'readme', '-v7');
disp('export complete');
end

function tEvents = repetition_events(idTrial, Signal_acc, Signal_fsr)
% Start, contact, release and end (s) of every retained repetition, as in tmpsearch.get_templates.
tStart   = getEvent(idTrial, Signal_acc, 1, []);
tContact = getEvent(idTrial, Signal_fsr, 1, []);
tRelease = getEvent(idTrial, Signal_fsr, 2, []);
tEnd     = getEvent(idTrial, Signal_acc, 2, []);
tContact = tContact(1:2:end);     % every second contact is the experimenter returning the object
tRelease = tRelease(1:2:end);
n        = sum(~isnan(tStart));
tEvents  = [reshape(tStart(1:n), [], 1), reshape(tContact(1:n), [], 1), ...
            reshape(tRelease(1:n), [], 1), reshape(tEnd(1:n), [], 1)];
end

function [rep, rescaled, nChunk] = rescale_repetition(idTrial, Signal, tEv, share, nLen)
% Rescale the three chunks of one repetition to their mean share and resample to nLen samples,
% as in tmpsearch.get_templates.
x = getSignal(idTrial, Signal, [tEv(1), tEv(4)]);
x = x(~isnan(x));
nSample  = numel(x);
rescaled = [];
nChunk   = zeros(1, 3);
for iChunk = 1:3
    part = getSignal(idTrial, Signal, tEv(iChunk:iChunk + 1));
    n    = round(nSample * share(iChunk));
    tOriginal = linspace(0, share(iChunk), numel(part));
    tTarget   = linspace(0, share(iChunk), n);
    rescaled  = [rescaled, interp1(tOriginal, part(:)', tTarget, 'linear')]; %#ok<AGROW>
    nChunk(iChunk) = n;
end
rep = interp1(linspace(0, 1, numel(rescaled)), rescaled, linspace(0, 1, nLen), 'linear');
end

function t = time_axis(tLim, x)
% Time (s) of every sample of a signal cut between tLim(1) and tLim(2).
t = linspace(tLim(1), tLim(2), numel(x));
end

function [phase, K, J, NW, D] = decode_with_details(X, sw, TM, nPacket, nHist, nSkip, nSearch, ipKeep)
% The statements of replay.decode_phase, which also return the template index K, the position
% J of the best-matching portion and the number of portions NW after every packet, and the
% intermediate quantities D of packet ipKeep.
nTmp  = size(TM, 2);
N     = size(X, 2);
nPh   = floor(N / nPacket);
phase = zeros(1, nPh, 'single');
K     = zeros(1, nPh);
J     = zeros(1, nPh);
NW    = zeros(1, nPh);
D     = struct();
k     = 0;
bGo   = false;
for ip = 1:nPh
    i = ip * nPacket;
    if sw(i) && ~bGo
        bGo = true;
    elseif ~sw(i) && bGo
        bGo = false; k = 0;
    end
    if bGo && i >= nHist
        kPrev = k;
        iwin  = i - nHist + 1:nSkip:i;
        win   = X(:, i - nHist + 1:i);
        win   = win(:, 1:nSkip:end);
        a = max(k - round(0.5 * nSearch), 1);
        b = min(k + round(0.5 * nSearch), nTmp);
        a = min(a, abs(nTmp - size(win, 2)));
        b = max(size(win, 2), b);
        seg = TM(:, a:b);
        win = win(:, 1:min(size(win, 2), size(seg, 2) - 1));
        L   = size(win, 2);
        nW  = max(size(seg, 2) - L, 1);
        r   = nan(1, nW);
        nw  = sqrt(sum(win.^2, 2));
        for j = 1:nW
            tj   = seg(:, j:j + L - 1);
            c    = sum(win .* tj, 2) ./ (nw .* sqrt(sum(tj.^2, 2)));
            r(j) = mean(c, 'omitnan');
        end
        [~, j] = max(r);
        k = (j - 1) + L - 1 + a;
        k = max(min(k, nTmp), 0) + 1;
        phase(ip) = k / nTmp;
        K(ip) = k; J(ip) = j; NW(ip) = nW;
        if isequal(ip, ipKeep)
            D = struct('win', win, 'iwin', iwin(1:L), 'seg', seg, 'a', a, 'b', b, 'r', r, ...
                       'j', j, 'k', k, 'kPrev', kPrev);
        end
    end
end
end
