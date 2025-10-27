
from __future__ import annotations
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path

def plot_cac(df_by_event: pd.DataFrame, mean_df: pd.DataFrame, out_png: str, out_pdf: str):
    mats = list(mean_df["maturity"].unique())
    mats = [m for m in ["DGS10","DGS30"] if m in mats] + [m for m in mats if m not in {"DGS10","DGS30"}]

    fig, axes = plt.subplots(1, len(mats), figsize=(6*len(mats), 4), sharey=False)
    if len(mats)==1: axes = [axes]

    for ax, mat in zip(axes, mats):
        sub = df_by_event[(df_by_event["maturity"]==mat)]
        for eid, g in sub.groupby("event_id"):
            ax.plot(g["k"], g["cac"], alpha=0.3, linewidth=1)
        m = mean_df[(mean_df["maturity"]==mat)]
        ax.plot(m["k"], m["mean_cac"], linewidth=2.5, label="Mean CAC")
        ax.fill_between(m["k"], m["ci_lo"], m["ci_hi"], alpha=0.2, label="95% CI")
        ax.axhline(0, linewidth=1, linestyle="--")
        ax.set_xlabel("Trading days (k)")
        ax.set_title(f"{mat} CAC (bp)")
        ax.grid(True, linewidth=0.5, alpha=0.3)
    axes[0].set_ylabel("Cumulative abnormal change (bp)")
    handles, labels = axes[-1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0,0,1,0.92))
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=200, bbox_inches="tight")
    fig.savefig(out_pdf, bbox_inches="tight")
    plt.close(fig)
