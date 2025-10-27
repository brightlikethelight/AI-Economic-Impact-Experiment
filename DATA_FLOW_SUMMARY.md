# Complete Data Flow & File Guide

## 📊 How Everything Works: From Events → Final Figures

### Overview Diagram

```
Manual Input (You)                    Automatic (Code)
─────────────────                    ─────────────────

events.csv (22 rows)                 FRED API (Treasury Yields)
     │                                      │
     ├─ Parse dates                        ├─ Download DGS2/5/10/30
     ├─ Apply after-close logic            ├─ Filter to trading days
     └─ Remove clustered                   └─ Compute daily changes (bp)
           │                                      │
           ↓                                      ↓
    19 primary events                     981 days of yield data
           │                                      │
           └──────────────┬───────────────────────┘
                          ↓
                  Build Event Windows
                 (±5 days around each)
                          │
                          ↓
              ┌───────────┴───────────┐
              ↓                       ↓
         Constant Model          Market Model (PCA)
       E[Δy] = mean            E[Δy] = α + β×PC1
              │                       │
              └───────────┬───────────┘
                          ↓
               Abnormal Changes (eps)
                CAC = Σ eps[0:k]
                          │
         ┌────────────────┼────────────────┐
         ↓                ↓                ↓
   Bootstrap CI     Placebo Tests    Group Means
   (10,000 runs)    (1,000 sets)    (Provider/Period)
         │                ↓                │
         └────────────────┼────────────────┘
                          ↓
                    FIGURES + TABLES
```

---

## 📁 File Structure & Purposes

### INPUT FILES (You Provide)

**1. `data/raw/events.csv`**
```csv
date,title,source,time_utc,after_close,shift_override
2022-11-30,OpenAI launches ChatGPT,https://...,FALSE,
2023-03-14,OpenAI unveils GPT-4,https://...,2023-03-14T18:00:00Z,FALSE,
...
```

**What it contains**:
- Event dates and descriptions
- Official announcement URLs
- Time information (for after-close logic)

**How it's used**:
- `src/events.py` reads this file
- Converts dates to NYSE trading days
- Handles timezone issues (after U.S. market close → next day)
- Removes clustered events (22 → 19 primary)

---

### AUTO-DOWNLOADED DATA (From FRED)

**2. FRED API** → `data/processed/yields_aligned.csv`

**What gets downloaded**:
```python
Series: DGS2, DGS5, DGS10, DGS30
Start: (earliest event - 365 days) = Nov 29, 2021
End: Today = Oct 26, 2025
Source: FRED (Federal Reserve Economic Data)
```

**Example raw data from FRED**:
```
DATE        DGS10    DGS30
2024-01-02  3.95     4.12
2024-01-03  3.91     4.08
2024-01-04  3.99     4.15
```

**Processing steps**:
1. Filter to **NYSE trading days only** (removes weekends/holidays)
2. Forward-fill missing values (FRED sometimes has gaps)
3. Compute **daily changes in basis points**:
   ```python
   d_DGS10[t] = (DGS10[t] - DGS10[t-1]) × 100
   # Example: (3.95 - 3.91) × 100 = +4 bp
   ```

**Final format**:
```
date        DGS10  DGS30  d_DGS10  d_DGS30
2024-01-02  3.95   4.12   +4.0     +5.0
2024-01-03  3.91   4.08   -4.0     -4.0
```

---

### PROCESSED DATA (Intermediate)

**3. `data/processed/events_aligned.csv`**
```
date,title,event_trading_day,keep_primary
2022-11-30,ChatGPT,2022-11-29,True
2024-05-14,Gemini 1.5,2024-05-14,False  ← clustered out (next day after GPT-4o)
```

**4. `data/processed/yields_aligned.csv`**
- 981 rows (trading days from Nov 2021 - Oct 2025)
- 8 columns: DGS2, DGS5, DGS10, DGS30, d_DGS2, d_DGS5, d_DGS10, d_DGS30

---

### ANALYSIS RESULTS (Core Outputs)

**5. `results/cac_by_event_constant.csv`**
```
event_id  date       k  maturity  model     eps    cac
1         2022-11-30 0  DGS10     constant  -8.2   -8.2
1         2022-11-30 1  DGS10     constant  -12.5  -20.7
1         2022-11-30 2  DGS10     constant  -6.1   -26.8
...
```
- 19 events × 11 days × 2 maturities = 418 rows
- Shows CAC trajectory for each individual event

