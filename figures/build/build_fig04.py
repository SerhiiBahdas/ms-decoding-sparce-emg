#!/usr/bin/env python3
"""Fig 4. Task templates of the 15 recorded muscles.

Reads code/data/task_templates.mat
    TEMPLATE.template.TMP1000.<TASK>.<CHANNEL>   1000-sample template (n.u.)
    phase_percent.<TASK>                         [reach, transfer, return] fractions of the sequence
    TASK = GRASP25, GRIP25, PRONATE25; the channel ADP is the abductor pollicis brevis (APB)

Each template is resampled to 100 points and drawn against normalized time, one panel per muscle,
with the three tasks overlaid. Dashed vertical lines mark the chunk boundaries of each task
(cumulative sum of the first two entries of phase_percent). The panel positions, line weights,
colours and label positions repeat the artwork of the published figure.

Writes figures/Fig4.tif (600 dpi, RGB, LZW) and figures/source/figure4_regenerated.pdf.
Run from any folder:  python figures/build/build_fig04.py
"""
import io
from pathlib import Path

import numpy as np
import scipy.io as sio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "code" / "data" / "task_templates.mat"
TIF = REPO / "figures" / "Fig4.tif"
PDF = REPO / "figures" / "source" / "figure4_regenerated.pdf"

DPI = 600
WIDTH_PX, HEIGHT_PX = 4094, 3436                       # 6.82 x 5.73 in at 600 dpi
W, H = WIDTH_PX * 72 / DPI, HEIGHT_PX * 72 / DPI       # canvas size in points

TASKS = [("grasp", "GRASP25", "#3399FF"), ("grip", "GRIP25", "#CC3300"), ("pronate", "PRONATE25", "#000000")]
MUSCLES = [("DELT_A", "DeltA"), ("DELT_M", "DeltM"), ("DELT_P", "DeltP"), ("BIC_SH", "BicSh"),
           ("BIC_LO", "BicLo"), ("TRI_LAT", "TriLat"), ("TRI_LO", "TriLo"), ("BRR", "BRR"),
           ("FCR", "FCR"), ("FDS", "FDS"), ("FCU", "FCU"), ("ECR", "ECR"),
           ("EDC", "EDC"), ("ECU", "ECU"), ("ADP", "APB")]
N_POINTS = 100                                         # samples per plotted template

# Layout in points, measured from the top-left corner of the canvas.
COL_LEFT = [35.648, 152.359, 269.069, 385.477]
COL_WIDTH = [101.716, 101.415, 101.415, 101.716]
ROW_TOP = [12.351, 105.403, 202.153, 298.205]
ROW_HEIGHT = [84.169, 84.169, 84.169, 83.867]
MUSCLE_LABEL_X = [9.496, 147.115, 264.829, 380.236]    # baseline of the rotated muscle name, per column
YTICK_LABEL_X = 25.29                                  # centre of the y tick labels (first column)
TICK_LABEL_DY = 2.11                                   # baseline of a y tick label below its tick
XTICK_LABEL_DY = 11.11                                 # baseline of the x tick labels below the axis
XTICK_LABEL_DX = {1: -1.505, 3: -3.92}                 # left edge of an x tick label relative to its tick, by label length

AXIS_COLOR = "#262626"
AXIS_WIDTH = 0.271
TICK_LENGTH = 1.016
GRID_ALPHA = 0.149
LINE_ALPHA = 0.7
FONT_SIZE = 10

plt.rcParams.update({
    "font.family": "Arial",
    "font.size": FONT_SIZE,
    "pdf.fonttype": 42,
    "lines.scale_dashes": False,                       # dash lengths are given in points
})


def fx(x):
    """Horizontal canvas position in points to figure fraction."""
    return x / W


def fy(y):
    """Vertical canvas position in points (from the top) to figure fraction."""
    return 1 - y / H


def load_templates(path):
    mat = sio.loadmat(path, squeeze_me=True, struct_as_record=False)
    templates = mat["TEMPLATE"].template.TMP1000
    phase_percent = mat["phase_percent"]
    curves, boundaries = {}, {}
    for _, key, _ in TASKS:
        task = getattr(templates, key)
        for channel, _ in MUSCLES:
            signal = np.asarray(getattr(task, channel), dtype=float).ravel()
            curves[key, channel] = np.interp(np.linspace(0, 1, N_POINTS), np.linspace(0, 1, signal.size), signal)
        boundaries[key] = np.cumsum(np.asarray(getattr(phase_percent, key), dtype=float))[:2]
    return curves, boundaries


