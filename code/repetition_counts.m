%% Detected, retained and excluded movement sequences of every task trial (Methods, Data exclusion)
% Data file: data/repetition_counts.mat
%   counts.subject_id          database id of the participant
%   counts.subject             manuscript label
%   counts.task                grasp | grip | pronate
%   counts.trial               30-repetition trial | 15-repetition trial
%   counts.role                templates | test | calibration only
%   counts.n_detected          movement sequences in the on/off signal of the trial
%   counts.n_retained          movements kept after standardization to 25 or 10
%   counts.n_excluded          n_detected - n_retained
%   counts.n_excluded_leading  excluded movements that form an unbroken run from the first
%                              movement of the trial, the largest number that the sequential
%                              exclusion rule can have removed
% The script prints the table and the totals quoted in the Methods.

here = fileparts(mfilename('fullpath'));
S = load(fullfile(here, 'data', 'repetition_counts.mat'));
C = struct2table(S.counts);
disp(C);

long  = strcmp(C.trial, '30-repetition trial');
short = strcmp(C.trial, '15-repetition trial');
fprintf('task trials: %d\n', height(C));
fprintf('detected movements: %d to %d in the 15-repetition trials, %d to %d in the 30-repetition trials, %d in total\n', ...
        min(C.n_detected(short)), max(C.n_detected(short)), min(C.n_detected(long)), max(C.n_detected(long)), sum(C.n_detected));
fprintf('excluded movements: %d to %d per trial, %d of %d in total\n', ...
        min(C.n_excluded), max(C.n_excluded), sum(C.n_excluded), sum(C.n_detected));
fprintf('excluded movements in an unbroken run from the first movement of a trial: %d of %d\n', ...
        sum(C.n_excluded_leading), sum(C.n_excluded));
test = strcmp(C.role, 'test');
fprintf('test trials: %d movements detected, %d excluded\n', sum(C.n_detected(test)), sum(C.n_excluded(test)));
