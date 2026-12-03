function phase = decode_phase(X, sw, TM, nPacket, nHist, nSkip, nSearch)
% DECODE_PHASE  Decode the phase of one trial packet by packet.
%
%   phase = replay.decode_phase(X, sw, TM, nPacket, nHist, nSkip, nSearch)
%
%   X        channels x samples, processed EMG (Steps 1-6 of Fig 2)
%   sw       1 x samples logical, movement on/off signal that starts and resets the decoder
%   TM       channels x template samples, task template of the same channels
%   nPacket  samples per packet
%   nHist    decoding window, samples
%   nSkip    subsampling factor applied to the decoding window
%   nSearch  search segment, template samples, centred on the previously decoded index
%   phase    1 x packets, decoded phase (n.u.), zero between movements
%
%   The steps reproduce offlinetest.dls_decode and offlinetest.locatesignal. After every
%   packet the most recent nHist samples are subsampled and compared with every portion of
%   equal length inside the search segment of the template. The similarity of a portion is
%   the dot product of window and portion divided by the product of their norms, computed
%   per channel and averaged across channels; channels without activity are skipped. The
%   template sample that follows the best-matching portion becomes the new index.

nTmp  = size(TM, 2);
N     = size(X, 2);
nPh   = floor(N / nPacket);
phase = zeros(1, nPh, 'single');
k     = 0;                                    % previously decoded template index
bGo   = false;
for ip = 1:nPh
    i = ip * nPacket;                         % last sample of the packet
    if sw(i) && ~bGo
        bGo = true;                           % movement starts
    elseif ~sw(i) && bGo
        bGo = false; k = 0;                   % movement ends, reset the phase
    end
    if bGo && i >= nHist
        win = X(:, i - nHist + 1:i);
        win = win(:, 1:nSkip:end);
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
            r(j) = mean(c, 'omitnan');        % channels without activity are skipped
        end
        [~, j] = max(r);
        k = (j - 1) + L - 1 + a;
        k = max(min(k, nTmp), 0) + 1;
        phase(ip) = k / nTmp;
    end
end
end