def draw_panel(fig, index, channel, label, curves, boundaries):
    row, col = divmod(index, 4)
    left, top, width, height = COL_LEFT[col], ROW_TOP[row], COL_WIDTH[col], ROW_HEIGHT[row]
    bottom = top + height
    ax = fig.add_axes([fx(left), fy(bottom), width / W, height / H])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ticks = np.arange(0, 1.01, 0.2)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.tick_params(direction="in", length=TICK_LENGTH, width=AXIS_WIDTH, color=AXIS_COLOR,
                   labelbottom=False, labelleft=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(AXIS_WIDTH)
        ax.spines[side].set_color(AXIS_COLOR)
    for value in ticks[1:-1]:
        ax.axvline(value, color=AXIS_COLOR, alpha=GRID_ALPHA, lw=AXIS_WIDTH, zorder=2.1)
        ax.axhline(value, color=AXIS_COLOR, alpha=GRID_ALPHA, lw=AXIS_WIDTH, zorder=2.1)

    time = np.linspace(0, 1, N_POINTS)
    for order, (_, key, color) in zip((3.0, 3.1, 2.0), TASKS):          # pronate lies under grasp and grip
        ax.plot(time, curves[key, channel], color=color, alpha=LINE_ALPHA, lw=1.5,
                solid_joinstyle="round", solid_capstyle="butt", clip_on=False, zorder=order)
    for order, (_, key, color) in zip((4.0, 4.1, 4.2), TASKS):
        for boundary in boundaries[key]:
            ax.plot([boundary, boundary], [0, 1], color=color, alpha=LINE_ALPHA, lw=1.0,
                    linestyle=(0, (6.035, 3.6)), dash_capstyle="butt", zorder=order)

    fig.text(fx(MUSCLE_LABEL_X[col]), fy(top + height / 2), label, rotation=90, rotation_mode="anchor",
             ha="center", va="baseline", color=AXIS_COLOR)
    if col == 0:
        for value in ticks:
            fig.text(fx(YTICK_LABEL_X), fy(bottom - value * height + TICK_LABEL_DY), f"{value:g}",
                     ha="center", va="baseline", color=AXIS_COLOR)
    if index + 4 >= len(MUSCLES):                                       # lowest panel of each column
        for value in ticks:
            text = f"{value:g}"
            fig.text(fx(left + value * width + XTICK_LABEL_DX[len(text)]), fy(bottom + XTICK_LABEL_DY), text,
                     ha="left", va="baseline", color=AXIS_COLOR)


def draw_legend(fig):
    x_text, x_line = 397.91, (385.78, 395.17)
    fig.text(fx(385.477), fy(314.283), "Templates:", fontsize=9, ha="left", va="baseline", color="k")
    for (name, _, color), y_text, y_line in zip(TASKS, (324.427, 333.570, 342.712), (321.961, 331.473, 340.242)):
        fig.text(fx(x_text), fy(y_text), name, fontsize=9, ha="left", va="baseline", color="k")
        fig.add_artist(Line2D([fx(x_line[0]), fx(x_line[1])], [fy(y_line)] * 2, transform=fig.transFigure,
                              color=color, alpha=LINE_ALPHA, lw=3, solid_capstyle="butt"))
    x_text, x_line = 398.11, (385.99, 395.38)
    fig.text(fx(383.642), fy(355.701), "Chunk boundaries:", fontsize=9, ha="left", va="baseline", color="k")
    for (name, _, color), y_text, y_line in zip(TASKS, (365.831, 375.972, 385.115), (363.363, 373.875, 382.649)):
        fig.text(fx(x_text), fy(y_text), name, fontsize=9, ha="left", va="baseline", color="k")
        fig.add_artist(Line2D([fx(x_line[0]), fx(x_line[1])], [fy(y_line)] * 2, transform=fig.transFigure,
                              color=color, alpha=LINE_ALPHA, lw=3, linestyle=(0, (4, 2)), dash_capstyle="butt"))


def build(data=DATA, tif=TIF, pdf=PDF):
    curves, boundaries = load_templates(data)
    fig = plt.figure(figsize=(WIDTH_PX / DPI, HEIGHT_PX / DPI), dpi=DPI, facecolor="white")
    for index, (channel, label) in enumerate(MUSCLES):
        draw_panel(fig, index, channel, label, curves, boundaries)

    fig.text(fx(36.157), fy(7.505), "n.u.", ha="left", va="baseline", color=AXIS_COLOR)
    fig.text(fx(65.952), fy(408.785), "time, n.u.", ha="left", va="baseline", color=AXIS_COLOR)
    # chunk names in the first panel: baseline position and start of the rotated word
    for name, x, y in (("reach", 48.766, 40.386), ("transfer", 81.766, 49.272), ("return", 122.996, 41.496)):
        fig.text(fx(x), fy(y), name, rotation=90, rotation_mode="anchor", ha="left", va="baseline",
                 fontweight="bold", color="#555555")
    draw_legend(fig)

    pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(pdf)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=DPI)
    plt.close(fig)
    buffer.seek(0)
    Image.open(buffer).convert("RGB").save(tif, compression="tiff_lzw", dpi=(DPI, DPI))
    print(f"wrote {tif.relative_to(REPO)} and {pdf.relative_to(REPO)}")


if __name__ == "__main__":
    build()
