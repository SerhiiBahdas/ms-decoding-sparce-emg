function export_repetition_counts(dbFile, dataDir, outFile)
% EXPORT_REPETITION_COUNTS  Detected, retained and excluded movement sequences of every task trial.
%
%   export_repetition_counts(dbFile, dataDir, outFile)
%
%   dbFile    path to dbData.mat (boxsci study database)
%   dataDir   folder with the 35 trial files
%   outFile   output (code/data/repetition_counts.mat)
%
%   This is a provenance script. For each of the 24 task trials (four participants, three
%   tasks, one 30-repetition and one 15-repetition trial) it counts the movement sequences
%   that the on/off signal of the trial contains (table "state", signal "switch") and those
%   that were retained when the number of repetitions was standardized to 25 and 10 (table
%   "refined_state", signal "switch"). A detected movement is retained when the refined
%   signal is on at its midpoint. The database stores which movements were retained and not
%   the reason for an exclusion. The file therefore also gives the number of excluded
%   movements that form an unbroken run from the first movement of the trial, which is the
%   largest number that the sequential rule of the Methods can have removed.
%
%   Requires the boxsci toolbox on the path (https://github.com/Neural-Engineering-Laboratory/boxsci).

global dbData
S = load(dbFile);
dbData = S.dbData;
dbData.metaFile.sPath(:) = {dataDir};
tables = fieldnames(dbData.metaLoad);
for i = 1:numel(tables)
    dbData.metaLoad.(tables{i})(:) = false;   % force reading from the trial files
end

idSubjectList = [2 3 5 1];                    % manuscript Subjects 1, 2, 3 and 4
subjectLabel  = {'subject 1', 'subject 2', 'subject 3', 'subject 4 (unobserved)'};
tasks         = {'GRASP', 'GRIP', 'PRONATE'};
suffix        = {'25', '10'};                 % 30- and 15-repetition trials after standardization
trialLabel    = {'30-repetition trial', '15-repetition trial'};

rows = {};
for is = 1:numel(idSubjectList)
    idSubject = idSubjectList(is);
    for it = 1:numel(tasks)
        for ik = 1:numel(suffix)
            sTrialType = [tasks{it} suffix{ik}];
            idTrial = getMeta('metaTrial', qry('sTrialType', sTrialType, 'idSubject', idSubject), 'idTrial');
            bAll  = getSignal(idTrial, struct('sTable', 'state',         'sSignal', 'switch'), []);
            bKept = getSignal(idTrial, struct('sTable', 'refined_state', 'sSignal', 'switch'), []);
            bAll  = bAll(:)';  bAll(isnan(bAll))   = 0;  bAll  = bAll  > 0;
            bKept = bKept(:)'; bKept(isnan(bKept)) = 0;  bKept = bKept > 0;
            n = min(numel(bAll), numel(bKept));
            bAll = bAll(1:n); bKept = bKept(1:n);

            d      = diff([false, bAll, false]);
            iStart = find(d == 1);
            iEnd   = find(d == -1) - 1;
            iMid   = round((iStart + iEnd) / 2);
            kept   = bKept(iMid);

            nLead = find([kept, true], 1) - 1;          % excluded movements before the first retained one
            if ik == 1
                if idSubject == 1, role = 'test'; else, role = 'templates'; end
            else
                if idSubject == 1, role = 'calibration only'; else, role = 'test'; end
            end
            rows(end + 1, :) = {idSubject, subjectLabel{is}, lower(tasks{it}), trialLabel{ik}, role, ...
                                numel(kept), sum(kept), sum(~kept), nLead}; %#ok<AGROW>
            fprintf('%-24s %-8s %-20s detected %2d, retained %2d, excluded %d, leading %d\n', ...
                    subjectLabel{is}, lower(tasks{it}), trialLabel{ik}, numel(kept), sum(kept), sum(~kept), nLead);
        end
    end
end

counts = struct('subject_id', cell2mat(rows(:, 1)), 'subject', {rows(:, 2)}, 'task', {rows(:, 3)}, ...
                'trial', {rows(:, 4)}, 'role', {rows(:, 5)}, 'n_detected', cell2mat(rows(:, 6)), ...
                'n_retained', cell2mat(rows(:, 7)), 'n_excluded', cell2mat(rows(:, 8)), ...
                'n_excluded_leading', cell2mat(rows(:, 9)));
readme = ['counts: struct of column arrays, one entry per task trial (struct2table(counts) gives a table). ' ...
          'subject_id = database id; subject = manuscript label; trial = 30- or 15-repetition trial; ' ...
          'role = use of the trial (templates, test, or calibration only for the 15-repetition trials of subject 4, ' ...
          'which entered the noise threshold and nothing else); n_detected = movement sequences in the on/off signal; ' ...
          'n_retained = movements kept after standardization to 25 or 10; n_excluded = n_detected - n_retained; ' ...
          'n_excluded_leading = excluded movements that form an unbroken run from the first movement of the trial, ' ...
          'the largest number that the sequential exclusion rule can have removed.'];
save(outFile, 'counts', 'readme');
fprintf('total: %d detected, %d retained, %d excluded, %d leading\n', sum(counts.n_detected), ...
        sum(counts.n_retained), sum(counts.n_excluded), sum(counts.n_excluded_leading));
end
