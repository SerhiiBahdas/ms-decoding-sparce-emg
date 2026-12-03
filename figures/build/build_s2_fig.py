"""Build S2 Fig, the workflow diagram of template construction and packet decoding.

Panel a follows one movement repetition of one muscle from the raw recording to the
task template. Panel b follows one 14 ms packet of the unobserved participant through
the decoder, and the framed panel below it opens the template-matching step. Every
trace is a recording of this study, read from code/data/figS2_workflow_example.mat,
which code/provenance/export_s2_fig_data.m writes.

The drawing uses the conventions of Fig 2 at the same scale (Helvetica Light labels,
1 pt strokes, numbered black badges, blue for quantities taken from earlier
recordings, red for the decoded index). All coordinates are in points, measured from
the top left corner of the art. Helvetica Light, Regular and Bold are used when
installed.

Outputs
    figures/S2_Fig.tif            600 dpi, RGB, LZW, 2937 px wide as Fig 2
    figures/source/figure_S2.pdf  vector, art centred on a 612 pt wide page

Usage
    python figures/build/build_s2_fig.py
    python figures/build/build_s2_fig.py --check    (also report colliding labels)
"""

import argparse
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.transforms import Bbox
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "code" / "data" / "figS2_workflow_example.mat"
OUT_DIR_TIF = REPO / "figures"
OUT_DIR_PDF = REPO / "figures" / "source"

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
logging.getLogger("fontTools").setLevel(logging.ERROR)

# ------------------------------------------------------------------ style, as in Fig 2
matplotlib.rcParams.update({
    "pdf.fonttype": 42,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Helvetica:weight=300",
    "mathtext.it": "Helvetica:weight=300:style=oblique",
    "mathtext.bf": "Helvetica:bold",
    "mathtext.fallback": "stixsans",
})
FAMILY = ["Helvetica", "Arial", "DejaVu Sans"]
FACES = {
    "light": FontProperties(family=FAMILY, weight=300),
    "oblique": FontProperties(family=FAMILY, weight=300, style="oblique"),
    "regular": FontProperties(family=FAMILY, weight=400),
    "bold": FontProperties(family=FAMILY, weight=700),
}

RED = "#C92200"
BLUE = "#4899C3"
GREY = "#8E8E8E"
FS = 8.0            # labels
FS_VAR = 10.0       # variables and formulas
FS_PANEL = 12.0     # panel letters
LW = 1.0            # boxes and arrows
R_BADGE = 5.88      # radius of the numbered badges
HEAD_L, HEAD_W = 5.18, 5.98
THUMB = 48.24       # side of a recording thumbnail
SMALL = 22.75       # height of a one-line box
TALL = 28.0         # height of a two-line box
LABEL_GAP = 2.6     # label baseline above a box
BADGE_GAP = 17.4    # badge centre above a box

W = 352.44          # art width
H = 536.04          # art height
MARGIN = 6.0        # white border around the art, so that no frame sits on the edge of the file
PAGE_W = 612.0      # PDF page width
PAGE_PAD = 14.0     # white band above and below the art on the PDF page
X0 = 13.4           # left edge of the boxes, the panel letters hang left of it

fig = plt.figure(figsize=((W + 2 * MARGIN) / 72, (H + 2 * MARGIN) / 72), dpi=600)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(-MARGIN, W + MARGIN)
ax.set_ylim(H + MARGIN, -MARGIN)
ax.axis("off")

TEXTS = []          # (artist, may overlap artwork) for the layout check


# ------------------------------------------------------------------ primitives
def text(x, y, s, size=FS, face="light", color="k", ha="center", va="baseline", over=False, **kw):
    """Text with its baseline at y. Strings in $...$ use the oblique face."""
    t = ax.text(x, y, s, fontproperties=FACES[face], color=color, ha=ha, va=va, zorder=6, **kw)
    t.set_fontsize(size)
    TEXTS.append((t, over))
    return t


def var(x, y, s, color="k", ha="center", size=FS_VAR, over=False):
    """A variable or formula in the oblique face."""
    return text(x, y, f"${s}$", size=size, color=color, ha=ha, over=over)


