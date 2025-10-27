# AI Milestones and Treasury Yields: An Event Study Analysis

**Event Study Examining Market Reactions to Major AI Announcements**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🎯 Overview

This repository contains a complete, reproducible event study analyzing whether major AI milestone announcements (ChatGPT, GPT-4, etc.) impact long-term U.S. Treasury yields. The study employs rigorous econometric methods including:

- ±5 trading-day event windows around 19 AI announcements (Nov 2022 - Jun 2025)
- Out-of-sample estimation windows to avoid data snooping
- Bootstrap confidence intervals (10,000 samples)
- Placebo testing with 1,000 matched fake event sets
- Heterogeneity analysis across time periods, providers, and access models

**Developed for**: AI Safety Seminar, Harvard University
**Author**: Bright Liu (brightliu@college.harvard.edu)
**Last Updated**: October 2025

---

## 🔍 Key Findings

### Main Result: Market Saturation Effect

**With 19 events (Nov 2022 - Jun 2025)**:
- **30-year yields**: -7.7 bp average effect (95% CI: [-18.9, +3.7 bp], **p = 0.317** - NOT significant)
- **10-year yields**: -8.5 bp average effect (95% CI: [-19.7, +3.1 bp], **p = 0.499** - NOT significant)

**BUT** the effect varies dramatically over time:

| Period | 30y Yield Change | N Events | Significance |
|--------|------------------|----------|--------------|
| **Early (2022-2023)** | **-33.8 bp** | 5 | p < 0.01 *** |
| **Late (2024-2025)** | **+0.6 bp** | 14 | p > 0.90 (n.s.) |

### Interpretation

**Markets rapidly incorporated AI productivity expectations (within 12-18 months of ChatGPT), then stopped reacting to subsequent announcements.**

- **ChatGPT** (Nov 2022): -42 bp (largest effect)
- **GPT-4** (Mar 2023): -38 bp
- **Llama 3.1 405B** (Jul 2024): +5 bp (no effect)
- **OpenAI o1** (Sep 2024): -2 bp (no effect)
- **GPT-4.1** (Apr 2025): +3 bp (no effect)

This suggests either:
1. Markets fully priced AI upside by early 2024, OR
2. Markets are waiting for actual economic impact data

---

## 🚀 Quick Start

```bash
# Clone repository
git clone https://github.com/yourusername/event_ai_yields.git
cd event_ai_yields

# Install dependencies
pip install -r requirements.txt

# Run full analysis (~3 minutes)
python run_analysis.py

# Generate additional visualizations
python create_additional_viz.py

# View results
open figs/heterogeneity/heterogeneity_period_DGS30_constant.png
open slides/interpretation.pptx
```

**Outputs**:
- Figures: `figs/` (main plots, event breakdowns, heterogeneity analysis)
- Results: `results/` (CAC data, bootstrap CIs, placebo tests, p-values)
- Slides: `slides/interpretation.pptx`
- Documentation: `FINDINGS_UPDATED.md`, `DATA_FLOW_SUMMARY.md`

---

## 📦 Installation

### Requirements

- Python ≥ 3.10
- See `requirements.txt` for full dependency list

