"""
Additional visualization functions for event study analysis.
"""

from __future__ import annotations
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple

def create_event_by_event_plots(df_by_event: pd.DataFrame, events_df: pd.DataFrame,
                                  output_dir: str, model: str = "constant"):
    """Create individual plots for each event showing CAC trajectories.

    Args:
        df_by_event: DataFrame with CAC by event
        events_df: DataFrame with event metadata
        output_dir: Directory to save plots
        model: Model name for labeling
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    event_ids = sorted(df_by_event['event_id'].unique())
    events_dict = events_df.set_index(events_df.index + 1).to_dict('index')

    for event_id in event_ids:
        event_data = df_by_event[df_by_event['event_id'] == event_id]
        if event_id not in events_dict:
            continue

        event_info = events_dict[event_id]
        title = event_info.get('title', f'Event {event_id}')
        date = event_info.get('event_trading_day', 'Unknown date')

        fig, axes = plt.subplots(1, 2, figsize=(12, 4))

        for ax, mat in zip(axes, ['DGS10', 'DGS30']):
            mat_data = event_data[event_data['maturity'] == mat]
            if len(mat_data) == 0:
                continue

            ax.plot(mat_data['k'], mat_data['cac'], linewidth=2.5, marker='o',
                   color='steelblue' if mat == 'DGS10' else 'darkred')
            ax.axhline(0, color='black', linestyle='--', linewidth=1, alpha=0.5)
            ax.axvline(0, color='gray', linestyle=':', linewidth=1, alpha=0.5)
            ax.grid(True, alpha=0.3)
            ax.set_xlabel('Trading days relative to event')
            ax.set_ylabel('Cumulative abnormal change (bp)')
            ax.set_title(f'{mat.replace("DGS", "")}y Treasury')

        fig.suptitle(f'{title}\\n{str(date)[:10]}', fontsize=12, fontweight='bold')
        fig.tight_layout()

        filename = f"event_{event_id}_{model}.png"
        fig.savefig(output_path / filename, dpi=150, bbox_inches='tight')
        plt.close(fig)

    print(f"✓ Created {len(event_ids)} event-by-event plots in {output_dir}/")


def create_heterogeneity_analysis(df_by_event: pd.DataFrame, events_df: pd.DataFrame,
                                    output_dir: str, model: str = "constant"):
    """Analyze heterogeneity across event types.

    Groups:
    - OpenAI vs Others
    - Closed (OpenAI/Anthropic) vs Open (Meta's Llama)
    - Early (2022-2023) vs Late (2024)
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Add event metadata to df
    events_dict = events_df.reset_index(drop=True)
    events_dict['event_id'] = events_dict.index + 1

    # Classify events
    events_dict['provider'] = events_dict['title'].apply(
        lambda x: 'OpenAI' if 'OpenAI' in x else 'Others'
    )
    events_dict['access'] = events_dict['title'].apply(
        lambda x: 'Open' if 'Llama' in x else 'Closed'
    )
    events_dict['period'] = events_dict['event_trading_day'].apply(
        lambda x: 'Early (2022-2023)' if pd.to_datetime(x).year < 2024 else 'Late (2024)'
    )

    # Merge with CAC data
    df_merged = df_by_event.merge(
        events_dict[['event_id', 'provider', 'access', 'period']],
        on='event_id'
    )

    # Compute group averages
    groups = [
        ('provider', ['OpenAI', 'Others']),
        ('access', ['Closed', 'Open']),
        ('period', ['Early (2022-2023)', 'Late (2024)'])
    ]

    results = []
    for group_var, group_vals in groups:
        for mat in ['DGS10', 'DGS30']:
            fig, ax = plt.subplots(1, 1, figsize=(8, 5))

            for group_val in group_vals:
                subset = df_merged[
                    (df_merged[group_var] == group_val) &
                    (df_merged['maturity'] == mat)
                ]

                if len(subset) == 0:
                    continue

                # Compute mean CAC by k
                mean_cac = subset.groupby('k')['cac'].agg(['mean', 'sem']).reset_index()

                ax.plot(mean_cac['k'], mean_cac['mean'], linewidth=2.5,
                       marker='o', label=f'{group_val} (n={subset["event_id"].nunique()})')
                ax.fill_between(mean_cac['k'],
                               mean_cac['mean'] - 1.96 * mean_cac['sem'],
                               mean_cac['mean'] + 1.96 * mean_cac['sem'],
                               alpha=0.2)

            ax.axhline(0, color='black', linestyle='--', linewidth=1)
            ax.grid(True, alpha=0.3)
            ax.set_xlabel('Trading days relative to event')
            ax.set_ylabel('Mean CAC (bp)')
            ax.set_title(f'{mat.replace("DGS", "")}y Treasury: {group_var.capitalize()} Comparison')
            ax.legend(frameon=False)
            fig.tight_layout()

            filename = f'heterogeneity_{group_var}_{mat}_{model}.png'
            fig.savefig(output_path / filename, dpi=150, bbox_inches='tight')
            plt.close(fig)

            # Store terminal CAC for summary
            for group_val in group_vals:
                subset = df_merged[
                    (df_merged[group_var] == group_val) &
                    (df_merged['maturity'] == mat) &
                    (df_merged['k'] == 5)
                ]
                if len(subset) > 0:
                    results.append({
                        'group_var': group_var,
                        'group_val': group_val,
                        'maturity': mat,
                        'terminal_cac_mean': subset['cac'].mean(),
                        'terminal_cac_sem': subset['cac'].sem(),
                        'n_events': subset['event_id'].nunique()
                    })

    # Save summary table
    results_df = pd.DataFrame(results)
    results_df.to_csv(output_path / f'heterogeneity_summary_{model}.csv', index=False)

    print(f"✓ Created heterogeneity plots in {output_dir}/")
    print(f"✓ Saved summary to heterogeneity_summary_{model}.csv")

    return results_df


def create_day0_barplot(mean_cac_df: pd.DataFrame, output_file: str):
    """Create bar chart of day-0 effects and [0,+2] CAC."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))

    maturities = mean_cac_df['maturity'].unique()
    models = mean_cac_df['model'].unique()

    # Day 0 effects
    day0_data = mean_cac_df[mean_cac_df['k'] == 0]

    x = np.arange(len(maturities))
    width = 0.35

    for i, mod in enumerate(models):
        mod_data = day0_data[day0_data['model'] == mod]
        values = [mod_data[mod_data['maturity'] == m]['mean_cac'].values[0]
                 if len(mod_data[mod_data['maturity'] == m]) > 0 else 0
                 for m in maturities]
        axes[0].bar(x + i*width, values, width, label=mod.capitalize())

    axes[0].set_xlabel('Maturity')
    axes[0].set_ylabel('Day-0 abnormal change (bp)')
    axes[0].set_title('Immediate Impact (Day 0)')
    axes[0].set_xticks(x + width / 2)
    axes[0].set_xticklabels([m.replace('DGS', '') + 'y' for m in maturities])
    axes[0].axhline(0, color='black', linestyle='-', linewidth=0.5)
    axes[0].legend()
    axes[0].grid(axis='y', alpha=0.3)

    # [0,+2] CAC
    day2_data = mean_cac_df[mean_cac_df['k'] == 2]

    for i, mod in enumerate(models):
        mod_data = day2_data[day2_data['model'] == mod]
        values = [mod_data[mod_data['maturity'] == m]['mean_cac'].values[0]
                 if len(mod_data[mod_data['maturity'] == m]) > 0 else 0
                 for m in maturities]
        axes[1].bar(x + i*width, values, width, label=mod.capitalize())

    axes[1].set_xlabel('Maturity')
    axes[1].set_ylabel('[0,+2] CAC (bp)')
    axes[1].set_title('3-Day Cumulative Effect')
    axes[1].set_xticks(x + width / 2)
    axes[1].set_xticklabels([m.replace('DGS', '') + 'y' for m in maturities])
    axes[1].axhline(0, color='black', linestyle='-', linewidth=0.5)
    axes[1].legend()
    axes[1].grid(axis='y', alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close(fig)

    print(f"✓ Created day-0 bar chart: {output_file}")