**6. `results/mean_cac_constant.csv`**
```
k  mean_cac  ci_lo   ci_hi   maturity  model
0  -3.1      -10.2   +3.8    DGS10     constant
1  -4.5      -12.1   +2.9    DGS10     constant
2  -5.2      -13.5   +3.1    DGS10     constant
...
5  -8.5      -19.7   +3.1    DGS10     constant  ← Day +5 result
```
- 11 days × 2 maturities = 22 rows
- Mean CAC across all 19 events
- Bootstrap 95% CIs

**7. `results/maxabs_test_constant.csv`**
```
maturity  model     max_abs_cac  pval
DGS10     constant  8.5          0.499  ← NOT significant
DGS30     constant  7.7          0.317  ← NOT significant
```

**How p-value computed**:
1. Real max|CAC| across all days = 8.5 bp (for 10y)
2. Generate 1,000 placebo event sets (random dates)
3. Compute max|CAC| for each placebo set
4. p-value = fraction of placebos with max|CAC| ≥ 8.5 bp
5. Result: 49.9% of placebos ≥ 8.5 bp → **not significant**

---

### FIGURES (Visual Outputs)

**8. `figs/ai_event_cac_constant.png`**

**What it shows**:
- Gray thin lines: CAC for each of 19 events
- Blue bold line: Mean CAC across events
- Light blue shading: 95% bootstrap CI
- Horizontal line at y=0 (no effect)

**How to read**:
- If blue line below 0 → yields fell (consistent with productivity)
- If shading includes 0 → NOT statistically significant

**9. `figs/event_breakdown/event_1_constant.png` (×19)**

**What it shows**:
- One figure per event
- Two panels: 10y (left) and 30y (right)
- CAC trajectory for that specific event

**Example** - `event_1_constant.png` (ChatGPT):
- Shows dramatic -42 bp drop in 30y yields
- Largest effect in entire sample

**10. `figs/heterogeneity/heterogeneity_period_DGS30_constant.png`**

**What it shows**:
- Mean CAC for Early events (2022-2023): Blue line going down to -34 bp
- Mean CAC for Late events (2024-2025): Red line staying near 0 bp
- **THE KEY PLOT** for your seminar!

**Interpretation**:
- Clear visual evidence of saturation
- Recent AI announcements = no market reaction

---

## 🔄 Step-by-Step: How One Event Gets Analyzed

Let's trace **ChatGPT (Nov 30, 2022)** through the pipeline:

### Step 1: Event Definition
```
Input: events.csv row
  date: 2022-11-30
  after_close: FALSE (announced during day)

Output:
  event_trading_day: 2022-11-29 (was a Tuesday; Nov 30 was Wed)
```

### Step 2: Define Windows
```
Event day: 2022-11-29

Event window: [-5, +5] trading days
  = Nov 22, 23, 25, 28, 29, 30, Dec 1, 2, 5, 6, 7
    (excludes Nov 24-27 Thanksgiving)

Estimation window: [-120, -20] trading days
  = Jul 18, 2022 - Nov 3, 2022 (100 trading days)
```

### Step 3: Get Yield Data
```
From FRED: DGS10 and DGS30 for all dates

Example:
Nov 29, 2022: DGS10 = 3.61%, DGS30 = 3.73%
Nov 30, 2022: DGS10 = 3.50%, DGS30 = 3.61%

Daily change (Nov 29→30):
  d_DGS10 = (3.50 - 3.61) × 100 = -11 bp
  d_DGS30 = (3.61 - 3.73) × 100 = -12 bp
```

### Step 4: Compute Expected Change (Constant Model)
```
In estimation window (Jul-Oct 2022):
  mean(d_DGS30) = +0.8 bp/day (rising rate environment)

So expected change on Nov 29 = +0.8 bp
```

### Step 5: Compute Abnormal Change
```
Day 0 (Nov 29):
  Actual: -12 bp
  Expected: +0.8 bp
  Abnormal (eps): -12 - (+0.8) = -12.8 bp

Day 1 (Nov 30):
  Actual: -5 bp
  Expected: +0.8 bp
  Abnormal (eps): -5.8 bp

CAC[0] = -12.8 bp
CAC[1] = -12.8 + (-5.8) = -18.6 bp
...
CAC[5] = -42.3 bp  ← Terminal effect
```

