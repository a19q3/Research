#!/usr/bin/env python3
"""Render the paper's vector figures from the archived cases and exact counts."""

from pathlib import Path

import matplotlib as mpl
mpl.use("pdf")
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import NullLocator

from paired import accepted_pairs, paired_deltas, threshold
from versions import block_pins, min_pins, partition_sizes, spurious_total

OUT = Path(__file__).resolve().parents[1] / "figures"
OUT.mkdir(exist_ok=True)
INK, MUTED, GRID = "#172932", "#425765", "#CBD4D9"
BLUE, ORANGE, TEAL = "#22599A", "#AC440B", "#006958"
mpl.rcParams.update({
    "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
    "font.size": 8.7, "pdf.fonttype": 42, "pdf.compression": 9,
    "text.color": INK, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "axes.labelsize": 9, "axes.linewidth": 0.65, "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 9.4,
    "axes.titleweight": "bold", "axes.titlepad": 10, "xtick.color": MUTED,
    "ytick.color": MUTED, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "xtick.major.size": 2.8, "ytick.major.size": 0, "axes.axisbelow": True,
    "grid.color": GRID, "grid.linewidth": .55, "legend.frameon": False,
    "lines.linewidth": 1.5, "lines.markersize": 4.4,
})


def save(fig, name):
    fig.savefig(OUT / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None,
                                                "Creator": "evidence/figures.py"})
    plt.close(fig)


def schematic():
    fig = plt.figure(figsize=(6.27, 2.17))
    ax = fig.add_axes((0, 0, 1, 1), xlim=(-.1, 18.7), ylim=(-.7, 6.4))
    ax.axis("off")
    def label(x, y, s, **kwargs):
        ax.text(x, y, s, ha="center", va="center", **kwargs)

    # Orange marks the version written by an installation at A. Incidence is
    # fixed before the edit. Each pin is shown, including the universal one.
    layouts = [
        (2.96, "One shared version", ["G"], [(0,)] * 4),
        (8.60, "Two groups", ["AB", "CD"], [(0,), (0,), (1,), (1,)]),
        (15.03, "Private and shared", ["A", "B", "C", "D", "G"],
         [(i, 4) for i in range(4)]),
    ]
    for x, title, heads, rows in layouts:
        label(x, 5.99, title, fontsize=9.1, weight="bold")
        dx = 1.21 if len(heads) <= 2 else .79
        cols = [x - .72 + dx * (j - (len(heads) - 1) / 2) for j in range(len(heads))]
        ax.add_patch(Rectangle((cols[0] - dx * .45, .95), dx * .9, 4.45, fc="#FCEDDF", ec="none"))
        for j, col in enumerate(cols):
            label(col, 5.00, heads[j], color=ORANGE if j == 0 else MUTED, weight="bold", fontsize=8.0)
        for i, row in enumerate(rows):
            y = 4.13 - .91 * i
            label(cols[0] - .84, y, "ABCD"[i], fontsize=8.4)
            for j, col in enumerate(cols):
                if j in row:
                    ax.plot(col, y, "o", color=ORANGE if j == 0 else BLUE, ms=5.1)
            stale = 0 in row
            ax.text(cols[-1] + .58, y, "stale" if stale else "valid", va="center",
                    color=ORANGE if stale else TEAL, fontsize=8.4)
        other = sum(0 in r for r in rows[1:])
        label(x, .40, f"{other} false invalidation" + ("" if other == 1 else "s"),
              fontsize=8.5, weight="bold")
        label(x, -.29, f"{len(rows[0])} check" + ("" if len(rows[0]) == 1 else "s") +
              " per proposal", fontsize=8.2, color=MUTED)
    for x in (5.78, 11.47):
        ax.plot([x, x], [.00, 6.25], color=GRID, lw=.8)
    save(fig, "scope")


def panels(height=2.91, bottom=.17):
    fig, axes = plt.subplots(1, 2, figsize=(6.27, height))
    fig.subplots_adjust(left=.079, right=.975, bottom=bottom, top=.848, wspace=.34)
    for ax in axes:
        ax.grid(axis="y")
    return fig, axes