def width(t):
    """Width of a text artist in points."""
    return t.get_window_extent(fig.canvas.get_renderer()).width * 72.0 / fig.dpi


def box(x, y, w, h, lw=LW, fill="white"):
    """Rectangle with its top left corner at (x, y). Returns the patch used for clipping."""
    face = Rectangle((x, y), w, h, facecolor=fill, edgecolor="none", zorder=1)
    ax.add_patch(face)
    ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor="k", linewidth=lw,
                           joinstyle="miter", zorder=4))
    return face


def line(xs, ys, color="k", lw=LW, z=3, clip=None, **kw):
    (ln,) = ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="butt",
                    solid_joinstyle="miter", zorder=z, **kw)
    if clip is not None:
        ln.set_clip_path(clip)
    return ln


def arrow(points, color="k", lw=LW):
    """Polyline that ends in a solid triangular head at the last point."""
    p = np.asarray(points, float)
    d = p[-1] - p[-2]
    d = d / np.hypot(*d)
    n = np.array([-d[1], d[0]])
    base = p[-1] - HEAD_L * d
    q = np.vstack([p[:-1], base])
    line(q[:, 0], q[:, 1], color=color, lw=lw, z=5)
    ax.add_patch(Polygon([p[-1], base + n * HEAD_W / 2, base - n * HEAD_W / 2],
                         closed=True, facecolor=color, edgecolor="none", zorder=5))


def badge(x, y, s):
    ax.add_patch(Circle((x, y), R_BADGE, facecolor="k", edgecolor="none", zorder=6))
    t = ax.text(x, y + 0.2, s, fontproperties=FACES["regular"], color="w",
                ha="center", va="center_baseline", zorder=7)
    t.set_fontsize(FS)


def step(n, name, x, top):
    """Badge and label centred above a box whose top edge is at top."""
    badge(x, top - BADGE_GAP, str(n))
    text(x, top - LABEL_GAP, name)


def formula_box(xc, yc, w, content, h=SMALL):
    box(xc - w / 2, yc - h / 2, w, h)
    var(xc, yc + 3.5, content)


def words_box(xc, yc, w, lines):
    box(xc - w / 2, yc - TALL / 2, w, TALL)
    for i, s in enumerate(lines):
        text(xc, yc - 2.2 + 9.6 * i, s, face="regular")


def trace(clip, x, y, w, h, t, v, tlim, vlim, color="k", lw=0.6, z=2):
    """Draw v(t) inside the rectangle (x, y, w, h); vlim maps onto bottom and top."""
    t = np.asarray(t, float)
    v = np.asarray(v, float)
    keep = (t >= tlim[0]) & (t <= tlim[1])
    px = x + (t[keep] - tlim[0]) / (tlim[1] - tlim[0]) * w
    py = y + h - (v[keep] - vlim[0]) / (vlim[1] - vlim[0]) * h
    return line(px, py, color=color, lw=lw, z=z, clip=clip)


def steps(clip, x, y, w, h, t, v, tlim, vlim, color="k", lw=0.8, z=2.5):
    """As trace, for a quantity held constant between packets."""
    px = x + (np.asarray(t, float) - tlim[0]) / (tlim[1] - tlim[0]) * w
    py = y + h - (np.asarray(v, float) - vlim[0]) / (vlim[1] - vlim[0]) * h
    (ln,) = ax.step(px, py, where="post", color=color, linewidth=lw, zorder=z)
    ln.set_clip_path(clip)


def xmap(x, w, t, tlim):
    return x + (np.asarray(t, float) - tlim[0]) / (tlim[1] - tlim[0]) * w


def span(v, lo=0.5, hi=99.5):
    """Robust range of a signal with a small margin."""
    a, b = np.nanpercentile(v, [lo, hi])
    pad = 0.08 * (b - a if b > a else 1.0)
    return a - pad, b + pad


# ------------------------------------------------------------------ data
def load(path):
    if not Path(path).exists():
        raise SystemExit(f"{path} not found. Run code/provenance/export_s2_fig_data.m first.")
    d = sio.loadmat(path, squeeze_me=True, struct_as_record=False)
    return d["panel_a"], d["panel_b"]


