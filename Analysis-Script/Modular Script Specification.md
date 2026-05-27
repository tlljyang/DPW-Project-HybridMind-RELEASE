# Chart Script Interface Specification

This document defines the contract between individual chart scripts and the analysis framework. Follow these rules to add, modify, or remove charts.

---

## Quick Start

To add a new chart, create a file `charts/chart_XX_name.py` (where `XX` is a zero-padded number) with two things:

1. A `CHART_META` dictionary (module-level variable)
2. A `plot(data, output_dir)` function

That's it. The framework auto-discovers all `chart_*.py` files in the `charts/` directory — no registration code needed.

---

## File Naming

```
charts/chart_XX_descriptive_name.py
```

- Must start with `chart_`
- Must end with `.py`
- `XX` is a zero-padded number (e.g. `01`, `28`, `40`)
- The number determines sort order within a section
- The number prefix of output filenames must match (e.g. `28_rating_vs_revenue.png`)

---

## CHART_META

A module-level dictionary that declares the chart's identity, placement, and output.

```python
CHART_META = {
    'id': '28_rating_vs_revenue',
    'section': 'revenue',
    'title': 'Rating vs Revenue',
    'description': 'Does high rating equal high revenue? The commercial vs artistic divide',
    'requires': ['movies'],
    'figures': ['28_rating_vs_revenue.png'],
}
```

### Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `str` | Yes | Unique identifier. Must match the filename pattern (without `chart_` prefix and `.py` suffix). Used as the registry key. |
| `section` | `str` | Yes | Which tab/section this chart belongs to. Must be one of the known section keys (see below). |
| `title` | `str` | Yes | Human-readable chart title, displayed as a heading in the UI. |
| `description` | `str` | Yes | One-line explanation of what the chart shows. Displayed as a caption below the figure. |
| `requires` | `list[str]` | Yes | Data keys this chart needs. The chart is skipped if any required key is missing from `data`. Possible values: `'movies'`, `'credits'`, `'keywords'`, `'ratings'`, `'links'`. |
| `figures` | `list[str]` | Yes | List of PNG filenames this chart produces. Must be relative to `output_dir`. Typically one file, but can be multiple. |

### Section Keys

| Key | UI Tab Title |
|-----|-------------|
| `genre` | Genre Analysis |
| `rating` | Rating Analysis |
| `time` | Time Trends |
| `revenue` | Revenue & ROI |
| `credits` | Cast & Crew |
| `language` | Language & Country |
| `keywords` | Keywords |
| `correlation` | Feature Correlation |
| `collection` | Collections |

To add a new section, add an entry to `SECTION_TITLES` in `charts/__init__.py` and add a corresponding nav link in the frontend.

---

## plot(data, output_dir)

The entry point function. The framework calls this to generate the chart.

```python
def plot(data, output_dir):
    """
    Args:
        data: dict with keys matching CHART_META['requires']
              data['movies']   -> pd.DataFrame (preprocessed)
              data['credits']  -> pd.DataFrame (raw)
              data['keywords'] -> pd.DataFrame (raw)
              data['ratings']  -> pd.DataFrame (raw)
              data['links']    -> pd.DataFrame (raw)
        output_dir: str, absolute path to write PNG files to

    Returns:
        dict: Report data for this chart. Keys are arbitrary and will be
              merged into the section-level report. Special key 'figures'
              (list[str]) is merged separately. Return {} if no report data.
    """
```

### Input: `data`

| Key | DataFrame | Preprocessed? | Notes |
|-----|-----------|---------------|-------|
| `movies` | `movies_metadata.csv` | Yes | Has extra columns: `release_year`, `release_month`, `release_decade`, `genres_list`, `production_companies_list`, `production_countries_list`, `spoken_languages_list`, `belongs_to_collection_parsed`. Budget/revenue of 0 replaced with NaN. |
| `credits` | `credits.csv` | No | Raw CSV columns. |
| `keywords` | `keywords.csv` | No | Raw CSV columns. |
| `ratings` | `ratings_small.csv` | No | Raw CSV columns: userId, movieId, rating, timestamp. |
| `links` | `links_small.csv` | No | Raw CSV columns. |

### Input: `output_dir`

Absolute path to the directory where PNG files must be saved. Filenames must match those declared in `CHART_META['figures']`.

### Output: `dict`

