#!/usr/bin/env python3
"""Fig 6. Phase-decoding error (RMSE) per repetition, by task and channel configuration.

Reads code/data/fig06_phase_rmse.mat
    rmse.config      EMG channels used for decoding: all | proximal | distal
    rmse.subject_id  database id (2, 3, 5 = manuscript Subjects 1-3, observed; 1 = Subject 4, unobserved)
    rmse.task        grasp | grip | pronate
    rmse.rmse        root-mean-square error between decoded and reference phase (n.u.)

Six panels: observed Subjects 1-3 (top row) and unobserved Subject 4 (bottom row), decoded with all,
proximal or distal channels. Each task shows a violin, a box plot and one marker per repetition,
following the MATLAB functions used for the published figure:
    violin   normal-kernel density estimate, bandwidth MAD / 0.6745 * (4 / (3 n))^(1/5), evaluated at
             100 points from min - 3 bandwidths to max + 3 bandwidths; within a panel the widest
             violin spans 0.9 of the task spacing and all violins have equal area
    box      quartiles (MATLAB quantile definition), median, whiskers to the most extreme
             repetitions within 1.5 interquartile ranges of the box
    markers  horizontal offset drawn uniformly within the density of the task at that RMSE
The y axes start at 0 and end on a labelled tick; the tails of the density estimates extend below 0.

Writes figures/Fig6.tif (600 dpi, RGB, LZW) and figures/source/figure6_regenerated.pdf.
Run from any folder:  python figures/build/build_fig06.py
"""
import io
from pathlib import Path

import numpy as np
import scipy.io as sio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "code" / "data" / "fig06_phase_rmse.mat"
TIF = REPO / "figures" / "Fig6.tif"
PDF = REPO / "figures" / "source" / "figure6_regenerated.pdf"

DPI = 600
WIDTH_PX, HEIGHT_PX = 3901, 3283                       # 6.50 x 5.47 in at 600 dpi
W, H = WIDTH_PX * 72 / DPI, HEIGHT_PX * 72 / DPI       # canvas size in points

TASKS = ["grasp", "grip", "pronate"]
OBSERVED, UNOBSERVED = [2, 3, 5], [1]                  # database ids
# panel letter, channel configuration, subjects, top of the y axis, tick step
PANELS = [("a.", "all", OBSERVED, 0.45, 0.05), ("b.", "proximal", OBSERVED, 0.7, 0.1), ("c.", "distal", OBSERVED, 0.45, 0.05),
          ("d.", "all", UNOBSERVED, 0.45, 0.05), ("e.", "proximal", UNOBSERVED, 0.45, 0.05), ("f.", "distal", UNOBSERVED, 0.45, 0.05)]
TITLES = {"all": "using all muscles", "proximal": "using proximal arm muscles", "distal": "using distal arm muscles"}

# Layout in points, measured from the top-left corner of the canvas.
AXIS_X = [39.623, 195.986, 349.339]                    # y axis of each column
AXIS_TOP = [43.083, 242.361]                           # top tick of each row
AXIS_LENGTH = 112.5                                    # 0 to the top tick; leaves room for the lowest density tail
BRACKET_Y = [176.855, 378.513]                         # category brackets of each row
TASK_X0, TASK_STEP = 25.174, 37.027                    # first task centre right of the y axis, task spacing
BRACKET_HALF = 16.123
TICK = 1.444
LETTER_X = [1.882, 161.261, 319.142]
TITLE_X = {"a.": 14.670, "b.": 174.705, "c.": 331.930, "d.": 15.326, "e.": 174.048, "f.": 329.252}
TITLE_Y = [27.481, 226.942]
HEADER_Y = [9.471, 207.410]
YLABEL_X = 10.467
XLABEL_Y = [187.881, 389.731]
TICK_LABEL_DX = {0.05: 11.52, 0.1: 9.15}               # y axis to the centre of its tick labels, by tick step
TICK_LABEL_DY = 2.264                                  # baseline of a tick label below its tick

INK = "#231F20"
GREY = "#878586"                                       # emphasised words of the two headings
BLUE = "#356EBF"
VIOLIN = "#272628"
AXIS_WIDTH, BOX_WIDTH, THIN = 0.5, 0.75, 0.25
MARKER_AREA = 2.4 ** 2                                 # marker diameter 2.4 pt
SEED = 6                                               # horizontal offsets of the markers