# ------------------------------------------------------------------ panel a
def panel_a(A):
    y1 = 54.0                 # upper row, centre
    y2 = y1 + 68.0            # lower row, centre
    ev = np.asarray(A.t_events, float)
    tlim = (ev[0] - 0.3, ev[3] + 0.3)      # time shown in the thumbnails, s after movement start

    text(0, 9.6, "a.", size=FS_PANEL, face="bold", ha="left")
    text(X0 + 6, 9.6, "offline template construction", ha="left")

    # raw recording of one repetition
    top = y1 - THUMB / 2
    c = box(X0, top, THUMB, THUMB)
    raw = np.asarray(A.raw, float) - np.nanmedian(A.raw)
    lim = np.nanpercentile(np.abs(raw), 99.9) * 1.25
    trace(c, X0, top + 2, THUMB, THUMB - 4, A.t_raw, raw, tlim, (-lim, lim), lw=0.25)
    text(X0 + THUMB / 2, top - LABEL_GAP, "movement trial")
    text(X0 + 2.2, top + THUMB - 2.8, "u", size=FS_VAR, ha="left", over=True)

    # processing
    xp, wp = 99.4, 44.0
    arrow([(X0 + THUMB, y1), (xp - wp / 2, y1)])
    words_box(xp, y1, wp, ["Fig 2", "Steps 1-7"])
    step(1, "process", xp, y1 - TALL / 2)

    # the repetition cut at its four events
    xc, wc = 135.0, 137.0
    arrow([(xp + wp / 2, y1), (xc, y1)])
    c = box(xc, top, wc, THUMB)
    trace(c, xc, top + 14, wc, THUMB - 17, A.t_processed, A.processed, tlim,
          (0, float(np.nanmax(A.processed)) * 1.05), lw=0.8)
    xe = xmap(xc, wc, ev, tlim)
    for x in xe:
        line([x, x], [top, top + THUMB], color=BLUE, lw=0.6, z=2)
    for name, xa, xb in zip(["Reach", "Transfer", "Return"], xe[:-1], xe[1:]):
        text((xa + xb) / 2, top + 9.2, name, face="regular", over=True)
    step(2, "cut into chunks", xc + wc / 2, top)

    # accelerometer and force sensor, the sources of the events; their line rises into the first cut
    xj = float(xe[0])
    for name, events, t, v, dy in [("accelerometer", ev[[0, 3]], A.t_acc, A.acc, -27.0),
                                   ("force sensor", ev[[1, 2]], A.t_force, A.force, 6.0)]:
        ty, th = y2 + dy, 21.0
        c = box(X0, ty, THUMB, th)
        trace(c, X0, ty + 2.5, THUMB, th - 5, t, v, tlim, span(v), lw=0.5)
        for x in xmap(X0, THUMB, events, tlim):
            line([x, x], [ty, ty + th], color=BLUE, lw=0.6, z=2)
        text(X0 + THUMB / 2, ty - LABEL_GAP, name)
        line([X0 + THUMB, xj], [ty + th / 2, ty + th / 2], color=BLUE, z=5)
    arrow([(xj, y2 + 16.5), (xj, top + THUMB)], color=BLUE)
    text(X0 + THUMB + 4, y2 - 16.5 - 2.4, "start, end", color=BLUE, ha="left")
    text(X0 + THUMB + 4, y2 + 16.5 - 2.4, "contact, release", color=BLUE, ha="left")

    # rescaling and resampling
    xr, wr = 318.0, 60.0
    arrow([(xc + wc, y1), (xr - wr / 2, y1)])
    words_box(xr, y1, wr, ["mean share", "1,000 samples"])
    step(3, "rescale, resample", xr, y1 - TALL / 2)

    # the average of all repetitions, the template
    xt, wt = 156.0, 80.0
    tt = y2 - THUMB / 2
    arrow([(xr, y1 + TALL / 2), (xr, y2), (xt + wt, y2)])
    text((xr + xt + wt) / 2, y2 - 3.0, "75 repetitions")
    c = box(xt, tt, wt, THUMB)
    reps = np.asarray(A.reps1000, float)
    k = np.arange(reps.shape[1])
    vlim = (0, float(np.nanpercentile(reps, 99.8)) * 1.05)
    for r in reps:
        trace(c, xt, tt + 3, wt, THUMB - 5, k, r, (0, k[-1]), vlim, color="#9A9A9A", lw=0.2)
    trace(c, xt, tt + 3, wt, THUMB - 5, k, np.asarray(A.template, float), (0, k[-1]), vlim, lw=1.2, z=3)
    xm = xt + wt / 2
    badge(xm - 20.5, tt - 7.4, "4")
    text(xm + 7.5, tt - 4.5, "average")
    return xm, tt + THUMB


