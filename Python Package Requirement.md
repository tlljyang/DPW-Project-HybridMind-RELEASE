# Python Package Requirements

## Web Backend (Docker/backend/)

| Package | Version |
|---------|---------|
| fastapi | 0.115.6 |
| uvicorn[standard] | 0.34.0 |
| pydantic | 2.13.4 |
| celery | 5.4.0 |
| redis | 5.2.1 |
| sse-starlette | 2.2.1 |

## Data Processing & Analysis

| Package | Version |
|---------|---------|
| numpy | 2.2.1 |
| pandas | 2.2.3 |
| scipy | 1.14.1 |

## Machine Learning

| Package | Version |
|---------|---------|
| scikit-learn | 1.6.1 |
| xgboost | 2.1.3 |
| lightgbm | 4.5.0 |
| joblib | 1.4.2 |
| torch | 2.12.0 |

## Visualization

| Package | Version |
|---------|---------|
| matplotlib | 3.10.0 |
| seaborn | 0.13.2 |
| wordcloud | 1.9.6 |

## Time Series

| Package | Version |
|---------|---------|
| statsmodels | 0.14.6 |
| prophet | 1.3.0 |

## Database

| Package | Version |
|---------|---------|
| psycopg2 | 2.9.12 |

## AI / Report Generation

| Package | Version |
|---------|---------|
| fpdf2 | 2.8.7 |

---

## Combined pip install

```bash
pip install -r requirements.txt
```

## Source Files Reference

| Dependency | Used In |
|------------|---------|
| fastapi | `Docker/backend/main.py`, `Docker/backend/routers/*.py` |
| uvicorn | `Docker/backend/Dockerfile` |
| pydantic | `Docker/backend/routers/ai_summary.py`, `Docker/backend/routers/ml.py` |
| celery | `Docker/backend/celery_app.py`, `Docker/backend/routers/analysis.py`, `Docker/backend/routers/ai_summary.py` |
| redis | `Docker/backend/celery_app.py` |
| sse-starlette | `Docker/backend/routers/analysis.py`, `Docker/backend/routers/ai_summary.py` |
| numpy | All model scripts, analysis scripts |
| pandas | All model scripts, analysis scripts, `DB/` scripts |
| scipy | `Model-Script/predict.py`, `Model-Script/recommendation.py`, `Model-Script/clustering.py` |
| scikit-learn | `Model-Script/*.py` (all ML scripts) |
| xgboost | `Model-Script/classification.py`, `Model-Script/regression.py`, `Model-Script/deep_learning.py` |
| lightgbm | `Model-Script/classification.py`, `Model-Script/regression.py` |
| joblib | `Model-Script/*.py` (all ML scripts) |
| torch | `Model-Script/deep_learning.py`, `Model-Script/predict.py` |
| matplotlib | `Analysis-Script/charts/_common.py`, `Model-Script/*.py` |
| seaborn | `Analysis-Script/charts/_common.py`, `Model-Script/*.py` |
| wordcloud | `Analysis-Script/charts/chart_21_keyword_wordcloud.py` |
| statsmodels | `Analysis-Script/charts/chart_35_time_series_decomposition.py`, `Model-Script/deep_learning.py` |
| prophet | `Model-Script/deep_learning.py` |
| psycopg2 | `DB/db_import.py`, `DB/CleanBase-v5.py` |
| fpdf2 | `Model-Script/ai_summary.py` |