Return a dictionary with any analysis results. The framework merges all chart results within a section into a single section report. Two merge rules:

1. Keys other than `'figures'` are merged directly into the section report dict. If two charts in the same section produce the same key, the later one overwrites.
2. The `'figures'` key (list of filename strings) is concatenated across charts.

Return `{}` if you have no report data to contribute.

---

## Common Imports

Every chart script should begin with:

```python
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *
```

This provides:

- **Libraries**: `numpy`, `pandas`, `matplotlib.pyplot`, `matplotlib.ticker`, `seaborn`, `json`, `ast`, `Counter`
- **Configuration**: Agg backend, cross-platform CJK font setup, seaborn whitegrid theme
- **Utilities**:
  - `safe_parse_json(val)` — Parse JSON/dict strings from CSV columns into Python lists
  - `fmt_millions(x, _)` — Matplotlib tick formatter: `150000000` → `$150M`

Do not call `matplotlib.use()` or `sns.set_theme()` again — `_common.py` already handles this.

---

## Complete Example

```python
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from _common import *

CHART_META = {
    'id': '99_my_new_chart',
    'section': 'revenue',
    'title': 'My New Chart',
    'description': 'A scatter plot of budget vs ROI colored by genre',
    'requires': ['movies'],
    'figures': ['99_my_new_chart.png'],
}

def plot(data, output_dir):
    movies = data['movies']
    report = {}

    valid = movies.dropna(subset=['budget', 'revenue'])
    valid = valid[(valid['budget'] > 0) & (valid['revenue'] > 0)]
    valid['roi'] = (valid['revenue'] - valid['budget']) / valid['budget']

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(valid['budget'], valid['roi'], alpha=0.3, s=10)
    ax.set_title('Budget vs ROI', fontsize=14, fontweight='bold')
    ax.set_xlabel('Budget ($)')
    ax.set_ylabel('ROI (x)')
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(fmt_millions))
    ax.set_ylim(-5, 50)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, '99_my_new_chart.png'), dpi=150, bbox_inches='tight')
    plt.close(fig)

    report['avg_roi'] = float(valid['roi'].mean())
    report['median_roi'] = float(valid['roi'].median())
    return report
```

---

## How Auto-Discovery Works

`charts/__init__.py` scans the `charts/` directory at import time:

1. Finds all files matching `chart_*.py`
2. Imports each as a Python module
3. Checks for `CHART_META` and `plot` attributes
4. Registers the chart in three data structures:
   - `CHART_REGISTRY[id]` → the `plot` function
   - `CHART_METAS[id]` → the `CHART_META` dict
   - `SECTION_CHARTS[section]` → list of chart ids in that section

The main script (`analyze.py`) iterates `SECTION_CHARTS` to run all charts and writes results to `analysis_summary.json`.

---

## How to Add a Chart

1. Create `charts/chart_XX_name.py` following the template above
2. Run `python -c "from charts import CHART_REGISTRY; print(len(CHART_REGISTRY))"` to verify it loads
3. Done. No other files need modification.

## How to Remove a Chart

1. Delete the `chart_XX_name.py` file
2. Done. The framework will no longer discover it.

## How to Move a Chart to a Different Section

1. Change the `section` value in `CHART_META`
2. If the new section doesn't exist yet, add it to `SECTION_TITLES` in `charts/__init__.py` and add a nav link in the frontend

---

## Data Flow

```
CSV files
    │
    ▼
analyze.py  ──load_data()──►  data dict
    │
    │  for each chart in SECTION_CHARTS:
    │      run_chart(id, data, output_dir)
    │              │
    │              ▼
    │      chart_XX.py::plot(data, output_dir)
    │              │
    │              ├──► PNG files in output_dir/
    │              └──► report dict
    │
    ▼
analysis_summary.json  (report data + _meta with chart metadata)
search_index.json      (movie search index)
```

---

## NaN / Infinity Handling

All report data passes through `sanitize_for_json()` before being written to `analysis_summary.json`. This converts `NaN` and `Infinity` to `None`. However, you should still avoid producing NaN in numeric fields when possible — use `pd.isna()` checks and provide sensible defaults.

---

## AI Summary Integration

The AI summary module (`ai_summary.py`) scans the output directory for all `.png` files and sends each to the vision API for analysis. It does not depend on sections or metadata — adding or removing charts automatically changes what the AI analyzes. No additional integration is needed.