# ------------------------------------------------------------------ panel b
def panel_b(B, x_template, y_template):
    yh = 173.0                # header baseline
    y1 = yh + 48.0            # upper row, centre
    y3 = y1 + 66.0            # lower row, centre
    rate = float(B.rate_hz)

    text(0, yh, "b.", size=FS_PANEL, face="bold", ha="left")
    text(X0 + 6, yh, "decoding of each 14 ms packet", ha="left")

    # raw EMG that ends with the new packet
    top = y1 - THUMB / 2
    c = box(X0, top, THUMB, THUMB)
    t = np.asarray(B.t_stretch, float)
    raw = np.asarray(B.raw, float)
    raw = raw - np.nanmedian(raw, axis=1, keepdims=True)
    tlim = (-0.100, 0.0)
    xpk = float(xmap(X0, THUMB, -float(B.packet_samples) / rate, tlim))
    ax.add_patch(Rectangle((xpk, top), X0 + THUMB - xpk, THUMB, facecolor="#D9D9D9", edgecolor="none", zorder=1.5))
    rows = raw.shape[0]
    rh = (THUMB - 4) / rows
    lim = np.nanpercentile(np.abs(raw), 99.9) * 1.1
    for i in range(rows):
        trace(c, X0, top + 2 + i * rh, THUMB, rh, t, raw[i], tlim, (-lim, lim), lw=0.25)
    text(X0 + THUMB / 2, top - LABEL_GAP, "new packet")

    # processing with the constants of the user
    xp, wp = 99.4, 44.0
    arrow([(X0 + THUMB, y1), (xp - wp / 2, y1)])
    words_box(xp, y1, wp, ["Fig 2", "Steps 1-6"])
    step(1, "process", xp, y1 - TALL / 2)
    arrow([(xp, y1 + TALL / 2 + 19), (xp, y1 + TALL / 2)], color=BLUE)
    text(xp, y1 + TALL / 2 + 27.5, "calibration", color=BLUE)

    # processed activity, the last 50 ms form the decoding window
    xw = 137.0
    arrow([(xp + wp / 2, y1), (xw, y1)])
    c = box(xw, top, THUMB, THUMB)
    tlim = (-0.300, 0.0)
    xwin = float(xmap(xw, THUMB, -float(B.window_samples) / rate, tlim))
    ax.add_patch(Rectangle((xwin, top), xw + THUMB - xwin, THUMB, facecolor="#D9D9D9", edgecolor="none", zorder=1.5))
    X = np.asarray(B.processed, float)
    vmax = float(np.nanmax(X[:, t >= tlim[0]])) * 1.08
    for i in range(X.shape[0]):
        trace(c, xw, top + 3, THUMB, THUMB - 6, t, X[i], tlim, (0, vmax), lw=0.6)
    step(2, "last 50 ms", xw + THUMB / 2, top)

    # template matching, opened in the framed panel below
    xa, xb = 149.0, 210.0
    xin = xw + THUMB / 2
    arrow([(xin, top + THUMB), (xin, y3 - SMALL / 2)])
    var(xin - 4, y3 - SMALL / 2 - 10.5, "x_m(s)", ha="right")
    box(xa, y3 - SMALL / 2, xb - xa, SMALL)
    text((xa + xb) / 2 - 9.5, y3 + 3.5, "max", size=FS_VAR)
    var((xa + xb) / 2 + 11.5, y3 + 3.5, "r(i)")
    badge((xin + x_template) / 2, y3 - SMALL / 2 - 9.0, "3")

    # template from panel a
    arrow([(x_template, y_template), (x_template, y3 - SMALL / 2)], color=BLUE)
    text(x_template + 4.5, y_template + 13.5, "template", color=BLUE, ha="left")
    var(x_template + 38.5, y_template + 13.5, "T_m", color=BLUE, ha="left")

    # movement on/off signal from the accelerometer
    ty = y3 - THUMB / 2
    c = box(X0, ty, THUMB, THUMB)
    ts = np.asarray(B.t_span, float)
    tr = (float(ts[0]), float(ts[-1]))
    trace(c, X0, ty + 18, THUMB, THUMB - 21, B.t_acc, B.acc, tr, span(B.acc), lw=0.5)
    steps(c, X0, ty + 4, THUMB, 10, ts, B.on_off, tr, (0, 1), color=BLUE, lw=LW)
    text(X0 + THUMB / 2, ty - LABEL_GAP, "movement on/off")
    arrow([(X0 + THUMB, y3), (xa, y3)], color=BLUE)
    text(X0 + THUMB + 4, y3 - 2.4, "start, reset", color=BLUE, ha="left")

    # decoded index, phase and read-out of a missing channel
    xk = xb + 16.0
    xo = W - THUMB - 0.5
    xf, wf = 260.0, 44.0
    line([xb, xk], [y3, y3], z=5)
    var((xb + xk) / 2, y3 - 2.6, "k_t")
    arrow([(xk, y3), (xk, y1), (xf - wf / 2, y1)])
    formula_box(xf, y1, wf, r"k_t\,/\,1000")
    step(4, "phase", xf, y1 - SMALL / 2)
    arrow([(xf + wf / 2, y1), (xo, y1)])

    c = box(xo, top, THUMB, THUMB)
    trace(c, xo, top + 4, THUMB, THUMB - 8, ts, B.phase_reference, tr, (0, 1.02), color=GREY, lw=1.0)
    steps(c, xo, top + 4, THUMB, THUMB - 8, ts, B.phase_decoded, tr, (0, 1.02))
    xd = float(xmap(xo, THUMB, float(B.t_packet), tr))
    yd = top + THUMB - 4 - float(B.phase_t) / 1.02 * (THUMB - 8)
    ax.add_patch(Circle((xd, yd), 1.7, facecolor=RED, edgecolor="none", zorder=3))
    var(xo + 3.0, top + 10.5, r"\varphi_t", ha="left", over=True)
    text(xo + THUMB, top + THUMB + 8.6, "reference", color=GREY, ha="right")

    xm, wm = 260.0, 40.0
    arrow([(xk, y3), (xm - wm / 2, y3)])
    formula_box(xm, y3, wm, "T_m(k_t)")
    step(5, "missing channel", xm, y3 - SMALL / 2)
    arrow([(xm + wm / 2, y3), (xo, y3)])
    c = box(xo, ty, THUMB, THUMB)
    both = np.r_[np.asarray(B.missing_measured, float), np.asarray(B.missing_readout, float)]
    vl = (0, float(np.nanmax(both)) * 1.08)
    trace(c, xo, ty + 3, THUMB, THUMB - 6, ts, B.missing_measured, tr, vl, color=GREY, lw=1.0)
    steps(c, xo, ty + 3, THUMB, THUMB - 6, ts, B.missing_readout, tr, vl)
    text(xo + THUMB, ty + THUMB + 8.6, "measured", color=GREY, ha="right")

    return xa, xb, y3 + SMALL / 2


