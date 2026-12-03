"""Build Fig 5: decoded movement sequence phase against the reference phase (panels c to n).

Input   code/data/fig05_phase_traces.mat
          traces.(config).(subject).(task).prediction: repetitions x 1000 samples (n.u.)
          config  = all | proximal | distal (EMG channels used for decoding)
          subject = S2, S3, S5 (subjects 1 to 3, 10 withheld repetitions per task)
                    S1 (subject 4, the unobserved subject, 25 repetitions per task)
        figures/build/fig05_schematic_top.png
          panels a and b and the heading, taken unchanged from the published figure
Output  figures/Fig5.tif (600 dpi, RGB, LZW)
        figures/source/figure5_regenerated.pdf

Each panel shows the mean decoded phase per task (line) with its 95% confidence interval
(band, 1.96 s.d. / sqrt(n)) against the reference phase (dashed diagonal), as in
code/fig05_phase_traces.m. Set BAND to "sd" to draw the standard deviation instead.

The phase resets to zero when a movement sequence ends, and after resampling this reset
occupies the last samples of every repetition (it starts at sample 996 of 1000 at the
earliest). All samples are drawn, as in the published figure and in
code/fig05_phase_traces.m, so every trace ends with the drop to zero at time 1.

The layout reproduces the published figure. All positions are given in pixels at 600 dpi,
measured from the top left corner of the page.

Run from any folder:  python figures/build/build_fig05.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from PIL import Image
from scipy.io import loadmat

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "code" / "data" / "fig05_phase_traces.mat"
SCHEMATIC = Path(__file__).resolve().parent / "fig05_schematic_top.png"
TIF = REPO / "figures" / "Fig5.tif"
PDF = REPO / "figures" / "source" / "figure5_regenerated.pdf"

DPI = 600
PT = DPI / 72                 # pixels per point
WIDTH, HEIGHT = 3531, 3284    # 5.88 x 5.47 in at 600 dpi

BAND = "ci95"                 # "ci95": 1.96 s.d. / sqrt(n);  "sd": standard deviation
N_TRIM = 0                    # number of final samples left out of the drawing (0 = draw all)

CONFIGS = ("all", "proximal", "distal")
ROW_LABELS = ("using all muscles", "using prox. arm musc.", "using dist. arm musc.")
SUBJECTS = ("S2", "S3", "S5", "S1")
COLUMN_TITLES = ("subject 1", "subject 2", "subject 3", "subject 4")
TASKS = ("grasp", "grip", "pronate")
PANEL_LETTERS = "cdefghijklmn"

# Colours of the published figure
INK = "#231F20"               # axes, tick labels, titles, reference line
LABEL_INK = "#110F0D"         # axis labels and panel letters
TASK_COLOUR = {"grasp": "#231F20", "grip": "#CE8ACB", "pronate": "#4EC18B"}
BOX_FILL, BOX_EDGE, BOX_TEXT = "#F8F8F8", "#CECDCD", "#A7A5A6"

# Layout (pixels)
COL_LEFT = (354, 1160, 1966, 2772)
PANEL_WIDTH = 723.5
ROW_TOP = (1253, 1902, 2559)
ROW_BOTTOM = (1800, 2449, 3107)
TICKS = (0, 0.2, 0.4, 0.6, 0.8, 1)
TICK_LABELS = ("0", "0.2", "0.4", "0.6", "0.8", "1")
TICK_LENGTH = 8
BOX = (2744, 1142, 3516, 3195)          # left, top, right, bottom of the grey box outline
BOX_CAPTION_BASELINE = 1109
TITLE_BASELINE = 1207
LETTER_OFFSET = (31, 72)                # from the top left corner of a panel to the letter
YTICK_LABEL_CENTRE = 292
XTICK_LABEL_BASELINE = 3176
ROW_LABEL_BASELINE = 203
YLABEL_BASELINE = 85.5
XLABEL_BASELINE = 3257
LEGEND_LINE = (721, 785)
LEGEND_Y = (1594, 1648, 1703, 1757)
LEGEND_TEXT_LEFT = 803

LINE_WIDTH = 0.75
REFERENCE_DASHES = (6, 6)               # points
LEGEND_DASHES = (25 / PT, 14 / PT)      # two dashes in the legend sample

plt.rcParams.update({
    "font.family": "Arial",
    "pdf.fonttype": 42,                 # embed TrueType so the text stays editable
    "axes.linewidth": 0.25,
    "lines.linewidth": LINE_WIDTH,
    "lines.scale_dashes": False,
    "lines.solid_capstyle": "butt",
    "lines.dash_capstyle": "butt",
    "lines.solid_joinstyle": "round",
})


def fx(x):
    """Pixel column -> figure fraction."""
    return x / WIDTH


def fy(y):
    """Pixel row (from the top) -> figure fraction."""
    return 1 - y / HEIGHT


def load():
    """Return prediction[config][subject][task] as repetitions x samples arrays."""
    traces = loadmat(DATA, squeeze_me=True, struct_as_record=False)["traces"]
    return {c: {s: {t: np.asarray(getattr(getattr(getattr(traces, c), s), t).prediction, float)
                    for t in TASKS} for s in SUBJECTS} for c in CONFIGS}


def mean_band(prediction):
    """Mean across repetitions and the half width of the band."""
    mean = prediction.mean(axis=0)
    sd = prediction.std(axis=0, ddof=1)
    half = 1.96 * sd / np.sqrt(prediction.shape[0]) if BAND == "ci95" else sd
    return mean, half


def draw_panel(ax, panel):
    """Mean and band per task and the reference diagonal, in the drawing order of the published figure."""
    n = next(iter(panel.values())).shape[1]
    time = np.linspace(0, 1, n)[:n - N_TRIM]

    def task_trace(task):
        mean, half = mean_band(panel[task])
        mean, half = mean[:n - N_TRIM], half[:n - N_TRIM]
        ax.plot(time, mean, color=TASK_COLOUR[task], alpha=0.9, clip_on=False)
        ax.fill_between(time, mean - half, mean + half, color=TASK_COLOUR[task], alpha=0.2, linewidth=0)

    task_trace("grasp")
    task_trace("grip")
    ax.plot([0, 1], [0, 1], color=INK, dashes=REFERENCE_DASHES)
    task_trace("pronate")

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks(TICKS)
    ax.set_yticks(TICKS)
    ax.tick_params(direction="in", length=TICK_LENGTH / PT, width=0.25, color=INK,
                   labelbottom=False, labelleft=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK)
    ax.patch.set_visible(False)


def build():
    prediction = load()
    fig = plt.figure(figsize=(WIDTH / DPI, HEIGHT / DPI), dpi=DPI, facecolor="white")

    # Grey box that marks the unobserved subject
    left, top, right, bottom = BOX
    fig.add_artist(Rectangle((fx(left), fy(bottom)), fx(right) - fx(left), fy(top) - fy(bottom),
                             facecolor=BOX_FILL, edgecolor=BOX_EDGE, linewidth=0.25, zorder=0))
    fig.text(fx(COL_LEFT[-1] + PANEL_WIDTH / 2), fy(BOX_CAPTION_BASELINE), "unobserved subject",
             fontsize=8, color=BOX_TEXT, ha="center", va="baseline")

    for i, config in enumerate(CONFIGS):
        top, bottom = ROW_TOP[i], ROW_BOTTOM[i]
        for j, subject in enumerate(SUBJECTS):
            left = COL_LEFT[j]
            ax = fig.add_axes([fx(left), fy(bottom), PANEL_WIDTH / WIDTH, (bottom - top) / HEIGHT])
            draw_panel(ax, prediction[config][subject])

            fig.text(fx(left + LETTER_OFFSET[0]), fy(top + LETTER_OFFSET[1]),
                     PANEL_LETTERS[i * len(SUBJECTS) + j] + ".",
                     fontsize=10, fontweight="bold", color=LABEL_INK, va="baseline")
            if i == 0:
                fig.text(fx(left + PANEL_WIDTH / 2), fy(TITLE_BASELINE), COLUMN_TITLES[j],
                         fontsize=8, color=INK, ha="center", va="baseline")
            if j == 0:
                fig.text(fx(ROW_LABEL_BASELINE), fy((top + bottom) / 2), ROW_LABELS[i], fontsize=7.5,
                         color=INK, rotation=90, rotation_mode="anchor", ha="center", va="baseline")
                for value, label in zip(TICKS, TICK_LABELS):
                    fig.text(fx(YTICK_LABEL_CENTRE), fy(bottom - value * (bottom - top)), label,
                             fontsize=7, color=INK, ha="center", va="center")
            if i == len(CONFIGS) - 1:
                for value, label in zip(TICKS, TICK_LABELS):
                    fig.text(fx(left + value * PANEL_WIDTH), fy(XTICK_LABEL_BASELINE), label,
                             fontsize=7, color=INK, ha="center", va="baseline")

    # Shared axis labels
    fig.text(fx(YLABEL_BASELINE), fy((ROW_TOP[0] + ROW_BOTTOM[-1]) / 2), "decoded movement sequence phase, n.u.",
             fontsize=10, color=LABEL_INK, rotation=90, rotation_mode="anchor", ha="center", va="baseline")
    fig.text(fx((COL_LEFT[0] + COL_LEFT[-1] + PANEL_WIDTH) / 2), fy(XLABEL_BASELINE), "time, n.u.",
             fontsize=8, color=LABEL_INK, ha="center", va="baseline")

    # Legend in panel c
    entries = [(task, dict(color=TASK_COLOUR[task], alpha=0.9)) for task in TASKS]
    entries.append(("reference", dict(color=INK, dashes=LEGEND_DASHES)))
    for y, (label, style) in zip(LEGEND_Y, entries):
        fig.add_artist(Line2D([fx(LEGEND_LINE[0]), fx(LEGEND_LINE[1])], [fy(y), fy(y)], linewidth=1, **style))
        fig.text(fx(LEGEND_TEXT_LEFT), fy(y + 15), label, fontsize=7, color=INK, va="baseline")

    return fig


def save(fig):
    """Write the 600 dpi RGB TIFF and the PDF, with the schematic placed above the panels."""
    schematic = Image.open(SCHEMATIC).convert("RGB")
    seam = schematic.height
    assert schematic.width == WIDTH, "the schematic strip must span the page width"

    # TIFF: the schematic is pasted unchanged over the empty top of the rendered page.
    fig.canvas.draw()
    page = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    assert page.shape[:2] == (HEIGHT, WIDTH), f"rendered {page.shape[1]} x {page.shape[0]}"
    assert (page[:seam] == 255).all(), "the panels reach into the schematic strip"
    page[:seam] = np.asarray(schematic)
    Image.fromarray(page).save(TIF, compression="tiff_lzw", dpi=(DPI, DPI))

    # PDF: vector panels with the schematic embedded as an image at its native resolution.
    ax = fig.add_axes([0, fy(seam), 1, seam / HEIGHT])
    ax.imshow(np.asarray(schematic), interpolation="none", aspect="auto")
    ax.axis("off")
    PDF.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PDF, metadata={"Title": "Fig5", "CreationDate": None})


def main():
    fig = build()
    save(fig)
    plt.close(fig)
    print(f"wrote {TIF.relative_to(REPO)} and {PDF.relative_to(REPO)}")


if __name__ == "__main__":
    main()