plt.rcParams.update({"font.family": "Arial", "font.size": 10, "pdf.fonttype": 42})


def load_rmse(path):
    table = sio.loadmat(path, squeeze_me=True, struct_as_record=False)["rmse"]
    return {"config": np.array([str(v).strip() for v in table.config]),
            "task": np.array([str(v).strip() for v in table.task]),
            "subject_id": np.asarray(table.subject_id, dtype=int),
            "rmse": np.asarray(table.rmse, dtype=float)}


def quantile(x, p):
    """Quantiles as defined by MATLAB: linear interpolation between the (i - 0.5) / n points."""
    x = np.sort(x)
    position = np.clip(x.size * np.asarray(p) + 0.5, 1, x.size)
    low = np.floor(position).astype(int)
    high = np.minimum(low + 1, x.size)
    return x[low - 1] + (position - low) * (x[high - 1] - x[low - 1])


def bandwidth(x):
    sigma = np.median(np.abs(x - np.median(x))) / 0.6745
    return sigma * (4 / (3 * x.size)) ** 0.2


def density(x, at):
    h = bandwidth(x)
    z = (np.asarray(at)[:, None] - x[None, :]) / h
    return np.exp(-0.5 * z ** 2).sum(axis=1) / (x.size * h * np.sqrt(2 * np.pi))


def draw_panel(ax, rng, table, index):
    letter, config, subjects, top, step = PANELS[index]
    row, col = divmod(index, 3)
    axis_x, y_top = AXIS_X[col], AXIS_TOP[row]
    y_zero = y_top + AXIS_LENGTH
    scale = AXIS_LENGTH / top                           # points per unit of RMSE

    def ypos(value):
        return y_zero - np.asarray(value) * scale

    # panel letter and title
    ax.text(LETTER_X[col], TITLE_Y[row], letter, fontsize=12, fontweight="bold", color=INK, ha="left", va="baseline")
    ax.text(TITLE_X[letter], TITLE_Y[row], TITLES[config], color=INK, ha="left", va="baseline")

    # y axis: line from 0 to the top tick, inward ticks, labels
    ticks = np.arange(0, top + step / 2, step)
    ax.plot([axis_x, axis_x], [y_zero, y_top], color=INK, lw=AXIS_WIDTH, solid_capstyle="projecting")
    for value in ticks:
        ax.plot([axis_x, axis_x + TICK], [ypos(value)] * 2, color=INK, lw=AXIS_WIDTH, solid_capstyle="projecting")
        ax.text(axis_x - TICK_LABEL_DX[step], ypos(value) + TICK_LABEL_DY, f"{value:g}", color=INK, ha="center", va="baseline")
    if col == 0:
        ax.text(YLABEL_X, (y_top + y_zero) / 2, "RMSE, n.u.", color=INK, rotation=90, rotation_mode="anchor",
                ha="center", va="baseline")

    in_panel = (table["config"] == config) & np.isin(table["subject_id"], subjects)
    groups = [in_panel & (table["task"] == task) for task in TASKS]
    grids = [np.linspace(table["rmse"][g].min() - 3 * bandwidth(table["rmse"][g]),
                         table["rmse"][g].max() + 3 * bandwidth(table["rmse"][g]), 100) for g in groups]
    densities = [density(table["rmse"][g], grid) for g, grid in zip(groups, grids)]
    panel_peak = max(d.max() for d in densities)

    for i, (task, group, grid, dens) in enumerate(zip(TASKS, groups, grids, densities)):
        x0 = axis_x + TASK_X0 + i * TASK_STEP
        values = table["rmse"][group]
        ids = table["subject_id"][group]

        # category bracket and label
        yb = BRACKET_Y[row]
        ax.plot([x0 - BRACKET_HALF, x0 - BRACKET_HALF, x0 + BRACKET_HALF, x0 + BRACKET_HALF], [yb - TICK, yb, yb, yb - TICK],
                color=INK, lw=AXIS_WIDTH, solid_capstyle="projecting", solid_joinstyle="miter")
        ax.text(x0, XLABEL_Y[row], task, color=INK, ha="center", va="baseline")

        # violin
        half = 0.45 * TASK_STEP * dens / panel_peak
        outline = np.column_stack([np.concatenate([x0 - half, (x0 + half)[::-1]]), np.concatenate([ypos(grid), ypos(grid)[::-1]])])
        ax.add_patch(Polygon(outline, closed=True, facecolor=VIOLIN, alpha=0.05, edgecolor="none", zorder=1))
        ax.add_patch(Polygon(outline, closed=True, facecolor="none", edgecolor=VIOLIN, lw=THIN, joinstyle="round", zorder=2))

        # box plot
        q1, median, q3 = quantile(values, [0.25, 0.5, 0.75])
        low = values[values >= q1 - 1.5 * (q3 - q1)].min()
        high = values[values <= q3 + 1.5 * (q3 - q1)].max()
        style = dict(color=INK, lw=BOX_WIDTH, solid_capstyle="butt", zorder=3)
        ax.plot([x0, x0], ypos([q1, low]), **style)
        ax.plot([x0, x0], ypos([q3, high]), **style)
        for whisker in (low, high):
            ax.plot([x0 - TASK_STEP / 8, x0 + TASK_STEP / 8], [ypos(whisker)] * 2, **style)
        ax.plot([x0 - TASK_STEP / 4, x0 + TASK_STEP / 4], [ypos(median)] * 2, **style)
        ax.add_patch(Rectangle((x0 - TASK_STEP / 4, ypos(q3)), TASK_STEP / 2, ypos(q1) - ypos(q3), facecolor="none",
                               edgecolor=INK, lw=BOX_WIDTH, joinstyle="miter", zorder=3))

        # one marker per repetition
        spread = 0.45 * TASK_STEP * density(values, values) / dens.max()
        x = x0 + rng.uniform(-1, 1, values.size) * spread
        for subject in subjects:
            mine = ids == subject
            if subject == 2:
                ax.scatter(x[mine], ypos(values[mine]), s=MARKER_AREA, facecolor=BLUE, alpha=0.8, linewidths=0, zorder=4)
            elif subject == 3:
                ax.scatter(x[mine], ypos(values[mine]), s=MARKER_AREA, facecolor=INK, alpha=0.8, linewidths=0, zorder=4)
            elif subject == 5:
                ax.scatter(x[mine], ypos(values[mine]), s=MARKER_AREA, facecolor="none", edgecolor=BLUE, alpha=0.95,
                           linewidths=THIN, zorder=4)
            else:
                ax.scatter(x[mine], ypos(values[mine]), s=MARKER_AREA, facecolor="none", edgecolor="#100F0D", alpha=0.9,
                           linewidths=THIN, zorder=4)