# ------------------------------------------------------------------ the matching step, opened
def matching(B, xa, xb, ytop):
    yp = ytop + 46.0          # top of the framed panel
    yb = H - 0.5              # bottom of the framed panel
    xl, xr = X0, W - 0.5

    # grey wedge that opens the box into the panel
    grad = np.linspace(0, 1, 64)[:, None, None]
    rgb = (1 - grad) * np.array([220, 222, 223]) / 255 + grad * np.array([249, 249, 248]) / 255
    im = ax.imshow(np.repeat(rgb, 2, axis=1), extent=(xl, xr, yp, ytop), aspect="auto", zorder=0,
                   interpolation="bilinear")
    wedge = Polygon([(xa, ytop), (xb, ytop), (xr, yp), (xl, yp)], closed=True, facecolor="none",
                    edgecolor="none", zorder=0)
    ax.add_patch(wedge)
    im.set_clip_path(wedge)
    line([xa, xl], [ytop, yp], z=4)
    line([xb, xr], [ytop, yp], z=4)
    line([xl, xl, xr, xr], [yp, yb, yb, yp], z=4)
    text((xa + xb) / 2, yp - 11.5, "find the best-matching portion of the template")

    seg = np.asarray(B.segment, float)
    win = np.asarray(B.window, float)
    idx = np.asarray(B.segment_index, float)
    r = np.asarray(B.r, float)
    ri = np.asarray(B.r_index, float)
    names = [str(s) for s in np.atleast_1d(B.channels)]
    i_star, k_t, k_prev, L = int(B.i_star), int(B.k_t), int(B.k_prev), int(B.L)
    j0 = i_star - int(idx[0])                     # position of the best-matching portion in the segment

    # template sample axis shared by the two parts
    px0, dx = 66.0, 5.0

    def X(i):
        return px0 + (np.asarray(i, float) - idx[0]) * dx

    x_star, x_k = float(X(i_star)), float(X(k_t))

    # i. window on the template segment, one row per channel
    badge(xl + 13.5, yp + 12.5, "i")
    text(xl + 23.5, yp + 15.3, "50 ms window on the 150 ms template segment", face="regular", ha="left")
    xkey = xr - 74.0
    line([xkey, xkey + 10], [yp + 12.6, yp + 12.6], lw=1.0)
    var(xkey + 13, yp + 15.3, "x_m(s)", ha="left")
    line([xkey + 46, xkey + 56], [yp + 12.6, yp + 12.6], color=BLUE, lw=1.0)
    var(xkey + 59, yp + 15.3, "T_m", color=BLUE, ha="left")

    row0, pitch = yp + 45.0, 12.0
    rows_top, rows_bot = row0 - pitch / 2 - 1, row0 + (len(names) - 0.5) * pitch + 1
    ax.add_patch(Rectangle((x_star - dx / 2, rows_top), L * dx, rows_bot - rows_top, facecolor="#E4E4E4",
                           edgecolor="none", zorder=1))
    for m, name in enumerate(names):
        yc = row0 + m * pitch
        text(px0 - 7, yc + 2.9, name, face="regular", ha="right")
        portion = seg[m, j0:j0 + L]
        active = np.linalg.norm(win[m]) > 0 and np.linalg.norm(portion) > 0
        # The similarity ignores the amplitude of a channel, so the window is drawn at the
        # amplitude of the portion it is compared with, and every row has its own scale.
        w = win[m] * np.linalg.norm(portion) / np.linalg.norm(win[m]) if active else None
        both = np.r_[seg[m], w] if active else seg[m]
        lo, hi = float(np.min(both)), float(np.max(both))
        gain = (pitch - 3.4) / max(hi - lo, 0.02)
        line(X(idx), yc + ((lo + hi) / 2 - seg[m]) * gain, color=BLUE, lw=1.0)
        if active:
            line(X(i_star + np.arange(L)), yc + ((lo + hi) / 2 - w) * gain, lw=1.0, z=3.5)
        else:
            text(float(X(idx[-1])) + 5, yc + 2.9, "no activity", face="regular", color=GREY, ha="left")
    xk1 = float(X(k_prev))
    line([xk1, xk1], [rows_top - 4.5, rows_top - 0.5], lw=0.75)
    var(xk1, rows_top - 7.0, "k_{t{-}1}")
    arrow([(xr - 34, rows_top - 9.5), (xr - 6, rows_top - 9.5)], lw=0.9)
    text(xr - 37, rows_top - 6.7, "template sample", face="regular", ha="right")

    # ii. similarity of every portion against the template sample where it starts
    yh2 = rows_bot + 15.0
    badge(xl + 13.5, yh2 - 2.8, "ii")
    text(xl + 23.5, yh2, "similarity", face="regular", ha="left")
    var(xl + 60.0, yh2, "r(i)", ha="left")
    ry0, rh = yh2 + 31.0, 24.0
    rr = (r - np.nanmin(r)) / max(float(np.nanmax(r) - np.nanmin(r)), 1e-12)
    line(X(ri), ry0 - rr * rh, lw=1.0)
    ax.plot(X(ri), ry0 - rr * rh, ls="none", marker="o", ms=1.7, mfc="k", mec="none", zorder=3)
    ax.add_patch(Circle((x_star, ry0 - rh), 2.2, facecolor=RED, edgecolor="none", zorder=5))

    # start of the best-matching portion and the decoded index
    line([x_star, x_star], [rows_top, ry0 + 4], color=RED, lw=1.0, z=3.2, dashes=(4.5, 3.0))
    line([x_k, x_k], [rows_top, ry0 + 4], color=RED, lw=1.0, z=3.2)
    text(x_star, ry0 + 14.0, "i*", size=FS_VAR, face="oblique", color=RED)
    # k_t = i* + L in bold, set right of the line where there is room, otherwise left of it
    if x_k + 58 < xr:
        t = var(x_k - 2.5, ry0 + 14.0, r"\mathbf{k_t}", color=RED, ha="left")
        text(x_k - 2.5 + width(t) + 2.6, ry0 + 14.0, "= i* + L", size=FS_VAR, face="bold", color=RED, ha="left")
    else:
        t = text(x_k + 4.5, ry0 + 14.0, "= i* + L", size=FS_VAR, face="bold", color=RED, ha="right")
        var(x_k + 4.5 - width(t) - 2.6, ry0 + 14.0, r"\mathbf{k_t}", color=RED, ha="right")


