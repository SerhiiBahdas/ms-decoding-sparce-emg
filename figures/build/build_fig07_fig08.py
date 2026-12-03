"""Build Fig 7 and Fig 8: predicted versus measured muscle activity in the unobserved subject.

Fig 7  distal muscles predicted from the proximal EMG channels (measured black, predicted red)
Fig 8  proximal muscles predicted from the distal EMG channels (measured black, predicted green)

Input   code/data/fig07_predicted_distal.mat, code/data/fig08_predicted_proximal.mat
          measured.(task).(muscle), predicted.(task).(muscle): 100 samples x 25 repetitions (n.u.)
Output  figures/Fig7.tif, figures/Fig8.tif (600 dpi, RGB, LZW)
        figures/source/figure7_regenerated.pdf, figures/source/figure8_regenerated.pdf

Each panel shows the mean (line) and standard deviation (band) across repetitions. The
correlation coefficient r and the RMSE are computed between the mean measured and the mean
predicted trace, as in code/fig07_fig08_predicted_activity.m.

The layout reproduces the published figures. All positions are given in pixels at 600 dpi,
measured from the top left corner of the page.

Run from any folder:  python figures/build/build_fig07_fig08.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from PIL import Image
from scipy.io import loadmat

REPO = Path(__file__).resolve().parents[2]
DATA_DIR = REPO / "code" / "data"
TIF_DIR = REPO / "figures"
PDF_DIR = REPO / "figures" / "source"

DPI = 600
PT = DPI / 72  # pixels per point

TASKS = ("grasp", "grip", "pronate")
LABELS = {"ADP": "APB", "DELT_A": "DeltA", "DELT_M": "DeltM", "DELT_P": "DeltP",
          "BIC_SH": "BicSh", "BIC_LO": "BicLo", "TRI_LAT": "TriLat"}

AXIS_COLOUR = "#262626"
FONT_LARGE = 10  # tick labels, titles, axis labels (pt)
FONT_SMALL = 8   # r, RMSE and legend (pt)

plt.rcParams.update({
    "font.family": "Arial",
    "pdf.fonttype": 42,          # embed TrueType so the text stays editable
    "axes.linewidth": 0.5,
    "lines.linewidth": 1.5,
    "lines.solid_capstyle": "butt",
    "lines.solid_joinstyle": "round",
})

# Annotation layouts: (layout, start of "r = ...", start of "RMSE = ...") with the starts given
# as fractions of the panel width. "row" writes both on one line at the top of the panel, as in
# most panels of the published figures; "stack" writes them on two lines. Panels listed under
# "annotation" depart from the default so that the text does not cover a trace.
ROW = ("row", 0.10, 0.44)

FIGURES = {
    "Fig7": dict(
        data="fig07_predicted_distal.mat",
        pdf="figure7_regenerated.pdf",
        size=(2950, 4147),
        colour=(1.0, 0.0, 0.0),
        band_alpha=0.2,
        col_left=(246, 1158, 2060),
        panel_width=867,
        row_top=(155, 709, 1263, 1818, 2372, 2926, 3480),
        row_bottom=(568, 1122, 1676, 2230, 2784, 3343, 3897),
        xtick_length=12, ytick_length=11,
        title_baseline=77,
        unit_label=(268, 126),
        muscle_label_baseline=79,
        ytick_label_centre=182,
        xtick_label_baseline=4014,
        xlabel_baseline=4117,
        text_drop=58, text_line=66,
        legend=dict(line=(1621, 1650), y=(196, 262), text_left=1657),
        annotation={
            ("BRR", "grasp"): ("stack", 0.45, 0.45),
            ("BRR", "grip"): ("stack", 0.025, 0.025),
            ("BRR", "pronate"): ("stack", 0.47, 0.47),
            ("FDS", "grasp"): ("stack", 0.47, 0.47),
            ("FDS", "grip"): ("stack", 0.45, 0.45),
            ("FDS", "pronate"): ("stack", 0.50, 0.50),
            ("FCU", "pronate"): ("stack", 0.10, 0.10),
            ("ECR", "grasp"): ("stack", 0.47, 0.47),
            ("ECR", "grip"): ("row", 0.06, 0.44),
            ("ECR", "pronate"): ("stack", 0.47, 0.47),
            ("EDC", "grasp"): ("row", 0.02, 0.44),
            ("ECU", "grip"): ("row", 0.06, 0.44),
            ("ADP", "grasp"): ("stack", 0.40, 0.40),
        },
    ),
    "Fig8": dict(
        data="fig08_predicted_proximal.mat",
        pdf="figure8_regenerated.pdf",
        size=(2979, 4429),
        colour=(0.4, 0.8, 0.6),
        band_alpha=0.4,
        col_left=(255, 1170, 2099),
        panel_width=856,
        row_top=(146, 841, 1537, 2233, 2929, 3621),
        row_bottom=(704, 1396, 2092, 2787, 3483, 4179),
        xtick_length=14, ytick_length=11,
        title_baseline=77,
        unit_label=(268, 116),
        muscle_label_baseline=81,
        ytick_label_centre=189,
        xtick_label_baseline=4296,
        xlabel_baseline=4399,
        text_drop=70, text_line=74,
        legend=dict(line=(1627, 1656), y=(199, 273), text_left=1663),
        annotation={
            ("DELT_A", "grip"): ("stack", 0.025, 0.025),
            ("DELT_M", "grip"): ("row", 0.03, 0.40),
            ("DELT_M", "pronate"): ("row", 0.03, 0.40),
            ("BIC_SH", "grip"): ("stack", 0.06, 0.06),
            ("BIC_SH", "pronate"): ("stack", 0.46, 0.46),
            ("BIC_LO", "grasp"): ("row", 0.02, 0.44),
            ("BIC_LO", "grip"): ("stack", 0.03, 0.03),
        },
    ),
}


def load(name):
    """Return muscle names and the measured and predicted arrays of one data file."""
    mat = loadmat(DATA_DIR / name, squeeze_me=True, struct_as_record=False)
    muscles = [str(m) for m in mat["muscles"]]
    measured = {t: {m: np.asarray(getattr(getattr(mat["measured"], t), m), float) for m in muscles} for t in TASKS}
    predicted = {t: {m: np.asarray(getattr(getattr(mat["predicted"], t), m), float) for m in muscles} for t in TASKS}
    return muscles, measured, predicted


def mean_sd(samples_by_repetition):
    """Mean and standard deviation across repetitions (columns), as MATLAB mean(M, 2) and std(M, 0, 2)."""
    return samples_by_repetition.mean(axis=1), samples_by_repetition.std(axis=1, ddof=1)


def number(value):
    """Two decimals with a typographic minus sign."""
    return f"{value:.2f}".replace("-", "−")


def build(name, spec):
    muscles, measured, predicted = load(spec["data"])
    width, height = spec["size"]
    fig = plt.figure(figsize=(width / DPI, height / DPI), dpi=DPI)

    def fx(x):  # pixel column -> figure fraction
        return x / width

    def fy(y):  # pixel row (from the top) -> figure fraction
        return 1 - y / height

    time = np.linspace(0, 1, 100)
    stats = {}
    for i, muscle in enumerate(muscles):
        top, bottom = spec["row_top"][i], spec["row_bottom"][i]
        for j, task in enumerate(TASKS):
            left = spec["col_left"][j]
            ax = fig.add_axes([fx(left), fy(bottom), spec["panel_width"] / width, (bottom - top) / height])

            m_mean, m_sd = mean_sd(measured[task][muscle])
            p_mean, p_sd = mean_sd(predicted[task][muscle])
            r = np.corrcoef(m_mean, p_mean)[0, 1]
            rmse = np.sqrt(np.mean((m_mean - p_mean) ** 2))
            stats[(muscle, task)] = (r, rmse)

            # Drawing order of the published figure: measured line and band, then predicted line and band.
            ax.plot(time, m_mean, color="k", clip_on=False)
            ax.fill_between(time, m_mean - m_sd, m_mean + m_sd, color="k", alpha=0.2, linewidth=0)
            ax.plot(time, p_mean, color=spec["colour"], clip_on=False)
            ax.fill_between(time, p_mean - p_sd, p_mean + p_sd, color=spec["colour"], alpha=spec["band_alpha"], linewidth=0)

            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_xticks([0, 0.5, 1])
            ax.set_yticks([0, 0.5, 1])
            ax.tick_params(axis="x", direction="in", length=spec["xtick_length"] / PT, width=0.5,
                           color=AXIS_COLOUR, labelbottom=False)
            ax.tick_params(axis="y", direction="in", length=spec["ytick_length"] / PT, width=0.5,
                           color=AXIS_COLOUR, labelleft=False)
            ax.spines[["top", "right"]].set_visible(False)
            ax.spines[["left", "bottom"]].set_color(AXIS_COLOUR)
            ax.patch.set_visible(False)

            # r and RMSE
            layout, start_r, start_rmse = spec["annotation"].get((muscle, task), ROW)
            base = top + spec["text_drop"]
            drop = spec["text_line"] if layout == "stack" else 0
            fig.text(fx(left + start_r * spec["panel_width"]), fy(base), f"r = {number(r)}",
                     fontsize=FONT_SMALL, va="baseline")
            fig.text(fx(left + start_rmse * spec["panel_width"]), fy(base + drop), f"RMSE = {number(rmse)}",
                     fontsize=FONT_SMALL, va="baseline")

            if i == 0:
                fig.text(fx(left + spec["panel_width"] / 2), fy(spec["title_baseline"]), task,
                         fontsize=FONT_LARGE, ha="center", va="baseline")
            if j == 0:
                fig.text(fx(spec["muscle_label_baseline"]), fy((top + bottom) / 2), LABELS.get(muscle, muscle),
                         fontsize=FONT_LARGE, rotation=90, rotation_mode="anchor", ha="center", va="baseline")
                for value, label in ((0, "0"), (0.5, "0.5"), (1, "1")):
                    fig.text(fx(spec["ytick_label_centre"]), fy(bottom - value * (bottom - top)), label,
                             fontsize=FONT_LARGE, ha="center", va="center")
            if i == len(muscles) - 1:
                # The labels of the neighbouring columns meet at 1 and 0, so 1 is set to the left of its tick.
                for value, label, align in ((0, "0", "center"), (0.5, "0.5", "center"), (1, "1", "right")):
                    fig.text(fx(left + value * spec["panel_width"]), fy(spec["xtick_label_baseline"]), label,
                             fontsize=FONT_LARGE, ha=align, va="baseline")

    # Unit of the vertical axes, axis label and legend
    fig.text(fx(spec["unit_label"][0]), fy(spec["unit_label"][1]), "n.u.", fontsize=FONT_LARGE,
             color=AXIS_COLOUR, va="baseline")
    grid_centre = (spec["col_left"][0] + spec["col_left"][-1] + spec["panel_width"]) / 2
    fig.text(fx(grid_centre), fy(spec["xlabel_baseline"]), "time, n.u.", fontsize=FONT_LARGE,
             ha="center", va="baseline")
    legend = spec["legend"]
    for y, colour, label in zip(legend["y"], ("k", spec["colour"]), ("experimental", "predicted")):
        fig.add_artist(Line2D([fx(legend["line"][0]), fx(legend["line"][1])], [fy(y), fy(y)], color=colour))
        fig.text(fx(legend["text_left"]), fy(y + 17), label, fontsize=FONT_SMALL, va="baseline")

    return fig, muscles, stats


def save(fig, name, spec):
    """Write the vector PDF and the 600 dpi RGB TIFF."""
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PDF_DIR / spec["pdf"], metadata={"Title": name, "CreationDate": None})
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    assert rgba.shape[1::-1] == spec["size"], f"rendered {rgba.shape[1::-1]}, expected {spec['size']}"
    Image.fromarray(rgba[..., :3].copy()).save(TIF_DIR / f"{name}.tif", compression="tiff_lzw", dpi=(DPI, DPI))


def main():
    for name, spec in FIGURES.items():
        fig, muscles, stats = build(name, spec)
        save(fig, name, spec)
        plt.close(fig)
        print(f"\n{name}   r (grasp, grip, pronate)   RMSE (grasp, grip, pronate)")
        for muscle in muscles:
            r = "  ".join(f"{stats[(muscle, t)][0]:5.2f}" for t in TASKS)
            e = "  ".join(f"{stats[(muscle, t)][1]:5.2f}" for t in TASKS)
            print(f"  {LABELS.get(muscle, muscle):7s} {r}     {e}")


if __name__ == "__main__":
    main()
