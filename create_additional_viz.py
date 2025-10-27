#!/usr/bin/env python
"""
Create additional visualizations for the event study.
- Event-by-event breakdown plots
- Heterogeneity analysis (OpenAI vs others, open vs closed, timing)
- Day-0 effect bar charts
"""

import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.visualizations import (
    create_event_by_event_plots,
    create_heterogeneity_analysis,
    create_day0_barplot
)

def main():
    print("="*60)
    print("Creating Additional Visualizations")
    print("="*60)

    # Load data
    print("\nLoading data...")
    events_df = pd.read_csv('data/processed/events_aligned.csv')
    df_evt_const = pd.read_csv('results/cac_by_event_constant.csv')
    df_evt_mkt = pd.read_csv('results/cac_by_event_market.csv')
    mean_const = pd.read_csv('results/mean_cac_constant.csv')
    mean_mkt = pd.read_csv('results/mean_cac_market.csv')

    # Combine mean CAC for comparison plots
    mean_all = pd.concat([mean_const, mean_mkt], ignore_index=True)

    # 1) Event-by-event breakdown (using constant model - more interpretable)
    print("\n" + "="*60)
    print("1. Creating event-by-event breakdown plots...")
    print("="*60)
    create_event_by_event_plots(
        df_evt_const,
        events_df,
        'figs/event_breakdown',
        model='constant'
    )

    # 2) Heterogeneity analysis
    print("\n" + "="*60)
    print("2. Creating heterogeneity analysis...")
    print("="*60)
    hetero_results = create_heterogeneity_analysis(
        df_evt_const,
        events_df,
        'figs/heterogeneity',
        model='constant'
    )

    print("\nHeterogeneity Summary (Terminal CAC at day +5):")
    print(hetero_results.to_string())

    # 3) Day-0 effects bar chart
    print("\n" + "="*60)
    print("3. Creating day-0 effect bar charts...")
    print("="*60)
    create_day0_barplot(mean_all, 'figs/day0_effects.png')

    print("\n" + "="*60)
    print("All additional visualizations created!")
    print("="*60)
    print("\nOutput locations:")
    print("  - Event breakdown: figs/event_breakdown/")
    print("  - Heterogeneity: figs/heterogeneity/")
    print("  - Day-0 effects: figs/day0_effects.png")

if __name__ == "__main__":
    main()