def versions():
    fig, (a, b) = panels(2.96, .19)
    n = 64
    gs = list(range(1, n + 1))
    balanced = [spurious_total(partition_sizes(n, g)) / n for g in gs]
    skew = [spurious_total((n - g + 1,) + (1,) * (g - 1)) / n for g in gs]
    a.set_title("a   False invalidations per edit")
    a.fill_between(gs, balanced, skew, color="#EDF1F4")
    a.plot(gs, skew, color=ORANGE, ls="--")
    a.plot(gs, balanced, color=BLUE)
    a.set(xlim=(0, 65), ylim=(-1, 66), yticks=[0, 16, 32, 48, 64],
          xticks=[1, 8, 16, 32, 48, 64], xlabel="Versions changed by a common edit")
    for value, label, color, marker, dy in [
            (balanced[7], "7", BLUE, "o", 7), (skew[7], "49.875", ORANGE, "s", 6)]:
        a.plot(8, value, marker=marker, color=color)
        a.annotate(label, (8, value), xytext=(3, dy), textcoords="offset points",
                   color=color, fontsize=8.3, weight="bold")
    a.text(30, 37, "Most uneven", color=ORANGE, ha="center", fontsize=8.2)
    a.plot([39, 34], [35.5, skew[33] + .7], color=ORANGE, lw=.7)
    a.text(22, 10.1, "Balanced", color=BLUE, ha="center", fontsize=8.2)
    a.plot([23, 20], [8.7, balanced[19] + .3], color=BLUE, lw=.7)

    b.set_title("b   Checks per proposal")
    b.set_yscale("log", base=2)
    b.yaxis.set_minor_locator(NullLocator())
    writes = list(range(2, 17))
    data = [
        ([block_pins(n, u) for u in writes], BLUE, "o", "-", "Exact construction"),
        ([min_pins(n, u) for u in writes], TEAL, "s", "--", "Lower bound, exact"),
        ([min_pins(n, u, 4) for u in writes], ORANGE, "^", ":", r"Lower bound, $h=4$"),
    ]
    for ys, c, marker, ls, title in data:
        b.plot(writes, ys, color=c, marker=marker, ls=ls, mfc="white", ms=3.7, label=title)
    ticks = [0, 8, 16, 24, 32]
    b.set(xlim=(1.65, 16.3), ylim=(.60, 2**33), xticks=[2, 4, 6, 8, 10, 12, 14, 16],
          xlabel="Replacement budget per edit")
    b.set_yticks([2**k for k in ticks], ["1"] + [rf"$2^{{{k}}}$" for k in ticks[1:]])
    b.legend(loc="upper right", fontsize=7.65, borderaxespad=.42, handlelength=1.65,
             handletextpad=.42, labelspacing=.55, frameon=True, framealpha=1, edgecolor="none")
    save(fig, "versions")


def cycles():
    fig, (a, b) = panels(2.87, .19)
    pairs, diffs = accepted_pairs(), paired_deltas()
    a.set_title("a   Change in Type cycles (%)")
    b.set_title("b   Mean change (1,000 cycles)")
    for ax in (a, b):
        ax.axhline(0, lw=.95, color=INK)
    labels = [
        ("attach", "Attach", ORANGE, "o", "-"),
        ("keep-bound-cap", "Retain", TEAL, "^", ":"),
        ("split", "Split", BLUE, "s", "--"),
    ]
    for name, title, c, mark, ls in labels:
        widths = [g for g in (1, 2, 4, 8, 16) if (name, g) in pairs]
        pct = [100 * diffs[name, g] / pairs[name, g][0] for g in widths]
        xs = [g.bit_length() - 1 for g in widths]
        a.plot(xs, pct, color=c, marker=mark, ls=ls, mfc="white", lw=1.6)
        a.text(4.16, pct[-1], title, va="center", color=c, fontsize=8.3)
    a.set(xlim=(-.1, 5.38), ylim=(-6.2, 7), yticks=[-6, -3, 0, 3, 6],
          xlabel="Actual validation groups")
    a.set_xticks(range(5), ["1", "2", "4", "8", "16"])
    for w, c, mark, ls, offset in [(8, TEAL, "o", "--", (-7, 12)),
                                    (16, BLUE, "s", "-", (-4, -19))]:
        ys = [diffs[k, w] / 1000 for k in ("attach", "split")]
        crossing = float(threshold(diffs, w)) * 100
        b.plot([0, 100], ys, color=c, ls=ls, lw=1.6)
        b.plot(crossing, 0, color=c, marker=mark, ms=5.4)
        b.annotate(f"{crossing:.1f}%", (crossing, 0), textcoords="offset points",
                   xytext=offset, fontsize=8.2, color=c, ha="center", weight="bold")
    b.set(xlim=(0, 100), ylim=(-545, 289), yticks=[-500, -250, 0, 250],
          xticks=[0, 25, 50, 75, 100], xlabel="Share of split transactions (%)")
    b.text(91, -148, "8 groups", color=TEAL, ha="right", fontsize=8.4)
    b.text(41, -407, "16 groups", color=BLUE, ha="center", fontsize=8.4)
    b.plot([55, 70], [-370, -283], color=BLUE, lw=.75)
    save(fig, "cycles")


if __name__ == "__main__":
    schematic()
    versions()
    cycles()