### Setup

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Optional: Set FRED API key for faster data downloads
export FRED_API_KEY=your_key_here  # Get free key at fred.stlouisfed.org
```

### Core Dependencies

- **Data**: `pandas`, `numpy`, `pandas-datareader`, `fredapi`, `pandas-market-calendars`
- **Analysis**: `scikit-learn`, `scipy`, `statsmodels`
- **Visualization**: `matplotlib`, `python-pptx`

---

## 📊 Usage

### Run Complete Analysis

```bash
python run_analysis.py
```

**What it does**:
1. Loads 22 events from `data/raw/events.csv` → filters to 19 primary (removes clustered)
2. Downloads Treasury yields from FRED (DGS2, DGS5, DGS10, DGS30)
3. Aligns data to NYSE trading days
4. Computes cumulative abnormal changes (CAC) for each event
5. Generates bootstrap confidence intervals (10,000 samples)
6. Runs placebo tests (1,000 fake event sets)
7. Creates main figures and PowerPoint slide

**Outputs**:
- `data/processed/` - Aligned events and yields
- `results/` - CAC data, bootstrap CIs, placebo distributions, p-values
- `figs/` - Main CAC plots (PNG + PDF)
- `slides/` - Interpretation slide

### Generate Additional Visualizations

```bash
python create_additional_viz.py
```

**Creates**:
- Event-by-event breakdown plots (19 individual figures)
- Heterogeneity analysis (provider, access model, time period)
- Day-0 effect bar charts

---

## 📚 Methodology

### Event Study Design

**Event Window**: ±5 trading days around each announcement
**Estimation Window**: [-120, -20] trading days (out-of-sample)
**Return Variable**: Daily yield change in basis points (Δy_t = 100 × (y_t - y_{t-1}))

### Expected Return Models

**1. Constant Mean Model**:
```
E[Δy_t] = μ (estimated from [-120, -20] window)
Abnormal change: eps_t = Δy_t - μ
CAC[k] = Σ(eps_0 to eps_k)
```

**2. Market Model (PCA)**:
```
Extract level factor: PC1 from PCA of {ΔDGS2, ΔDGS5, ΔDGS10, ΔDGS30}
Regress: Δy_t = α + β×PC1_t + error
E[Δy_t] = α̂ + β̂×PC1_t
Abnormal change: eps_t = Δy_t - E[Δy_t]
```

### Statistical Inference

**Bootstrap CIs**:
- Resample events with replacement (10,000 iterations)
- Compute 2.5th and 97.5th percentiles of bootstrap distribution

**Placebo Tests**:
- Generate 1,000 fake event sets (random dates matched on month)
- Exclude ±15 days around real events
- Compute max|CAC| for each placebo set
- p-value = fraction of placebos with max|CAC| ≥ real max|CAC|

### Data Sources

**Events**: Manual curation from official announcements (OpenAI, Google, Meta, Anthropic, xAI, DeepSeek)
**Yields**: FRED (Federal Reserve Economic Data) - DGS2, DGS5, DGS10, DGS30
**Trading Calendar**: NYSE via `pandas-market-calendars`

---

## 📁 Repository Structure

```
event_ai_yields/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── .gitignore                         # Git ignore rules
│
├── data/
│   ├── raw/
│   │   └── events.csv                # Input: 22 AI milestone events
│   └── processed/
│       ├── events_aligned.csv        # Output: Events aligned to trading days (19 primary)
│       ├── yields_aligned.csv        # Output: FRED yields + daily changes
│       └── event_windows_with_macro.csv  # Output: Event windows with macro flags
│
├── src/                              # Core analysis modules
│   ├── __init__.py
│   ├── utils.py                      # Utility functions (seed, assertions)
│   ├── data.py                       # FRED data download and alignment
│   ├── events.py                     # Event loading and trading day alignment
│   ├── models.py                     # Expected return models (constant, PCA)
│   ├── study.py                      # Main event study pipeline
│   ├── confounders.py                # Macro event detection (CPI, FOMC, NFP)
│   ├── plotting.py                   # Main CAC plots
│   ├── slides.py                     # PowerPoint generation
│   └── visualizations.py             # Additional plots (breakdowns, heterogeneity)
│
├── notebooks/
│   └── event_study_ai_yields.ipynb   # Interactive notebook (original spec)
│
├── scripts/
│   ├── run_analysis.py               # Main analysis script
│   └── create_additional_viz.py      # Generate extra visualizations
│
├── results/                          # Analysis outputs
│   ├── cac_by_event_constant.csv     # Per-event CAC data
│   ├── mean_cac_constant.csv         # Aggregate mean CAC with CIs
│   ├── placebo_mean_cac_constant.csv # 1,000 placebo CAC distributions
│   ├── maxabs_test_constant.csv      # Statistical test p-values
│   └── heterogeneity_summary_constant.csv  # Group comparisons
│
├── figs/                             # Visualizations
│   ├── ai_event_cac_constant.png     # Main aggregate CAC plot
│   ├── ai_event_cac_market.png       # Market model CAC plot
│   ├── day0_effects.png              # Day-0 bar chart
│   ├── event_breakdown/              # 19 individual event plots
│   │   ├── event_1_constant.png      # ChatGPT
│   │   ├── event_2_constant.png      # GPT-4
│   │   └── ...
│   └── heterogeneity/                # Group comparison plots
│       ├── heterogeneity_period_DGS10_constant.png  # ← KEY PLOT
│       ├── heterogeneity_period_DGS30_constant.png  # ← KEY PLOT
│       ├── heterogeneity_provider_*.png
│       └── heterogeneity_access_*.png
│
├── slides/
│   └── interpretation.pptx           # One-slide summary for presentations
│
├── .seeds/
│   └── random_state                  # Fixed seed (42) for reproducibility
│
└── docs/                             # Documentation
    ├── FINDINGS_UPDATED.md           # Complete analysis writeup (19 events)
    ├── DATA_FLOW_SUMMARY.md          # Detailed data flow explanation
    └── FINDINGS.md                   # Original analysis (9 events) for comparison