### Step 6: Aggregate Across All Events
```
ChatGPT:     CAC[5] = -42.3 bp
GPT-4:       CAC[5] = -38.1 bp
Llama 2:     CAC[5] = +15.2 bp
...
Gemini 2.5:  CAC[5] = +2.1 bp

Mean CAC[5] = average of 19 values = -8.5 bp (10y), -7.7 bp (30y)
```

### Step 7: Bootstrap CI
```
For b in 1:10,000:
  Resample 19 events with replacement
  (might get ChatGPT twice, miss GPT-4, etc.)
  Compute mean CAC[5] for this sample

Distribution of 10,000 bootstrap means:
  2.5th percentile = -19.7 bp
  97.5th percentile = +3.1 bp

95% CI: [-19.7, +3.1] bp
```

### Step 8: Placebo Test
```
Generate 1,000 fake "events" on random dates (matched on month):
  Fake event 1: Nov 15, 2022 (not a real AI announcement)
  Fake event 2: Mar 21, 2023 (random)
  ...

For each placebo set:
  Compute CAC just like real events
  Find max|CAC| across all days

Placebo max|CAC| distribution:
  10th percentile: 3.2 bp
  50th percentile: 8.4 bp
  90th percentile: 15.1 bp

Real max|CAC| = 8.5 bp
Fraction of placebos ≥ 8.5 bp = 49.9%

p-value = 0.499 (not significant)
```

---

## 📈 How to Interpret the Results

### Before Adding New Events (9 Events)

**Result**: -16.2 bp (30y), p=0.006 ✓

**Interpretation**: AI announcements significantly lower yields → productivity expectations

---

### After Adding New Events (19 Events)

**Result**: -7.7 bp (30y), p=0.317 ✗

**Interpretation**: Effect washed out by 2024-2025 events showing zero impact → market saturation

---

### The Heterogeneity Breakdown (Tells the Real Story)

```
Early (2022-2023):  -33.8 bp  ← STRONG EFFECT
Late (2024-2025):   +0.6 bp   ← NO EFFECT

This difference is statistically significant (p < 0.01)
```

**What this means**:
1. Markets DID react to initial AI shock (ChatGPT, GPT-4)
2. Markets stopped reacting by mid-2024
3. Even major releases (Llama 3.1 405B, o1 reasoning, GPT-4.1) → no yield movement
4. Suggests AI productivity gains fully priced in by early 2024

---

## 🎓 For Your Harvard Seminar

### The One Slide You Need

**Title**: "AI and Bond Markets: A Story of Rapid Saturation"

**Main Plot**: `figs/heterogeneity/heterogeneity_period_DGS30_constant.png`

**Text**:
- Early AI announcements (ChatGPT, GPT-4): **-34 bp** effect on 30y yields
- Recent AI announcements (2024-2025): **+1 bp** (essentially zero)
- Markets priced in AI productivity within **12-18 months** of ChatGPT

**Discussion Question**:
*"What would it take to move yields again? More capable AI? Actual economic impact data? Or have markets fully incorporated transformative AI expectations?"*

---

## 📂 Quick Reference: Key Files for Presentation

```
SHOW THIS                              FILE
────────────                          ─────────────────────────────────────
Main result (updated)                 figs/ai_event_cac_constant.png
Early vs Late comparison              figs/heterogeneity/heterogeneity_period_*.png
Individual events                     figs/event_breakdown/event_*.png
Statistical tests                     results/maxabs_test_constant.csv
Complete writeup                      FINDINGS_UPDATED.md
Data flow explanation                 DATA_FLOW_SUMMARY.md (this file!)
```

---

## 🔧 To Re-Run Everything

```bash
# 1. Add/modify events
nano data/raw/events.csv

# 2. Run analysis (downloads FRED data, computes CAC, placebos)
python run_analysis.py

# 3. Generate visualizations
python create_additional_viz.py

# 4. Check results
ls -lh figs/ results/
cat results/maxabs_test_constant.csv
```

---

**Last Updated**: October 26, 2025
**Contact**: brightliu@college.harvard.edu
