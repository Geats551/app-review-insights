# App Review Insights — LaienTech Homework

> Assessment: [retro-labs/app-review-insights](https://github.com/retro-labs/app-review-insights)  
> Target app (U.S. storefront reviews only):  
> https://apps.apple.com/us/app/workout-for-women-home-gym/id839285684

Standalone project: **real App Store reviews → PRD → test cases**, with a runnable Streamlit UI and full review traceability.

---

## Quick start

```bash
cd app-review-insights

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Or double-click `run.bat` on Windows.

Open http://localhost:8501 → keep **Demo mode** on → click **Start Analysis**.

### Modes

| Mode | When to use |
|------|-------------|
| **Demo mode (default)** | No API key. Uses real cached U.S. reviews + rule-based analysis. Fully review-traceable. |
| **Cached reviews** | Skip live RSS; read `data/sample_reviews.json` |
| **Live LLM** | Uncheck Demo mode; set `DASHSCOPE_API_KEY` in `.env` |

```bash
copy .env.example .env
# set DASHSCOPE_API_KEY=...
```

---

## What this delivers

| Requirement | Implementation |
|-------------|----------------|
| Collect reviews | `collector.py` — Apple **iTunes RSS** (U.S.), not HTML scrape |
| Clean & structure | `cleaner.py` |
| Classify & analyze | LLM (`llm_tasks.py`) or offline rules (`offline_analysis.py`) |
| Next-version plan + PRD | with `multi_version_plan` |
| Test cases from PRD | every case has `source_review_ids` |
| Progress + interim artifacts | Streamlit tabs + progress bar |
| Offline reviewable | **497 real U.S. reviews** in `data/sample_reviews.json` |

---

## Data collection method

**Source:** Apple iTunes Customer Reviews RSS (U.S. storefront)

```text
https://itunes.apple.com/rss/customerreviews/page={1..10}/id={app_id}/sortby=mostrecent/json
```

| Item | Detail |
|------|--------|
| Why this API | Official public RSS; **not** scraping App Store HTML |
| Coverage | Up to ~10 pages × ~50 ≈ **~500 most recent** U.S. reviews |
| Rate limit | ~1.2s delay between page requests |
| Current cache | **497** real reviews in `data/sample_reviews.json` |
| Limitations | No deep history beyond RSS window; U.S. only |

Refresh cache:

```bash
python refresh_cache.py
```

We **do not fabricate reviews**. Live fetch failure falls back to the cached real dataset and is labeled in UI metadata.

---

## Workflow

```
URL input
  → collect (iTunes RSS US)
  → clean
  → classify (LLM or keyword rules)
  → analyze (issue clusters + source_review_ids)
  → PRD + multi_version_plan
  → test cases (cite requirement + review_ids)
  → Streamlit tabs (Raw / Cleaned / Issues / PRD / TC / Traceability)
```

LangGraph path: `pipeline.py`  
Demo path: `offline_analysis.py` (still bound to real `review_id`s)

### Anti-hallucination

1. Never invent review rows  
2. Require `source_review_ids` on issues / requirements / test cases  
3. Drop IDs not in the collected set  
4. Demo mode uses deterministic keyword matching on raw text  
5. Traceability tab shows TC → review body  

---

## Project layout

```
app-review-insights/
  app.py                 # Streamlit UI
  pipeline.py            # LangGraph pipeline
  collector.py
  cleaner.py
  llm_tasks.py
  offline_analysis.py
  prompts.py / states.py / config.py
  refresh_cache.py
  requirements.txt
  .env.example
  run.bat
  data/sample_reviews.json
  README.md
```

---

## Submit to GitHub

1. Create a **public** repo (do **not** PR to `retro-labs/app-review-insights`)  
2. Push this folder with multiple commits  
3. Email HR the link ≥ 1 day before onsite

```text
Homework：https://github.com/<you>/app-review-insights
运行：pip install -r requirements.txt && streamlit run app.py
Demo mode 无需 API Key（内置 497 条美区真实评论）
姓名：xxx｜希望面试日期：周x
```

---

## License

MIT
