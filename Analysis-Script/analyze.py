import os
import sys
import json
import ast
import math
import warnings
import numpy as np
import pandas as pd
from collections import Counter

warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charts import CHART_REGISTRY, SECTION_CHARTS, CHART_METAS, SECTION_TITLES


def safe_json_default(obj):
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


def sanitize_for_json(obj):
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return sanitize_for_json(obj.tolist())
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(item) for item in obj]
    return obj


def safe_parse_json(val):
    if pd.isna(val) or val == '' or val == '[]' or val is None:
        return []
    if isinstance(val, list):
        return val
    try:
        result = json.loads(val)
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        return []
    except (json.JSONDecodeError, TypeError):
        try:
            result = ast.literal_eval(val)
            if isinstance(result, list):
                return result
            if isinstance(result, dict):
                return [result]
            return []
        except (ValueError, SyntaxError):
            return []


def load_data(data_dir):
    data = {}
    movies_path = os.path.join(data_dir, 'movies_metadata.csv')
    if os.path.exists(movies_path):
        data['movies'] = pd.read_csv(movies_path, low_memory=False)
    credits_path = os.path.join(data_dir, 'credits.csv')
    if os.path.exists(credits_path):
        data['credits'] = pd.read_csv(credits_path, low_memory=False)
    keywords_path = os.path.join(data_dir, 'keywords.csv')
    if os.path.exists(keywords_path):
        data['keywords'] = pd.read_csv(keywords_path, low_memory=False)
    ratings_path = os.path.join(data_dir, 'ratings_small.csv')
    if os.path.exists(ratings_path):
        data['ratings'] = pd.read_csv(ratings_path, low_memory=False)
    links_path = os.path.join(data_dir, 'links_small.csv')
    if os.path.exists(links_path):
        data['links'] = pd.read_csv(links_path, low_memory=False)
    return data