def draw_header(ax, y, pieces):
    for x, text, color in pieces:
        ax.text(x, y, text, color=color, ha="left", va="baseline")


def draw_legend(ax):
    x, width, height = 76.476, 7.871, 5.026
    entries = [(45.435, 49.951, "subject 1", dict(facecolor=BLUE, alpha=0.8, edgecolor="none")),
               (53.732, 58.247, "subject 2", dict(facecolor=INK, alpha=0.8, edgecolor="none")),
               (62.034, 66.543, "subject 3", dict(facecolor="none", edgecolor=BLUE, alpha=0.95, lw=AXIS_WIDTH)),
               (244.714, 249.231, "subject 4", dict(facecolor="none", edgecolor="#100F0D", alpha=0.9, lw=AXIS_WIDTH))]
    for y_box, y_text, label, style in entries:
        ax.add_patch(Rectangle((x, y_box), width, height, joinstyle="miter", **style))
        ax.text(86.26, y_text, label, fontsize=8, color=INK, ha="left", va="baseline")


def build(data=DATA, tif=TIF, pdf=PDF):
    table = load_rmse(data)
    rng = np.random.default_rng(SEED)
    fig = plt.figure(figsize=(WIDTH_PX / DPI, HEIGHT_PX / DPI), dpi=DPI, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])                     # one canvas in points, origin at the top-left corner
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    draw_header(ax, HEADER_Y[0], [(1.902, "decoding phase of", INK), (86.393, "unobserved", GREY),
                                  (142.523, "movement sequences in", INK), (253.693, "observed", GREY),
                                  (298.703, "subjects:", INK)])
    draw_header(ax, HEADER_Y[1], [(1.883, "decoding phase of", INK), (86.393, "unobserved", GREY),
                                  (142.523, "movement sequences in an", INK), (267.593, "unobserved", GREY),
                                  (323.723, "subject:", INK)])
    for index in range(len(PANELS)):
        draw_panel(ax, rng, table, index)
    draw_legend(ax)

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
