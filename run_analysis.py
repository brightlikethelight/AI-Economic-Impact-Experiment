#!/usr/bin/env python
"""
Run the complete AI yields event study analysis.
This script replicates the notebook logic but runs as a standalone script.
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils import get_seed, assert_no_missing
from src.events import load_events
from src.study import (
    Config, prepare_yield_data, build_event_frames,
    compute_abnormal_and_cac, mean_cac_with_ci,
    generate_placebos, max_abs_cac_test
)
from src.confounders import macro_release_calendar, flag_macro_in_window
from src.plotting import plot_cac
from src.slides import build_interpretation_slide

def main():
    # Setup
    print("="*60)
    print("AI Yields Event Study")
    print("="*60)

    SEED = get_seed()
    print(f"\nSeed: {SEED}")

    cfg = Config(pre=5, post=5, allow_overlap=False, placebo_sets=1000, bootstrap_B=10000)
    print(f"Config: ±{cfg.pre} days, {cfg.placebo_sets} placebos, {cfg.bootstrap_B} bootstrap samples")

    ROOT = Path(".")
    DATA_RAW = ROOT / "data" / "raw"
    DATA_PRO = ROOT / "data" / "processed"
    FIGS = ROOT / "figs"
    RES = ROOT / "results"
    SLIDES = ROOT / "slides"

    # Create directories
    DATA_PRO.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    SLIDES.mkdir(parents=True, exist_ok=True)

    # 1) Load and align events
    print("\n" + "="*60)
    print("Step 1: Loading and aligning events...")
    print("="*60)
    events_all, events_primary = load_events(
        str(DATA_RAW/'events.csv'),
        allow_overlap=cfg.allow_overlap,
        cluster_k=2
    )
    events_all.to_csv(DATA_PRO/'events_aligned.csv', index=False)
    print(f"\nPrimary events: {len(events_primary)} / All: {len(events_all)}")
    print("\nEvents:")
    print(events_primary[['date','title','event_trading_day','keep_primary']].to_string())

    # 2) Pull yields and align to trading days
    print("\n" + "="*60)
    print("Step 2: Pulling FRED yields and aligning to trading days...")
    print("="*60)
    deltas = prepare_yield_data(events_primary, cfg)
    deltas.to_csv(DATA_PRO/'yields_aligned.csv', index_label='date')
    print(f"\nYields data shape: {deltas.shape}")
    print(f"Date range: {deltas.index.min()} to {deltas.index.max()}")

    # 3) Build event windows
    print("\n" + "="*60)
    print("Step 3: Building event windows and estimation windows...")
    print("="*60)
    df_w, id2idx = build_event_frames(deltas, events_primary, cfg)
    years = list(range(int(deltas.index.min().year), int(deltas.index.max().year)+1))
    macro_df = macro_release_calendar(years)
    df_w = flag_macro_in_window(df_w, macro_df)
    df_w.to_csv(DATA_PRO/'event_windows_with_macro.csv', index=False)
    print(f"\nEvent window data shape: {df_w.shape}")

    # 4) Compute abnormal changes and CAC - Constant model
    print("\n" + "="*60)
    print("Step 4a: Computing abnormal changes (Constant-mean model)...")
    print("="*60)
    df_evt_const = compute_abnormal_and_cac(deltas, df_w, id2idx, cfg, model="constant")
    df_evt_const.to_csv(RES/'cac_by_event_constant.csv', index=False)
    mean_const = mean_cac_with_ci(df_evt_const, cfg)
    mean_const.to_csv(RES/'mean_cac_constant.csv', index=False)
    print("\nConstant model - Mean CAC (last 3 days):")
    print(mean_const[mean_const['k'] >= 3].to_string())

    # 4b) Compute abnormal changes and CAC - Market model
    print("\n" + "="*60)
    print("Step 4b: Computing abnormal changes (Market/PCA model)...")
    print("="*60)
    df_evt_mkt = compute_abnormal_and_cac(deltas, df_w, id2idx, cfg, model="market")
    df_evt_mkt.to_csv(RES/'cac_by_event_market.csv', index=False)
    mean_mkt = mean_cac_with_ci(df_evt_mkt, cfg)
    mean_mkt.to_csv(RES/'mean_cac_market.csv', index=False)
    print("\nMarket model - Mean CAC (last 3 days):")
    print(mean_mkt[mean_mkt['k'] >= 3].to_string())

    # 5) Generate placebos and statistical tests
    print("\n" + "="*60)
    print("Step 5: Generating placebos and running statistical tests...")
    print("="*60)
    print("(This may take several minutes...)")

    placebo_const = generate_placebos(deltas, events_primary, cfg, model="constant")
    placebo_const.to_csv(RES/'placebo_mean_cac_constant.csv', index=False)

    placebo_mkt = generate_placebos(deltas, events_primary, cfg, model="market")
    placebo_mkt.to_csv(RES/'placebo_mean_cac_market.csv', index=False)

    max_test_const = max_abs_cac_test(mean_const, placebo_const)
    max_test_mkt = max_abs_cac_test(mean_mkt, placebo_mkt)
    max_test_const.to_csv(RES/'maxabs_test_constant.csv', index=False)
    max_test_mkt.to_csv(RES/'maxabs_test_market.csv', index=False)

    print("\nMax-|CAC| test results (Constant model):")
    print(max_test_const.to_string())
    print("\nMax-|CAC| test results (Market model):")
    print(max_test_mkt.to_string())

    # 6) Plot main figures
    print("\n" + "="*60)
    print("Step 6: Creating main CAC figures...")
    print("="*60)

    fig_const_png = str(FIGS/'ai_event_cac_constant.png')
    fig_const_pdf = str(FIGS/'ai_event_cac_constant.pdf')
    plot_cac(df_evt_const, mean_const, fig_const_png, fig_const_pdf)
    print(f"✓ Created: {fig_const_png}")
    print(f"✓ Created: {fig_const_pdf}")

    fig_mkt_png = str(FIGS/'ai_event_cac_market.png')
    fig_mkt_pdf = str(FIGS/'ai_event_cac_market.pdf')
    plot_cac(df_evt_mkt, mean_mkt, fig_mkt_png, fig_mkt_pdf)
    print(f"✓ Created: {fig_mkt_png}")
    print(f"✓ Created: {fig_mkt_pdf}")

    # 7) Build interpretation slide
    print("\n" + "="*60)
    print("Step 7: Building interpretation slide...")
    print("="*60)

    use_mean = mean_mkt if len(mean_mkt) > 0 else mean_const
    out_pptx = str(SLIDES/'interpretation.pptx')
    build_interpretation_slide(
        use_mean,
        fig_mkt_png if len(mean_mkt) > 0 else fig_const_png,
        out_pptx
    )
    print(f"✓ Created: {out_pptx}")

    print("\n" + "="*60)
    print("Analysis complete!")
    print("="*60)
    print(f"\nOutputs saved to:")
    print(f"  - Processed data: {DATA_PRO}/")
    print(f"  - Results: {RES}/")
    print(f"  - Figures: {FIGS}/")
    print(f"  - Slides: {SLIDES}/")

if __name__ == "__main__":
    main()