# ------------------------------------------------------------------ layout check
def check_layout():
    """Report text that leaves the art or collides with other text."""
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    to_pt = 72.0 / fig.dpi
    boxes = []
    for t, over in TEXTS:
        b = t.get_window_extent(rend)
        boxes.append((t.get_text(), over, Bbox([[b.x0 * to_pt, b.y0 * to_pt], [b.x1 * to_pt, b.y1 * to_pt]])))
    problems = []
    for s, _, b in boxes:
        if (b.x0 < MARGIN - 0.3 or b.x1 > W + MARGIN + 0.3
                or b.y0 < MARGIN - 0.3 or b.y1 > H + MARGIN + 0.3):
            problems.append(f"outside the art  {s!r}")
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if boxes[i][2].overlaps(boxes[j][2]):
                problems.append(f"overlap  {boxes[i][0]!r}  {boxes[j][0]!r}")
    for p in problems:
        print(p)
    print(f"layout check, {len(boxes)} labels, {len(problems)} problems")


# ------------------------------------------------------------------ main
def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(DATA), help="example recordings (.mat)")
    parser.add_argument("--outdir", default=None, help="write both files here instead of figures/")
    parser.add_argument("--check", action="store_true", help="report labels that collide or leave the art")
    args = parser.parse_args()

    A, B = load(args.data)
    x_template, y_template = panel_a(A)
    xa, xb, ytop = panel_b(B, x_template, y_template)
    matching(B, xa, xb, ytop)
    if args.check:
        check_layout()

    out_tif = (Path(args.outdir) if args.outdir else OUT_DIR_TIF) / "S2_Fig.tif"
    out_pdf = (Path(args.outdir) if args.outdir else OUT_DIR_PDF) / "figure_S2.pdf"
    out_tif.parent.mkdir(parents=True, exist_ok=True)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    full_w, full_h = (W + 2 * MARGIN) / 72, (H + 2 * MARGIN) / 72
    side = (PAGE_W / 72 - full_w) / 2
    page = Bbox([[-side, -PAGE_PAD / 72], [full_w + side, full_h + PAGE_PAD / 72]])
    fig.savefig(out_pdf, bbox_inches=page)
    fig.canvas.draw()
    rgb = np.asarray(fig.canvas.buffer_rgba())[..., :3]
    Image.fromarray(rgb).save(out_tif, format="TIFF", compression="tiff_lzw", dpi=(600, 600))
    print(f"wrote {out_tif.name} {rgb.shape[1]} x {rgb.shape[0]} px and {out_pdf.name}")


if __name__ == "__main__":
    main()
