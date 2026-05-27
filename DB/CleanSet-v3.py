#!/usr/bin/env python3
import os
import sys
import ast
import json
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUT = os.path.join(BASE_DIR, 'Dataset')
DEFAULT_OUTPUT = os.path.join(BASE_DIR, 'Dataset-Modified')


def safe_parse_json_like(value):
    if value is None or (isinstance(value, float) and str(value) == 'nan'):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value or value.lower() in ['nan', 'none', 'null', 'nil']:
            return None
        try:
            parsed = ast.literal_eval(value)
            return json.dumps(parsed, ensure_ascii=False) if parsed else None
        except (ValueError, SyntaxError):
            return None
    return None


def is_empty_str(value):
    if pd.isna(value):
        return True
    s = str(value).strip()
    return s == '' or s.lower() in ['nan', 'none', 'null', 'nil', '[]']


def clean_movies(input_dir, output_dir):
    print('\n🎬 [Movies] Cleaning movies_metadata.csv ...')
    filepath = os.path.join(input_dir, 'movies_metadata.csv')
    df = pd.read_csv(filepath, low_memory=False)
    print(f'   Read {len(df)} rows')
    total_fixes = 0

    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df = df.dropna(subset=['id'])
    df['id'] = df['id'].astype(int)
    df = df.drop_duplicates(subset=['id'], keep='first')

    budget_zero = (df['budget'].astype(str).isin(['0', '0.0']))
    df.loc[budget_zero, 'budget'] = np.nan
    total_fixes += int(budget_zero.sum())

    revenue_zero = (df['revenue'].astype(str).isin(['0', '0.0']))
    df.loc[revenue_zero, 'revenue'] = np.nan
    total_fixes += int(revenue_zero.sum())

    df['budget'] = pd.to_numeric(df['budget'], errors='coerce')
    df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
    df['runtime'] = pd.to_numeric(df['runtime'], errors='coerce')
    df['popularity'] = pd.to_numeric(df['popularity'], errors='coerce')
    df['vote_average'] = pd.to_numeric(df['vote_average'], errors='coerce')
    df['vote_count'] = pd.to_numeric(df['vote_count'], errors='coerce')

    runtime_outlier = df['runtime'].notna() & ((df['runtime'] < 1) | (df['runtime'] > 1000))
    df.loc[runtime_outlier, 'runtime'] = np.nan
    total_fixes += int(runtime_outlier.sum())

    text_cols = ['homepage', 'tagline', 'overview', 'poster_path', 'status',
                 'original_language', 'imdb_id']
    for col in text_cols:
        mask = df[col].apply(is_empty_str)
        if col == 'imdb_id':
            mask = mask | (df[col].astype(str).str.strip() == '0')
        total_fixes += int(mask.sum())
        df.loc[mask, col] = np.nan

    df['adult'] = df['adult'].map({'False': False, 'True': True, False: False, True: True})
    df.loc[~df['adult'].isin([True, False]) & df['adult'].notna(), 'adult'] = np.nan

    df['video'] = df['video'].map({'False': False, 'True': True, False: False, True: True})
    video_anomaly = df['video'].notna() & ~df['video'].isin([True, False])
    total_fixes += int(video_anomaly.sum())
    df.loc[video_anomaly, 'video'] = np.nan

    df['release_date'] = df['release_date'].astype(str).str.slice(0, 10)

    json_cols = ['belongs_to_collection', 'genres', 'production_companies',
                 'production_countries', 'spoken_languages']
    for col in json_cols:
        df[col] = df[col].apply(safe_parse_json_like)

    out_path = os.path.join(output_dir, 'movies_metadata.csv')
    df.to_csv(out_path, index=False)
    print(f'   ✅ Saved {len(df)} rows, {total_fixes:,} fixes → {out_path}')
    return len(df), total_fixes


def clean_credits(input_dir, output_dir):
    print('\n👥 [Credits] Cleaning credits.csv ...')
    filepath = os.path.join(input_dir, 'credits.csv')
    df = pd.read_csv(filepath, low_memory=False)
    print(f'   Read {len(df)} rows')
    total_fixes = 0

    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df = df.dropna(subset=['id'])
    df['id'] = df['id'].astype(int)
    df = df.drop_duplicates(subset=['id'], keep='first')

    for col in ['cast', 'crew']:
        df[col] = df[col].apply(safe_parse_json_like)
        mask = df[col].isna() | df[col].apply(lambda v: isinstance(v, str) and v.strip() in ['', '{}', 'null'])
        df.loc[mask, col] = '[]'
        total_fixes += int(mask.sum())

    out_path = os.path.join(output_dir, 'credits.csv')
    df.to_csv(out_path, index=False)
    print(f'   ✅ Saved {len(df)} rows, {total_fixes:,} fixes → {out_path}')
    return len(df), total_fixes


def clean_keywords(input_dir, output_dir):
    print('\n🏷️ [Keywords] Cleaning keywords.csv ...')
    filepath = os.path.join(input_dir, 'keywords.csv')
    df = pd.read_csv(filepath, low_memory=False)
    print(f'   Read {len(df)} rows')
    total_fixes = 0

    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df = df.dropna(subset=['id'])
    df['id'] = df['id'].astype(int)
    df = df.drop_duplicates(subset=['id'], keep='first')

    df['keywords'] = df['keywords'].apply(safe_parse_json_like)
    mask = df['keywords'].isna() | df['keywords'].apply(lambda v: isinstance(v, str) and v.strip() in ['', '{}', 'null'])
    df.loc[mask, 'keywords'] = '[]'
    total_fixes += int(mask.sum())

    out_path = os.path.join(output_dir, 'keywords.csv')
    df.to_csv(out_path, index=False)
    print(f'   ✅ Saved {len(df)} rows, {total_fixes:,} fixes → {out_path}')
    return len(df), total_fixes


