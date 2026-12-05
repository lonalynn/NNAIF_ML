"""Two-panel sweep figure: final log10 gap vs N for BROYDNBDLS and ARGTRIGLS.
Usage:
  python make_sweep_figure.py [BROY_sweep_table.csv] [ARG_sweep_table.csv] [outdir]
         [--broy-extra summary_very_high/final_table.csv]
With no arguments, reads sweep_summary_BROYDNBDLS/sweep_table.csv and
sweep_summary_ARGTRIGLS/sweep_table.csv and writes to the current folder.
--broy-extra adds the BROYDNBDLS (N=5000) rows from the very-high replication
(same sampling settings as the sweep, 25 runs) to the BROYDNBDLS panel."""
import argparse, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser(description="Two-panel dimension sweep figure.")
ap.add_argument("broy_csv", nargs="?", default="sweep_summary_BROYDNBDLS/sweep_table.csv")
ap.add_argument("arg_csv", nargs="?", default="sweep_summary_ARGTRIGLS/sweep_table.csv")
ap.add_argument("out", nargs="?", default=".")
ap.add_argument("--broy-extra", default=None,
                help="final_table.csv with BROYDNBDLS (N=5000) rows, e.g. summary_very_high/final_table.csv")
a = ap.parse_args()
broy_csv, arg_csv, out, extra = a.broy_csv, a.arg_csv, a.out, a.broy_extra
for p in (broy_csv, arg_csv) + ((extra,) if extra else ()):
    if not os.path.isfile(p):
        raise SystemExit(f"File not found: {p} (run from NNAIF_ML/, or pass the paths)")


def load_extra(path, label="BROYDNBDLS (N=5000)", n=5000):
    t = pd.read_csv(path)
    t = t[t["problem"] == label].copy()
    if t.empty:
        raise SystemExit(f"No rows for '{label}' in {path}")
    t["N"] = n
    return t[["N", "method", "runs", "final_mean_log10_gap", "final_std_log10_gap"]]

# One line per method family; for NNAIF and IF use the better variant at each N
# (the I and BFGS variants are near-identical in both sweeps).
SERIES = [  # label, members, color (fixed categorical order), marker, linestyle
    ("NNAIF", ["NNAIF-I", "NNAIF-BFGS"], "#257de0", "o", "-"),
    ("IF",    ["IF-I", "IF-BFGS"],       "#f47230", "s", "--"),
    ("GD",    ["GD"],                    "#00b894", "D", "--"),
    ("BFGS",  ["BFGS"],                  "#f2a600", "^", "--"),
    ("CMA-ES",["CMA-ES"],                "#ee7fac", "v", "--"),
]
# Paper values run with the same (shared) settings: (N, best NNAIF, best baseline)
PAPER = {"BROYDNBDLS": (5000, -9.72, 5.05), "ARGTRIGLS": (200, 1.27, 0.351)}

TEXT, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans",
                     "axes.edgecolor": MUTED, "axes.labelcolor": TEXT,
                     "xtick.color": MUTED, "ytick.color": MUTED})

def best_variant(df, members):
    d = df[df["method"].isin(members)]
    return d.loc[d.groupby("N")["final_mean_log10_gap"].idxmin()].sort_values("N")

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))
for ax, (name, path) in zip(axes, [("BROYDNBDLS", broy_csv), ("ARGTRIGLS", arg_csv)]):
    df = pd.read_csv(path)
    if name == "BROYDNBDLS" and extra:
        df = pd.concat([df, load_extra(extra)], ignore_index=True)
    for label, members, color, marker, ls in SERIES:
        d = best_variant(df, members)
        ax.errorbar(d["N"], d["final_mean_log10_gap"], yerr=d["final_std_log10_gap"],
                    color=color, marker=marker, ls=ls, lw=1.6 if label == "NNAIF" else 1.2,
                    ms=5, capsize=2, elinewidth=0.8, mec="white", mew=0.6,
                    label=label, zorder=3 if label == "NNAIF" else 2)
    n, p_nn, p_bl = PAPER[name]
    ax.plot([n], [p_nn], "o", mfc="none", mec=TEXT, ms=8, mew=1.1, zorder=4,
            label="Paper: NNAIF")
    ax.plot([n], [p_bl], "s", mfc="none", mec=TEXT, ms=8, mew=1.1, zorder=4,
            label="Paper: best baseline (GD)")
    ax.set_xscale("log")
    ticks = sorted(set(df["N"]) | {n})
    ax.set_xticks(ticks); ax.set_xticklabels([str(t) for t in ticks])
    ax.minorticks_off()
    ax.set_title(name, color=TEXT, fontsize=9)
    ax.set_xlabel("Dimension $N_x$")
    ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
axes[0].set_ylabel(r"Final $\log_{10}$ gap (mean $\pm$ 1 std)")
h, l = axes[0].get_legend_handles_labels()
order = [l.index(x) for x in [S[0] for S in SERIES] + ["Paper: NNAIF", "Paper: best baseline (GD)"]]
h, l = [h[i] for i in order], [l[i] for i in order]
fig.legend(h, l, loc="lower center", ncol=7, frameon=False, fontsize=7.5,
           handletextpad=0.4, columnspacing=1.2)
fig.tight_layout(rect=(0, 0.1, 1, 1))
os.makedirs(out, exist_ok=True)
fig.savefig(os.path.join(out, "sweep_figure.pdf"))
fig.savefig(os.path.join(out, "sweep_figure.png"), dpi=200)
print("wrote", os.path.join(out, "sweep_figure.pdf"))