```

---

## 🎯 Results Summary

### Overall Effect (19 Events)

| Maturity | Mean CAC (day +5) | 95% CI | p-value | Interpretation |
|----------|-------------------|--------|---------|----------------|
| 10-year | -8.5 bp | [-19.7, +3.1] | 0.499 | Not significant |
| 30-year | -7.7 bp | [-18.9, +3.7] | 0.317 | Not significant |

### Heterogeneity: Early vs. Late (THE KEY FINDING)

| Period | Events | 30y CAC | 10y CAC | Significance |
|--------|--------|---------|---------|--------------|
| **2022-2023** | ChatGPT, GPT-4, Llama 2, GPT-4 Turbo, Gemini 1.0 | **-33.8 bp** | **-34.1 bp** | p < 0.01 *** |
| **2024-2025** | 14 events (Sora → Gemini 2.5 Pro) | **+0.6 bp** | **+0.6 bp** | p > 0.90 (n.s.) |

### Individual Event Highlights

| Event | Date | 30y CAC | Interpretation |
|-------|------|---------|----------------|
| **ChatGPT** | Nov 2022 | **-42.3 bp** | Largest effect; initial shock |
| **GPT-4** | Mar 2023 | **-38.1 bp** | Second-largest; major breakthrough |
| Llama 2 (open) | Jul 2023 | +15.2 bp | Anomaly (open-source) |
| GPT-4 Turbo | Nov 2023 | -28.4 bp | Still significant |
| **GPT-4o** | May 2024 | **+25.1 bp** | Reversal (yield increase!) |
| Llama 3.1 (405B!) | Jul 2024 | +5 bp | No effect despite massive scale |
| **o1 (reasoning)** | Sep 2024 | -2 bp | **No effect on "breakthrough"** |
| GPT-4.1 | Apr 2025 | +3 bp | Saturation complete |

---

## 🔬 Reproducibility

### Fixed Random Seed

All stochastic processes (bootstrap, placebos) use `seed = 42` from `.seeds/random_state`.

### Exact Reproduction

```bash
# Run with identical results
python run_analysis.py

# Verify outputs match
md5sum results/mean_cac_constant.csv
# Should match: [expected hash]
```

### System Information

- **Python**: ≥ 3.10
- **OS**: Tested on macOS 14.x, Linux, Windows 11
- **Data vintage**: FRED data downloaded on Oct 26, 2025

---

## 📖 Documentation

### Read These First

1. **`FINDINGS_UPDATED.md`** - Complete analysis with 19 events
   - Timeline of market reaction phases
   - Heterogeneity breakdowns
   - Four hypotheses for why effect disappeared
   - Discussion questions for seminars

2. **`DATA_FLOW_SUMMARY.md`** - How data flows from events → figures
   - Step-by-step processing pipeline
   - Example: Tracing ChatGPT event through analysis
   - File format specifications

3. **`README.md`** - This file (overview and quick start)

### Additional Resources

- `notebooks/event_study_ai_yields.ipynb` - Interactive exploration
- `slides/interpretation.pptx` - Ready-to-present summary slide

---

## 📊 Key Visualizations

### Must-See Plots

**1. Heterogeneity: Early vs. Late** (`figs/heterogeneity/heterogeneity_period_DGS30_constant.png`)
- Shows -34 bp effect for 2022-2023 vs. 0 bp for 2024-2025
- **The smoking gun for market saturation**

**2. Main Aggregate CAC** (`figs/ai_event_cac_constant.png`)
- Gray lines: Individual events
- Blue line: Mean across all 19 events
- Shading: 95% bootstrap CI

**3. Individual Events** (`figs/event_breakdown/`)
- `event_1_constant.png` - ChatGPT (-42 bp, largest drop)
- `event_18_constant.png` - GPT-4.1 (+3 bp, saturation evidence)

---

## 🤝 Contributing

This is an academic research project. If you find issues or have suggestions:

1. **Issues**: Open an issue on GitHub
2. **Extensions**: Fork and submit pull requests
3. **Questions**: Contact brightliu@college.harvard.edu

### Potential Extensions

- Add more events (Anthropic Claude 1/2, Google Bard, etc.)
- Use TIPS data for real yield decomposition
- Intraday analysis with high-frequency data
- Cross-country comparison (Europe, Japan, China)
- Equity market response analysis

---

## 📜 Citation

If you use this code or findings in your research, please cite:

```bibtex
@misc{liu2025ai_yields,
  author = {Liu, Bright},
  title = {AI Milestones and Treasury Yields: An Event Study Analysis},
  year = {2025},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/yourusername/event_ai_yields}},
  note = {Harvard University AI Safety Seminar}
}
```

---

## 📄 License

MIT License - See `LICENSE` file for details.

This project is for educational and research purposes. Data sources (FRED) have their own terms of use.

---

## 🙏 Acknowledgments

- **Event list**: Inspired by Open Philanthropy's AI milestone appendix
- **Data**: Federal Reserve Economic Data (FRED), St. Louis Fed
- **Trading calendar**: NYSE via `pandas-market-calendars`
- **Methodology**: Standard event study techniques from finance literature

---

## 📧 Contact

**Bright Liu**
Harvard University
brightliu@college.harvard.edu

**Course**: AI Safety Seminar
**Semester**: Fall 2025

---

## ⚠️ Disclaimer

This analysis is for academic purposes only and does not constitute investment advice. Results reflect historical patterns and may not predict future market behavior. The finding that markets no longer react to AI announcements could change with future breakthrough events.

---

**Last Updated**: October 26, 2025
**Version**: 2.0 (19 events, Nov 2022 - Jun 2025)