def clean_links(input_dir, output_dir):
    print('\n🔗 [Links] Cleaning links.csv & links_small.csv ...')
    total_rows = 0
    total_fixes = 0

    for filename in ['links.csv', 'links_small.csv']:
        filepath = os.path.join(input_dir, filename)
        if not os.path.exists(filepath):
            print(f'   ⚠️ {filename} not found, skipping')
            continue
        df = pd.read_csv(filepath, low_memory=False)
        print(f'   {filename}: Read {len(df)} rows')
        fixes = 0

        df['movieId'] = pd.to_numeric(df['movieId'], errors='coerce')
        df = df.dropna(subset=['movieId'])
        df['movieId'] = df['movieId'].astype(int)
        df = df.drop_duplicates(subset=['movieId'], keep='first')

        if 'imdbId' in df.columns:
            df['imdbId'] = pd.to_numeric(df['imdbId'], errors='coerce')

        if 'tmdbId' in df.columns:
            df['tmdbId'] = pd.to_numeric(df['tmdbId'], errors='coerce')
            mask = (df['tmdbId'] == 0) | df['tmdbId'].isna()
            fixes += int(mask.sum())
            df.loc[mask, 'tmdbId'] = np.nan

        out_path = os.path.join(output_dir, filename)
        df.to_csv(out_path, index=False)
        total_rows += len(df)
        total_fixes += fixes
        print(f'   ✅ {filename}: Saved {len(df)} rows, {fixes:,} fixes')

    return total_rows, total_fixes


def clean_ratings(input_dir, output_dir):
    print('\n⭐ [Ratings] Cleaning ratings.csv & ratings_small.csv ...')
    total_rows = 0
    total_fixes = 0

    for filename in ['ratings.csv', 'ratings_small.csv']:
        filepath = os.path.join(input_dir, filename)
        if not os.path.exists(filepath):
            print(f'   ⚠️ {filename} not found, skipping')
            continue
        print(f'   {filename}: Reading (may be large) ...')

        out_path = os.path.join(output_dir, filename)
        first_chunk = True
        file_fixes = 0
        file_rows = 0

        for chunk in pd.read_csv(filepath, chunksize=50000):
            chunk['userId'] = pd.to_numeric(chunk['userId'], errors='coerce')
            chunk['movieId'] = pd.to_numeric(chunk['movieId'], errors='coerce')
            chunk['rating'] = pd.to_numeric(chunk['rating'], errors='coerce')
            if 'timestamp' in chunk.columns:
                chunk['timestamp'] = pd.to_numeric(chunk['timestamp'], errors='coerce')
            chunk = chunk.dropna(subset=['userId', 'movieId', 'rating'])

            invalid = (chunk['rating'] < 0.5) | (chunk['rating'] > 5.0)
            file_fixes += int(invalid.sum())
            chunk = chunk[~invalid]

            chunk = chunk.drop_duplicates(subset=['userId', 'movieId'], keep='first')

            chunk.to_csv(out_path, mode='w' if first_chunk else 'a',
                         header=first_chunk, index=False)
            first_chunk = False
            file_rows += len(chunk)
            if file_rows % 500000 == 0:
                print(f'   ⏳ {filename}: {file_rows:,} rows processed ...', end='\r')

        total_rows += file_rows
        total_fixes += file_fixes
        print(f'   ✅ {filename}: Saved {file_rows:,} rows, {file_fixes:,} fixes')

    return total_rows, total_fixes


def main():
    input_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT
    output_dir = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT

    print('=' * 70)
    print('  🧹 Dataset Cleaner — Generate Dataset-Modified/ from raw CSVs')
    print('=' * 70)
    print(f'  Input:  {input_dir}')
    print(f'  Output: {output_dir}')
    print(f'  Time:   {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('=' * 70)

    if not os.path.isdir(input_dir):
        print(f'\n❌ Input directory not found: {input_dir}')
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    start = time.time()

    tasks = [
        ('Movies', clean_movies, (input_dir, output_dir)),
        ('Credits', clean_credits, (input_dir, output_dir)),
        ('Keywords', clean_keywords, (input_dir, output_dir)),
        ('Links', clean_links, (input_dir, output_dir)),
    ]

    total_rows = 0
    total_fixes = 0

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(fn, *args): name for name, fn, args in tasks}
        for future in as_completed(futures):
            name = futures[future]
            try:
                rows, fixes = future.result()
                total_rows += rows
                total_fixes += fixes
            except Exception as e:
                print(f'❌ {name} failed: {e}')

    rows_r, fixes_r = clean_ratings(input_dir, output_dir)
    total_rows += rows_r
    total_fixes += fixes_r

    elapsed = time.time() - start

    print('\n' + '=' * 70)
    print(f'  ✅ Done! {total_rows:,} rows, {total_fixes:,} total fixes')
    print(f'  ⏱️  {elapsed:.1f}s ({elapsed / 60:.1f} min)')
    print(f'  📂 Output: {output_dir}')
    print('=' * 70)


if __name__ == '__main__':
    main()
