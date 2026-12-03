function [X, sw] = process_trial(idTrial, sKey, tKey, muscles, F, nMA)
% PROCESS_TRIAL  Online processing of one recorded trial (Steps 1-6 of Fig 2).
%
%   [X, sw] = replay.process_trial(idTrial, sKey, tKey, muscles, F, nMA)
%
%   idTrial  trial to replay
%   sKey     participant key in FILTER.mat ('S<database id>')
%   tKey     key of the 30-repetition trial that supplies the scaling factor ('TRIAL<id>')
%   muscles  cell array of channel names
%   F        contents of FILTER.mat (metaNoise, thresholds, scalors)
%   nMA      length of the causal moving average, samples
%   X        channels x samples, processed EMG (n.u.)
%   sw       1 x samples logical, movement on/off signal built from the accelerometer events
%
%   Each sample depends on past samples only: subtract the resting mean, rectify, causal
%   moving average, set values below the noise threshold to zero, divide by the scaling
%   factor, clip at 1.

X = [];
for is = 1:numel(muscles)
    x = getSignal(idTrial, struct('sTable', 'emgraw', 'sSignal', muscles{is}), []);
    x = x(~isnan(x)); x = x(:)';
    x = abs(x - F.metaNoise.(sKey).(muscles{is}).centroid);
    x = filter(ones(1, nMA) / nMA, 1, x);
    x(x < F.thresholds.(sKey).(muscles{is})) = 0;
    x = x / F.scalors.(sKey).(tKey).(muscles{is});
    x(x > 1) = 1;
    X(is, :) = x; %#ok<AGROW>
end
N  = size(X, 2);
sw = getSignal(idTrial, struct('sTable', 'state', 'sSignal', 'switch'), []);
sw = sw(~isnan(sw));
sw = interp1(linspace(0, 1, numel(sw)), sw(:)', linspace(0, 1, N)) > 0;
end
