#!/usr/bin/env python3
"""Fig 10. Task templates of the proximal muscles projected with PCA and UMAP.

Reads code/data/task_templates.mat
    TEMPLATE.template.TMP1000.<TASK>.<CHANNEL>   1000-sample template (n.u.)
    TASK = GRASP25, GRIP25, PRONATE25

The projections repeat code/fig10_pca_umap.py without change: the templates of the seven proximal
muscles, PCA (first two components) and UMAP (n_neighbors 15, min_dist 0.1, random_state 2, computed
in the pinned environment of code/requirements.txt). That script also prints the statistics quoted in
the text; this one only draws the figure at publication size. The drawing follows the same layout,
with the legend of panel a placed under the note so that it stays clear of the trajectories.

Writes figures/Fig10.tif (600 dpi, RGB, LZW) and figures/source/figure10_regenerated.pdf, both trimmed to the
artwork plus a margin of 17 pixels.
Run from any folder:  python figures/build/build_fig10.py
"""
import io
from pathlib import Path

import numpy as np
import scipy.io as sio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.transforms import Bbox
from PIL import Image, ImageChops
from sklearn.decomposition import PCA
import umap

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "code" / "data" / "task_templates.mat"
TIF = REPO / "figures" / "Fig10.tif"
PDF = REPO / "figures" / "source" / "figure10_regenerated.pdf"

DPI = 600
CANVAS = (7.0, 2.4)                                    # inches, before trimming
MARGIN_PX = 17                                         # white margin kept around the artwork

TASKS = [("grasp", "GRASP25", "#F0665A"), ("grip", "GRIP25", "#F2B35A"), ("pronate", "PRONATE25", "#555555")]
SIGNALS = ["DELT_A", "DELT_M", "DELT_P", "BIC_SH", "BIC_LO", "TRI_LAT", "TRI_LO"]
SEED = 2

plt.rcParams.update({"font.family": "Arial", "font.size": 8, "pdf.fonttype": 42})


def load_templates(path):
    """Samples by muscles, the three tasks stacked, and the number of samples of each task."""
    templates = sio.loadmat(path, squeeze_me=True, struct_as_record=False)["TEMPLATE"].template.TMP1000
    blocks = []
    for _, key, _ in TASKS:
        task = getattr(templates, key)
        blocks.append(np.hstack([np.asarray(getattr(task, s), dtype=float).ravel().reshape(-1, 1) for s in SIGNALS]))
    return np.vstack(blocks), [block.shape[0] for block in blocks]


def split(points, lengths):
    edges = np.concatenate([[0], np.cumsum(lengths)])
    return [points[a:b] for a, b in zip(edges[:-1], edges[1:])]


def end_on_ticks(ax, points, xstep, ystep):
    """Axes start and end on labelled ticks: the tightest multiples of the step that enclose the data."""
    for axis, step, column in (("x", xstep, 0), ("y", ystep, 1)):
        low = np.floor(points[:, column].min() / step) * step
        high = np.ceil(points[:, column].max() / step) * step
        ticks = np.arange(low, high + step / 2, step)
        if axis == "x":
            ax.set_xlim(low, high)
            ax.set_xticks(ticks)
        else:
            ax.set_ylim(low, high)
            ax.set_yticks(ticks)


def build(data=DATA, tif=TIF, pdf=PDF):
    samples, lengths = load_templates(data)
    pca_points = PCA(n_components=3).fit_transform(samples)[:, :2]
    umap_points = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, random_state=SEED).fit_transform(samples)

    fig, axes = plt.subplots(1, 2, figsize=CANVAS, dpi=DPI, facecolor="white")
    panels = [(axes[0], pca_points, "PC1, a.u.", "PC2, a.u.", "a.", "substantial overlap", (0.3, 0.2)),
              (axes[1], umap_points, "UMAP1, a.u.", "UMAP2, a.u.", "b.", "minimal or no overlap", (5, 15))]
    for ax, points, xlabel, ylabel, letter, note, steps in panels:
        for (name, _, color), trajectory in zip(TASKS, split(points, lengths)):
            ax.plot(trajectory[:, 0], trajectory[:, 1], color=color, lw=1.3, alpha=0.9, label=name,
                    solid_capstyle="round")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        end_on_ticks(ax, points, *steps)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.tick_params(direction="out", length=3)
        ax.text(-0.22, 1.05, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")
        ax.text(0.03, 0.96, note, transform=ax.transAxes, ha="left", va="top", fontsize=8, color="#333333")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, 0.90), handlelength=1.2)
    fig.tight_layout(w_pad=2.5)

    # raster of the whole canvas, then the box that holds the artwork plus the margin
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=DPI)
    buffer.seek(0)
    image = Image.open(buffer).convert("RGB")
    left, top, right, bottom = ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()
    box = (max(left - MARGIN_PX, 0), max(top - MARGIN_PX, 0),
           min(right + MARGIN_PX, image.width), min(bottom + MARGIN_PX, image.height))
    image.crop(box).save(tif, compression="tiff_lzw", dpi=(DPI, DPI))

    pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(pdf, bbox_inches=Bbox.from_extents(box[0] / DPI, (image.height - box[3]) / DPI,
                                                   box[2] / DPI, (image.height - box[1]) / DPI))
    plt.close(fig)
    print(f"wrote {tif.relative_to(REPO)} and {pdf.relative_to(REPO)}")


if __name__ == "__main__":
    build()
