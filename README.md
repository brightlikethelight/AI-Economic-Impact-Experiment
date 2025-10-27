# Event Study: Do AI Milestone Announcements Move Long‑Term U.S. Treasury Yields?

**Repo:** `event_ai_yields`  
**Audience:** Graduate macro/finance seminar — discussion‑ready and auditable.  
**Entry point:** `notebooks/event_study_ai_yields.ipynb` (run end‑to‑end).

---

## Research question

Do “giant‑leap” AI announcements lower far‑forward real rates (proxied by **10‑year** and **30‑year** **nominal** Treasury yields)?  
We implement an event study on daily data using ±5 **trading‑day** windows and compute **cumulative abnormal changes (CAC)** in **basis points**.

## Methods (short)

- **Return variable (yields):** Δy_t = y_t − y_{t−1} in **bp** for DGS10 and DGS30 (optionally DGS2, DGS5).
- **Abnormal change:** ε_t = Δy_t − E[Δy_t | model]. Two baselines:
  1) **Constant‑mean** (μ from a pre‑event estimation window), and  
  2) **Market‑model (rates):** regress Δy^τ on the **level factor** = PC1 of {ΔDGS2, ΔDGS5, ΔDGS10, ΔDGS30} estimated **out‑of‑window** (fallback: ΔDGS5 for 10y; ΔDGS10 for 30y).
- **Estimation window:** [−120, −20] **trading days**; **Event window:** [−5, +5].
- **Aggregation & inference:** cross‑event average CAC with **nonparametric block bootstrap** over events (B=10,000; seed fixed), **placebo envelope** (1000 matched non‑event sets, excluding ±15d around real events), and a simple **max‑|CAC|** test.
- **Calendar:** NYSE trading days (via `pandas_market_calendars`). We **drop weekends/holidays** and only forward‑fill to **align maturities**, not to create synthetic trading days.
- **Confounders:** flag CPI/FOMC/NFP inside windows and optionally exclude those days in a masked re‑run.

## Reproduce

```bash
# (optional) export FRED_API_KEY=YOURKEY   # if available; code falls back to pandas_datareader
python -m pip install -r requirements.txt

# Run the notebook end-to-end and save a copy of the executed notebook
jupyter nbconvert --to notebook --execute notebooks/event_study_ai_yields.ipynb   --output notebooks/event_study_ai_yields_ran.ipynb
```

Outputs will be written to:

- `data/processed/events_aligned.csv` — event dates after close/shift logic.  
- `data/processed/yields_aligned.csv` — trading‑day‑aligned yields and Δy (bp).  
- `results/cac_by_event_constant.csv`, `results/mean_cac_constant.csv`, analogous `*_market.csv`.  
- `figs/ai_event_cac_constant.png` and `.pdf` (and `*_market.*`).  
- `slides/interpretation.pptx` — one‑slide takeaway.

## Quality checks

- Events aligned & shifted (`after_close` → next trading day; per‑event override supported).  
- No overlapping windows in **primary** spec by default (`allow_overlap=False`).  
- Models estimated **only** on pre‑event data.  
- Bootstrap seeds fixed; B ≥ 10,000.  
- Figure exported (PNG+PDF), labeled, units in **bp**.  
- Slide generated with effect sizes; placebos summarized.

## Data sources & citations

- **Yields:** FRED daily series DGS2, DGS5, DGS10, DGS30.
- **Trading calendar:** NYSE via `pandas_market_calendars`.
- **Macro calendars (confounders):** BLS **CPI** & **Employment Situation** schedules and Federal Reserve **FOMC** calendars (parsed programmatically).
- **Events list:** `data/raw/events.csv` cites official blogs/press for time stamps when available.

### Event sources (starter list)

- ChatGPT launch (2022‑11‑30), OpenAI.  
- GPT‑4 (2023‑03‑14), OpenAI.  
- Llama 2 (2023‑07‑18), Meta.  
- OpenAI DevDay (GPT‑4 Turbo; 2023‑11‑06), OpenAI.  
- Gemini 1.0 (2023‑12‑06), Google.  
- Sora (2024‑02‑15), OpenAI.  
- Claude 3 (2024‑03‑04), Anthropic.  
- Llama 3 (2024‑04‑18), Meta.  
- GPT‑4o (2024‑05‑13), OpenAI.

See `data/raw/events.csv` for URLs and time stamps.

## Notes on timing

If an announcement is **after U.S. market close** (≈ 4:00pm ET), we shift the event to the **next trading day**. If time is unknown, default is **no shift** (overrideable per event with `shift_override`).

## Folder layout

```
event_ai_yields/
  data/{raw,processed}
  figs/
  slides/
  src/
  notebooks/
  results/
  .seeds/
  README.md
  requirements.txt
```

## License

Code is MIT; please attribute sources for any copied event/timestamp lists.