def preprocess_movies(movies):
    movies = movies.copy()
    movies['budget'] = pd.to_numeric(movies['budget'], errors='coerce')
    movies['revenue'] = pd.to_numeric(movies['revenue'], errors='coerce')
    movies['popularity'] = pd.to_numeric(movies['popularity'], errors='coerce')
    movies['vote_average'] = pd.to_numeric(movies['vote_average'], errors='coerce')
    movies['vote_count'] = pd.to_numeric(movies['vote_count'], errors='coerce')
    movies['runtime'] = pd.to_numeric(movies['runtime'], errors='coerce')
    movies.loc[movies['budget'] == 0, 'budget'] = np.nan
    movies.loc[movies['revenue'] == 0, 'revenue'] = np.nan
    movies.loc[(movies['runtime'] < 1) | (movies['runtime'] > 1000), 'runtime'] = np.nan
    movies['release_date'] = pd.to_datetime(movies['release_date'], errors='coerce')
    movies['release_year'] = movies['release_date'].dt.year
    movies['release_month'] = movies['release_date'].dt.month
    movies['release_decade'] = (movies['release_year'] // 10) * 10
    movies['genres_list'] = movies['genres'].apply(safe_parse_json)
    movies['production_companies_list'] = movies['production_companies'].apply(safe_parse_json)
    movies['production_countries_list'] = movies['production_countries'].apply(safe_parse_json)
    movies['spoken_languages_list'] = movies['spoken_languages'].apply(safe_parse_json)
    movies['belongs_to_collection_parsed'] = movies['belongs_to_collection'].apply(safe_parse_json)
    return movies


def run_chart(chart_id, data, output_dir):
    chart_fn = CHART_REGISTRY.get(chart_id)
    if chart_fn is None:
        print(f"  [WARN] Chart '{chart_id}' not found in registry, skipping")
        return {}
    return chart_fn(data, output_dir)


def build_search_index(movies, credits_df, keywords_df):
    search = {'movies': [], 'keywords': []}

    for _, row in movies.iterrows():
        title = str(row.get('title', '')).strip()
        if not title or title == 'nan':
            continue
        genres = []
        for g in row.get('genres_list', []):
            if isinstance(g, dict) and 'name' in g:
                genres.append(g['name'])
        movie_entry = {
            'id': int(row.get('id', 0)) if pd.notna(row.get('id')) else 0,
            'title': title,
            'original_title': str(row.get('original_title', '')).strip() if pd.notna(row.get('original_title')) else '',
            'vote_average': round(float(row['vote_average']), 1) if pd.notna(row.get('vote_average')) else None,
            'vote_count': int(row['vote_count']) if pd.notna(row.get('vote_count')) else None,
            'release_year': int(row['release_year']) if pd.notna(row.get('release_year')) else None,
            'release_date': str(row['release_date'].date()) if pd.notna(row.get('release_date')) else None,
            'runtime': int(round(float(row['runtime']))) if pd.notna(row.get('runtime')) else None,
            'budget': float(row['budget']) if pd.notna(row.get('budget')) else None,
            'revenue': float(row['revenue']) if pd.notna(row.get('revenue')) else None,
            'genres': genres,
            'original_language': str(row.get('original_language', '')) if pd.notna(row.get('original_language')) else '',
            'status': str(row.get('status', '')) if pd.notna(row.get('status')) else '',
            'popularity': round(float(row['popularity']), 2) if pd.notna(row.get('popularity')) else None,
            'overview': str(row.get('overview', ''))[:200] if pd.notna(row.get('overview')) else '',
        }
        if movie_entry['budget'] and movie_entry['revenue'] and movie_entry['budget'] > 0:
            movie_entry['roi'] = round((movie_entry['revenue'] - movie_entry['budget']) / movie_entry['budget'], 2)
            movie_entry['profit'] = movie_entry['revenue'] - movie_entry['budget']
        else:
            movie_entry['roi'] = None
            movie_entry['profit'] = None
        search['movies'].append(movie_entry)

    kw_counter = Counter()
    kw_movies = {}
    if keywords_df is not None:
        keywords_copy = keywords_df.copy()
        keywords_copy['keywords_list'] = keywords_copy['keywords'].apply(safe_parse_json)
        for _, row in keywords_copy.iterrows():
            for kw in row['keywords_list']:
                if isinstance(kw, dict) and 'name' in kw:
                    name = kw['name']
                    kw_counter[name] += 1
                    kw_movies.setdefault(name, []).append(int(row['id']))
    else:
        for _, row in movies.iterrows():
            for kw in row.get('genres_list', []):
                if isinstance(kw, dict) and 'name' in kw:
                    name = kw['name']
                    kw_counter[name] += 1
                    kw_movies.setdefault(name, []).append(int(row.get('id', 0)))

    movie_id_map = {}
    for m in search['movies']:
        movie_id_map[m['id']] = m

    for kw_name, count in kw_counter.most_common():
        mid_list = kw_movies.get(kw_name, [])
        related = []
        for mid in mid_list[:20]:
            if mid in movie_id_map:
                m = movie_id_map[mid]
                related.append({'id': m['id'], 'title': m['title'], 'vote_average': m['vote_average'], 'release_year': m['release_year']})
        search['keywords'].append({
            'name': kw_name,
            'count': count,
            'top_movies': sorted(related, key=lambda x: x['vote_average'] or 0, reverse=True)[:10],
        })

    return search


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze.py <dataset_dir> [output_dir]")
        sys.exit(1)

    data_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Analysis-Report')
    os.makedirs(output_dir, exist_ok=True)

    print(f"[1/4] Loading data from {data_dir}...")
    data = load_data(data_dir)

    if 'movies' not in data:
        print("ERROR: movies_metadata.csv not found!")
        sys.exit(1)

    print("[2/4] Preprocessing movies data...")
    movies = preprocess_movies(data['movies'])
    data['movies'] = movies

    total_charts = len(CHART_REGISTRY)
    print(f"[3/4] Running {total_charts} chart analyses...")

    reports = {}
    chart_actual_figures = {}
    for section, chart_ids in SECTION_CHARTS.items():
        section_label = SECTION_TITLES.get(section, section.replace('_', ' ').title())
        print(f"  Section: {section_label} ({len(chart_ids)} charts)")
        section_report = {}
        section_figures = []
        for chart_id in chart_ids:
            meta = CHART_METAS.get(chart_id, {})
            requires = meta.get('requires', ['movies'])
            data_available = all(data.get(r) is not None for r in requires if r != 'movies')
            if not data_available:
                print(f"    SKIP {chart_id} (missing data: {requires})")
                chart_actual_figures[chart_id] = []
                continue
            try:
                result = run_chart(chart_id, data, output_dir)
                if result:
                    for k, v in result.items():
                        if k != 'figures':
                            section_report[k] = v
                    section_figures.extend(result.get('figures', []))
                    chart_actual_figures[chart_id] = result.get('figures', [])
                else:
                    chart_actual_figures[chart_id] = []
            except Exception as e:
                print(f"    [ERROR] {chart_id}: {e}")
                chart_actual_figures[chart_id] = []
        section_report['figures'] = section_figures
        reports[section] = section_report

    chart_meta_output = {}
    for section, chart_ids in SECTION_CHARTS.items():
        section_charts = []
        for cid in chart_ids:
            if cid not in CHART_METAS:
                continue
            m = {k: v for k, v in CHART_METAS[cid].items() if k != 'requires'}
            actual = chart_actual_figures.get(cid)
            if actual is not None:
                m['figures'] = actual
            section_charts.append(m)
        chart_meta_output[section] = section_charts
    reports['_meta'] = {
        'sections': {
            section: {
                'title': SECTION_TITLES.get(section, section),
                'charts': chart_meta_output.get(section, []),
            }
            for section in SECTION_CHARTS
        }
    }

    print("[4/4] Saving summary data...")

    summary_path = os.path.join(output_dir, 'analysis_summary.json')
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(sanitize_for_json(reports), f, ensure_ascii=False, indent=2, allow_nan=False, default=safe_json_default)

    search_index = build_search_index(movies, data.get('credits'), data.get('keywords'))
    search_index_path = os.path.join(output_dir, 'search_index.json')
    with open(search_index_path, 'w', encoding='utf-8') as f:
        json.dump(sanitize_for_json(search_index), f, ensure_ascii=False, indent=2, allow_nan=False, default=safe_json_default)

    print(f"\nDone! Summary data saved to: {summary_path}")
    print(f"Figures saved to: {output_dir}")
    print(json.dumps({"summary_path": summary_path, "output_dir": output_dir, "search_index_path": search_index_path}))


if __name__ == '__main__':
    main()
