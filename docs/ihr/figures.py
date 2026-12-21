"""Figures for the International Hydrographic Review article on counting the measured seafloor.

IHR asks for each illustration as a separate file of at least 300 dpi at reproduction size (TIFF, GIF, JPEG or EPS).
This script writes every figure as TIFF (LZW, 300 dpi) plus PNG for review and PDF for the record.

Usage (from the repository root):
    .venv/bin/python docs/ihr/figures.py [out_dir] [fig1 fig4 ...]

Figure numbers follow the article:
    Fig. 1  share per release, ever measured, official      (= docs/essd/figures.py fig2)
    Fig. 2  first measured release, map                     (= docs/essd/figures.py fig1; needs the netCDF record)
    Fig. 3  area re-coded away by destination code          (= docs/essd/figures.py fig3)
    Fig. 4  retention of a single-release mask              (new; data/derived/mask_retention.json)
    Fig. 5  cell-size sensitivity                            (= docs/essd/figures.py fig4)
    Fig. 6  Seabed 2030 target-cell bracket                  (new styling; data/derived/official_bracket.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs" / "essd"))
import figures as essd  # noqa: E402

plt = essd.plt
OI = essd.OI
DERIVED = ROOT / "data" / "derived"
OUT = HERE / "fig"
YEARS = essd.YEARS


def _data(name: str) -> str:
    """A fresh run in data/derived (git-ignored) if there is one, else the copy archived next to this script."""
    p = DERIVED / name
    return (p if p.exists() else HERE / name).read_text()


def _save(fig, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("tif", "png", "pdf"):
        kw = {"pil_kwargs": {"compression": "tiff_lzw"}} if ext == "tif" else {}
        fig.savefig(OUT / f"{stem}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.03, **kw)
    plt.close(fig)


def _reuse(essd_fn, stem: str):
    """Run an ESSD figure function but save under the IHR name and formats."""
    def run() -> None:
        orig = essd.save
        essd.save = lambda fig, _stem, formats=None: _save(fig, stem)
        try:
            essd_fn()
        finally:
            essd.save = orig
    return run


def fig4() -> None:
    d = json.loads(_data("mask_retention.json"))
    regions = [("world_ocean", "World ocean"), ("north_of_65N", "North of 65° N"), ("south_of_60S", "South of 60° S")]
    cmap = plt.get_cmap("viridis")
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.6), sharey=True)
    for ax, (key, title), letter in zip(axes, regions, "abc"):
        ret = np.array(d[key]["retained_fraction"]) * 100
        for a, ya in enumerate(YEARS[:-1]):
            ax.plot(YEARS[a:], ret[a, a:], color=cmap(a / (len(YEARS) - 1)), lw=1.3, marker="o", ms=2.8,
                    label=f"GEBCO_{ya} mask")
        ax.set_title(title, fontsize=8)
        ax.set_xticks(YEARS[::2], [str(y) for y in YEARS[::2]])
        ax.set_xlabel("Later release")
        ax.grid(axis="y", color="0.9", lw=0.5)
        essd.panel(ax, letter, x=-0.08 if letter != "a" else -0.25)
    axes[0].set_ylabel("Still coded as measured (%)")
    lo = 100 * min(d[k]["retained_fraction"][a][b] for k, _ in regions
                   for a in range(len(YEARS)) for b in range(a, len(YEARS)))
    axes[0].set_ylim(np.floor(lo / 5) * 5 - 5, 101)
    axes[-1].legend(frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=6.8)
    _save(fig, "fig4_mask_retention")


def fig6() -> None:
    res = json.loads(_data("official_bracket.json"))
    ys = [int(y) for y in res["years"]]
    g = lambda k: np.array([100 * res["years"][str(y)][k] for y in ys])  # noqa: E731
    off = [res["years"][str(y)]["official_percent"] for y in ys]
    fig, ax = plt.subplots(figsize=(4.7, 3.0))
    ax.fill_between(ys, g("lower"), g("upper"), color=OI["blue"], alpha=0.15, lw=0,
                    label="Range allowed by the TID grid")
    ax.plot(ys, g("upper"), color=OI["blue"], lw=1.4, marker="^", ms=3.5, label="Upper: measured cells in full")
    ax.plot(ys, g("mixed"), color=OI["blue"], lw=1.1, ls="--", marker="s", ms=3,
            label="Mixed: codes 11 and 17 in full")
    ax.plot(ys, g("lower"), color=OI["blue"], lw=1.1, ls=":", marker="v", ms=3.5,
            label="Lower: one target cell per measured cell")
    ax.plot(ys, off, color=OI["orange"], lw=1.6, marker="s", ms=4, label="Seabed 2030 announced figure")
    ax.set_xticks(ys, [str(y) for y in ys])
    ax.set_xlabel("GEBCO grid release")
    ax.set_ylabel("Share of the ocean area (%)")
    ax.set_ylim(0, 36)
    ax.grid(axis="y", color="0.9", lw=0.5)
    ax.legend(frameon=False, loc="lower right", fontsize=6.8)
    _save(fig, "fig6_seabed2030_bracket")


FIGS = {
    "fig1": _reuse(essd.fig2, "fig1_share_by_release"),
    "fig2": _reuse(essd.fig1, "fig2_first_measured_map"),
    "fig3": _reuse(essd.fig3, "fig3_recoded_by_destination"),
    "fig4": fig4,
    "fig5": _reuse(essd.fig4, "fig5_cellsize"),
    "fig6": fig6,
}

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and not args[0].startswith("fig"):
        OUT = Path(args.pop(0))
    for name in (args or list(FIGS)):
        FIGS[name]()
        print("done", name, flush=True)
