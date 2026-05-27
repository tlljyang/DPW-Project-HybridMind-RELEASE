#!/usr/bin/env python3
import os
import sys
import json
import ast
import time
import threading
import pandas as pd
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

DB_CONFIG = {
    'host': 'xxx.xxx',
    'port': 123456,
    'user': '',
    'password': '',
    'database': 'dpw'
}

DATASET_DIR = '源数据库地址'
CHUNK_SIZE = 5000

lock = threading.Lock()
results = []

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def log_result(description, count, success=True, error=None):
    with lock:
        results.append((description, count, success, error))

# ==================== Part 1: Database Schema Creation ====================

def create_tables(conn):
    print("\n📋 [1/4] Creating database table structure...")
    cur = conn.cursor()
    
    tables = [
        """
        CREATE TABLE movies (
            id INTEGER PRIMARY KEY,
            adult BOOLEAN,
            belongs_to_collection JSONB,
            budget NUMERIC,
            genres JSONB,
            homepage TEXT,
            imdb_id TEXT,
            original_language TEXT,
            original_title TEXT,
            overview TEXT,
            popularity NUMERIC,
            poster_path TEXT,
            production_companies JSONB,
            production_countries JSONB,
            release_date DATE,
            revenue NUMERIC,
            runtime NUMERIC,
            spoken_languages JSONB,
            status TEXT,
            tagline TEXT,
            title TEXT,
            video BOOLEAN,
            vote_average NUMERIC,
            vote_count INTEGER
        )
        """,
        """
        CREATE TABLE credits (
            id INTEGER PRIMARY KEY,
            cast_data JSONB,
            crew_data JSONB
        )
        """,
        """
        CREATE TABLE keywords (
            id INTEGER PRIMARY KEY,
            keywords JSONB
        )
        """,
        """
        CREATE TABLE links (
            movie_id INTEGER PRIMARY KEY,
            imdb_id TEXT,
            tmdb_id INTEGER
        )
        """,
        """
        CREATE TABLE links_small (
            movie_id INTEGER PRIMARY KEY,
            imdb_id TEXT,
            tmdb_id INTEGER
        )
        """,
        """
        CREATE TABLE ratings (
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            movie_id INTEGER,
            rating NUMERIC,
            timestamp BIGINT
        )
        """,
        """
        CREATE TABLE ratings_small (
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            movie_id INTEGER,
            rating NUMERIC,
            timestamp BIGINT
        )
        """
    ]
    
    for i, table_sql in enumerate(tables, 1):
        cur.execute(table_sql)
        print(f"   ✅ Created table {i}/7...")
    
    conn.commit()
    cur.close()
    print("✅ All tables created!")

# ==================== Part 2: Data Import (Multithreaded) ====================

def safe_parse_json_like(value):
    if value is None or (isinstance(value, float) and str(value) == "nan"):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value or value.lower() in ["nan", "none", "null", "nil"]:
            return None
        try:
            parsed = ast.literal_eval(value)
            return json.dumps(parsed, ensure_ascii=False) if parsed else None
        except (ValueError, SyntaxError):
            return None
    return None

def import_movies():
    """Thread 1: Import movies_metadata.csv"""
    print("\n🎬 [Movies] Starting import of movies_metadata.csv...")
    conn = get_connection()
    
    filepath = os.path.join(DATASET_DIR, "movies_metadata.csv")
    df = pd.read_csv(filepath, low_memory=False)
    print(f"   📊 Read {len(df)} rows")
    
    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)
    df = df.drop_duplicates(subset=["id"], keep="first")
    
    # Boolean field handling
    df["adult"] = df["adult"].map({"False": False, "True": True, False: False, True: True})
    df["adult"] = df["adult"].where(df["adult"].isin([True, False]), None)
    df["video"] = df["video"].map({False: False, True: True, "False": False, "True": True})
    df["video"] = df["video"].where(df["video"].isin([True, False]), None)
    
    # Numeric field handling (keep raw values, process during cleaning phase)
    df["budget"] = pd.to_numeric(df["budget"], errors="coerce")
    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")
    df["popularity"] = pd.to_numeric(df["popularity"], errors="coerce")
    df["runtime"] = pd.to_numeric(df["runtime"], errors="coerce")
    df["vote_average"] = pd.to_numeric(df["vote_average"], errors="coerce")
    df["vote_count"] = pd.to_numeric(df["vote_count"], errors="coerce")
    
    # JSON field handling
    json_columns = ["belongs_to_collection", "genres", "production_companies", 
                   "production_countries", "spoken_languages"]
    for col in json_columns:
        df[col] = df[col].apply(safe_parse_json_like)
    
    cur = conn.cursor()
    cols = ["id", "adult", "belongs_to_collection", "budget", "genres", "homepage",
            "imdb_id", "original_language", "original_title", "overview", "popularity",
            "poster_path", "production_companies", "production_countries", "release_date",
            "revenue", "runtime", "spoken_languages", "status", "tagline", "title",
            "video", "vote_average", "vote_count"]
    
    insert_sql = sql.SQL("INSERT INTO movies ({}) VALUES %s ON CONFLICT (id) DO NOTHING").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in cols)
    )
    
    inserted = 0
    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start:start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            row_values = []
            for c in cols:
                v = row[c]
                if pd.isna(v):
                    row_values.append(None)
                elif c in json_columns:
                    row_values.append(v)
                else:
                    row_values.append(v)
            values.append(tuple(row_values))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"   ⏳ Imported {inserted}/{len(df)} rows...", end="\r")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ [Movies] Import complete: {inserted} records")
    log_result("[Import] Movies", inserted)

def import_credits():
    """Thread 2: Import credits.csv"""
    print("\n👥 [Credits] Starting import of credits.csv...")
    conn = get_connection()
    
    filepath = os.path.join(DATASET_DIR, "credits.csv")
    df = pd.read_csv(filepath, low_memory=False)
    print(f"   📊 Read {len(df)} rows")
    
    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)
    df = df.drop_duplicates(subset=["id"], keep="first")
    
    df["cast"] = df["cast"].apply(safe_parse_json_like)
    df["crew"] = df["crew"].apply(safe_parse_json_like)
    
    cur = conn.cursor()
    insert_sql = sql.SQL("INSERT INTO credits (id, cast_data, crew_data) VALUES %s ON CONFLICT (id) DO NOTHING")
    
    inserted = 0
    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start:start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            cast_val = row["cast"] if isinstance(row["cast"], str) else None
            crew_val = row["crew"] if isinstance(row["crew"], str) else None
            values.append((row["id"], cast_val, crew_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"   ⏳ Imported {inserted}/{len(df)} rows...", end="\r")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ [Credits] Import complete: {inserted} records")
    log_result("[Import] Credits", inserted)

def import_keywords():
    """Thread 3: Import keywords.csv"""
    print("\n🏷️ [Keywords] Starting import of keywords.csv...")
    conn = get_connection()
    
    filepath = os.path.join(DATASET_DIR, "keywords.csv")
    df = pd.read_csv(filepath, low_memory=False)
    print(f"   📊 Read {len(df)} rows")
    
    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)
    df = df.drop_duplicates(subset=["id"], keep="first")
    
    df["keywords"] = df["keywords"].apply(safe_parse_json_like)
    
    cur = conn.cursor()
    insert_sql = sql.SQL("INSERT INTO keywords (id, keywords) VALUES %s ON CONFLICT (id) DO NOTHING")
    
    inserted = 0
    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start:start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            kw_val = row["keywords"] if isinstance(row["keywords"], str) else None
            values.append((row["id"], kw_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"   ⏳ Imported {inserted}/{len(df)} rows...", end="\r")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ [Keywords] Import complete: {inserted} records")
    log_result("[Import] Keywords", inserted)

def import_links(filename, table_name):
    """Thread 4/5: Import links.csv or links_small.csv"""
    print(f"\n🔗 [{table_name}] Starting import of {filename}...")
    conn = get_connection()
    
    filepath = os.path.join(DATASET_DIR, filename)
    df = pd.read_csv(filepath, low_memory=False)
    print(f"   📊 Read {len(df)} rows")
    
    df["movieId"] = pd.to_numeric(df["movieId"], errors="coerce")
    df["imdbId"] = pd.to_numeric(df["imdbId"], errors="coerce")
    df["tmdbId"] = pd.to_numeric(df["tmdbId"], errors="coerce")
    df = df.dropna(subset=["movieId"])
    df["movieId"] = df["movieId"].astype(int)
    df = df.drop_duplicates(subset=["movieId"], keep="first")
    
    cur = conn.cursor()
    insert_sql = sql.SQL(
        f"INSERT INTO {table_name} (movie_id, imdb_id, tmdb_id) VALUES %s ON CONFLICT (movie_id) DO NOTHING"
    )
    
    inserted = 0
    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start:start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            imdb_val = str(int(row["imdbId"])) if pd.notna(row["imdbId"]) else None
            tmdb_val = int(row["tmdbId"]) if pd.notna(row["tmdbId"]) else None
            values.append((int(row["movieId"]), imdb_val, tmdb_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"   ⏳ Imported {inserted}/{len(df)} rows...", end="\r")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ [{table_name}] Import complete: {inserted} records")
    log_result(f"[Import] {table_name}", inserted)

def import_ratings_file(filename, table_name):
    """Thread 6/7: Import ratings.csv or ratings_small.csv"""
    print(f"\n⭐ [{table_name}] Starting import of {filename} (this may take a few minutes)...")
    conn = get_connection()
    
    filepath = os.path.join(DATASET_DIR, filename)
    cur = conn.cursor()
    
    insert_sql = sql.SQL(f"INSERT INTO {table_name} (user_id, movie_id, rating, timestamp) VALUES %s")
    
    inserted = 0
    for chunk in pd.read_csv(filepath, chunksize=CHUNK_SIZE):
        chunk["userId"] = pd.to_numeric(chunk["userId"], errors="coerce")
        chunk["movieId"] = pd.to_numeric(chunk["movieId"], errors="coerce")
        chunk["rating"] = pd.to_numeric(chunk["rating"], errors="coerce")
        chunk["timestamp"] = pd.to_numeric(chunk["timestamp"], errors="coerce")
        chunk = chunk.dropna(subset=["userId", "movieId", "rating", "timestamp"])
        
        values = [
            (int(row["userId"]), int(row["movieId"]), float(row["rating"]), int(row["timestamp"]))
            for _, row in chunk.iterrows()
        ]
        if values:
            execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        if inserted % 100000 == 0:
            print(f"   ⏳ Imported {inserted:,} rows...", end="\r")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ [{table_name}] Import complete: {inserted:,} records")
    log_result(f"[Import] {table_name}", inserted)

# ==================== Part 3: Data Cleaning (10 Threads) ====================

def clean_movies_table():
    """Thread 1-3: Clean movies table - handle special 0/null/[] values"""
    print("\n🧹 [Clean-Movies] Starting to clean movies table...")
    conn = get_connection()
    
    operations = [
        # Tier 2: Fake zero values → NULL (not deletion, mark as missing)
        ("UPDATE movies SET budget = NULL WHERE budget::text IN ('0', '0.0')", "budget zero→NULL"),
        ("UPDATE movies SET revenue = NULL WHERE revenue::text IN ('0', '0.0')", "revenue zero→NULL"),
        
        # Runtime outlier handling
        ("UPDATE movies SET runtime = NULL WHERE runtime IS NOT NULL AND (CAST(runtime AS NUMERIC) < 1 OR CAST(runtime AS NUMERIC) > 1000)", "runtime outlier→NULL"),
        
        # Tier 3: Empty value normalization (keep NULL, don't delete rows)
        ("UPDATE movies SET overview = NULL WHERE TRIM(COALESCE(overview::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "overview empty"),
        ("UPDATE movies SET homepage = NULL WHERE TRIM(COALESCE(homepage::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "homepage empty"),
        ("UPDATE movies SET tagline = NULL WHERE TRIM(COALESCE(tagline::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "tagline empty"),
        ("UPDATE movies SET original_language = NULL WHERE TRIM(COALESCE(original_language::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "original_language empty"),
        ("UPDATE movies SET imdb_id = NULL WHERE TRIM(COALESCE(imdb_id::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]', '0')", "imdb_id empty"),
        ("UPDATE movies SET poster_path = NULL WHERE TRIM(COALESCE(poster_path::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "poster_path empty"),
        ("UPDATE movies SET status = NULL WHERE TRIM(COALESCE(status::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '[]')", "status empty"),
        
        # Boolean field cleanup
        ("UPDATE movies SET adult = NULL WHERE adult IS NOT NULL AND adult::text NOT IN ('true', 'false', 't', 'f')", "adult boolean anomaly"),
        ("UPDATE movies SET video = NULL WHERE video IS NOT NULL AND video::text NOT IN ('true', 'false', 't', 'f')", "video boolean anomaly"),
        
        # Date format normalization
        ("UPDATE movies SET release_date = TO_DATE(SUBSTRING(release_date::text, 1, 10), 'YYYY-MM-DD') WHERE release_date IS NOT NULL AND LENGTH(release_date::text) > 10", "release_date format"),
    ]
    
    total_updated = 0
    for sql, desc in operations:
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                count = cursor.rowcount
                conn.commit()
                if count > 0:
                    print(f"   ✅ {desc}: {count:,} records")
                    total_updated += count
                else:
                    print(f"   ℹ️  {desc}: no update needed")
        except Exception as e:
            print(f"   ❌ {desc}: error - {e}")
    
    conn.close()
    print(f"✅ [Clean-Movies] Done! Updated {total_updated:,} records total")
    log_result("[Clean] Movies", total_updated)

def clean_credits_table():
    """Thread 4: Clean credits table - preserve [] values, only handle true nulls"""
    print("\n🧹 [Clean-Credits] Starting to clean credits table...")
    conn = get_connection()
    
    operations = [
        # [] is a valid value, don't delete! Only convert true nulls to []
        ("UPDATE credits SET cast_data = '[]'::jsonb WHERE cast_data IS NULL OR cast_data::text IN ('', 'null', 'NULL', '{}')", "cast_data null→[]"),
        ("UPDATE credits SET crew_data = '[]'::jsonb WHERE crew_data IS NULL OR crew_data::text IN ('', 'null', 'NULL', '{}')", "crew_data null→[]"),
    ]
    
    total_updated = 0
    for sql, desc in operations:
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                count = cursor.rowcount
                conn.commit()
                print(f"   ✅ {desc}: {count:,} records")
                total_updated += count
        except Exception as e:
            print(f"   ❌ {desc}: error - {e}")
    
    conn.close()
    print(f"✅ [Clean-Credits] Done! Updated {total_updated:,} records total")
    log_result("[Clean] Credits", total_updated)

def clean_keywords_table():
    """Thread 5: Clean keywords table"""
    print("\n🧹 [Clean-Keywords] Starting to clean keywords table...")
    conn = get_connection()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE keywords SET keywords = '[]'::jsonb WHERE keywords IS NULL OR keywords::text IN ('', 'null', 'NULL', '{}')")
            count = cursor.rowcount
            conn.commit()
            print(f"   ✅ keywords null→[]: {count:,} records")
    except Exception as e:
        print(f"   ❌ error: {e}")
    
    conn.close()
    log_result("[Clean] Keywords", count if 'count' in dir() else 0)

def clean_links_tables():
    """Thread 6-7: Clean links and links_small tables"""
    print("\n🧹 [Clean-Links] Starting to clean links tables...")
    conn = get_connection()
    
    operations = [
        ("UPDATE links SET imdb_id = NULL WHERE TRIM(COALESCE(imdb_id::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '0')", "links imdb_id"),
        ("UPDATE links SET tmdb_id = NULL WHERE tmdb_id = 0 OR tmdb_id IS NULL", "links tmdb_id"),
        ("UPDATE links_small SET imdb_id = NULL WHERE TRIM(COALESCE(imdb_id::text, '')) IN ('', 'nan', 'None', 'null', 'NIL', 'nil', '0')", "links_small imdb_id"),
        ("UPDATE links_small SET tmdb_id = NULL WHERE tmdb_id = 0 OR tmdb_id IS NULL", "links_small tmdb_id"),
    ]
    
    total_updated = 0
    for sql, desc in operations:
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                count = cursor.rowcount
                conn.commit()
                if count > 0:
                    print(f"   ✅ {desc}: {count:,} records")
                    total_updated += count
        except Exception as e:
            print(f"   ❌ {desc}: error - {e}")
    
    conn.close()
    print(f"✅ [Clean-Links] Done! Updated {total_updated:,} records total")
    log_result("[Clean] Links", total_updated)

def clean_ratings_invalid():
    """Thread 8: Delete invalid ratings from ratings"""
    print("\n🧹 [Clean-Ratings] Deleting invalid ratings (<0.5 or >5.0)...")
    conn = get_connection()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM ratings WHERE rating < 0.5 OR rating > 5.0")
            count = cursor.rowcount
            conn.commit()
            print(f"   ✅ Deleted invalid ratings: {count:,} records")
    except Exception as e:
        print(f"   ❌ error: {e}")
        count = 0
    
    conn.close()
    log_result("[Clean] Ratings-Invalid", count)

def clean_ratings_duplicates():
    """Thread 9: Delete duplicate ratings"""
    print("\n🧹 [Clean-Ratings] Deleting duplicate ratings...")
    conn = get_connection()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                DELETE FROM ratings a 
                USING ratings b 
                WHERE a.movie_id = b.movie_id 
                AND a.user_id = b.user_id 
                AND a.ctid > b.ctid
            """)
            count = cursor.rowcount
            conn.commit()
            print(f"   ✅ Deleted duplicate ratings: {count:,} records")
    except Exception as e:
        print(f"   ❌ error: {e}")
        count = 0
    
    conn.close()
    log_result("[Clean] Ratings-Duplicates", count)

def create_indexes():
    """Thread 10: Create indexes"""
    print("\n🔍 [Indexes] Creating database indexes...")
    conn = get_connection()
    conn.autocommit = True
    cur = conn.cursor()
    
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_movies_release_date ON movies (release_date)",
        "CREATE INDEX IF NOT EXISTS idx_movies_original_language ON movies (original_language)",
        "CREATE INDEX IF NOT EXISTS idx_movies_status ON movies (status)",
        "CREATE INDEX IF NOT EXISTS idx_movies_title ON movies (title)",
        "CREATE INDEX IF NOT EXISTS idx_ratings_user_id ON ratings (user_id)",
        "CREATE INDEX IF NOT EXISTS idx_ratings_movie_id ON ratings (movie_id)",
        "CREATE INDEX IF NOT EXISTS idx_ratings_small_user_id ON ratings_small (user_id)",
        "CREATE INDEX IF NOT EXISTS idx_ratings_small_movie_id ON ratings_small (movie_id)",
        "CREATE INDEX IF NOT EXISTS idx_links_tmdb_id ON links (tmdb_id)",
        "CREATE INDEX IF NOT EXISTS idx_links_small_tmdb_id ON links_small (tmdb_id)",
        "CREATE INDEX IF NOT EXISTS idx_credits_id ON credits (id)",
        "CREATE INDEX IF NOT EXISTS idx_keywords_id ON keywords (id)",
    ]
    
    for i, idx_sql in enumerate(indexes, 1):
        try:
            cur.execute(idx_sql)
            print(f"   ✅ Created index {i}/{len(indexes)}")
        except Exception as e:
            print(f"   ❌ Index {i} error: {e}")
    
    conn.autocommit = False
    cur.close()
    conn.close()
    print("✅ [Indexes] Index creation complete!")
    log_result("[Indexes] Created", len(indexes))

# ==================== Part 4: Verification ====================

def verify_cleaning():
    print("\n" + "=" * 80)
    print("✅ Verify cleaning results")
    print("=" * 80)
    
    conn = get_connection()
    verifications = [
        ("SELECT COUNT(*) FROM movies WHERE budget::text = '0'", "Movies budget=0 residual"),
        ("SELECT COUNT(*) FROM movies WHERE revenue::text = '0'", "Movies revenue=0 residual"),
        ("SELECT COUNT(*) FROM movies WHERE runtime::text IN ('0', '0.0')", "Movies runtime=0 residual"),
        ("SELECT COUNT(*) FROM movies WHERE overview::text IN ('nan', 'None', 'null')", "Movies empty value residual"),
        ("SELECT COUNT(*) FROM credits WHERE cast_data::text IN ('null', 'NULL', '')", "Credits JSON residual"),
        ("SELECT COUNT(*) FROM keywords WHERE keywords::text IN ('null', 'NULL', '')", "Keywords JSON residual"),
        ("SELECT COUNT(*) FROM ratings WHERE rating < 0.5 OR rating > 5.0", "Ratings invalid rating residual"),
    ]
    
    all_clean = True
    for sql, desc in verifications:
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                count = cursor.fetchone()[0]
                status = "✅" if count == 0 else "⚠️"
                if count > 0:
                    all_clean = False
                print(f"   {status} {desc}: {count:,} records")
        except Exception as e:
            print(f"   ❌ {desc}: query error - {e}")
    
    conn.close()
    
    if all_clean:
        print("\n🎉 All data has been cleaned!")
    else:
        print("\n⚠️ Some data may need further inspection")

# ==================== Main Program ====================

def main():
    start_time = datetime.now()
    
    print("=" * 80)
    print("#          🚀 Database Rebuild & Clean Tool v5.0 (10-Thread Parallel Edition)           #")
    print("=" * 80)
    print(f"# ⏰ Start time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"# 🧵 Max threads: 10")
    print(f"# 👤 User: postgres (superuser)")
    print("=" * 80)
    
    # Step 1: Create table structure (must be single-threaded)
    conn = get_connection()
    create_tables(conn)
    conn.close()
    
    # Step 2: Multithreaded parallel data import
    print("\n" + "=" * 80)
    print("# 📥 Step 2: Multithreaded parallel data import (7 files imported concurrently)")
    print("=" * 80)
    
    with ThreadPoolExecutor(max_workers=7) as executor:
        futures = {
            executor.submit(import_movies): "Movies",
            executor.submit(import_credits): "Credits",
            executor.submit(import_keywords): "Keywords",
            executor.submit(import_links, "links.csv", "links"): "Links",
            executor.submit(import_links, "links_small.csv", "links_small"): "Links_Small",
            executor.submit(import_ratings_file, "ratings_small.csv", "ratings_small"): "Ratings_Small",
            executor.submit(import_ratings_file, "ratings.csv", "ratings"): "Ratings",
        }
        
        for future in as_completed(futures):
            name = futures[future]
            try:
                future.result()
            except Exception as e:
                print(f"❌ {name} import failed: {e}")
    
    # Step 3: 10-thread parallel cleaning
    print("\n" + "=" * 80)
    print("# 🧹 Step 3: 10-Thread Parallel Data Cleaning")
    print("=" * 80)
    
    cleaning_tasks = [
        clean_movies_table,
        clean_credits_table,
        clean_keywords_table,
        clean_links_tables,
        clean_ratings_invalid,
        clean_ratings_duplicates,
        create_indexes,
    ]
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(task) for task in cleaning_tasks]
        
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"❌ Cleaning task error: {e}")
    
    # Step 4: Verify
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    # Print statistics report
    print("\n" + "=" * 80)
    print("# 📊 Operation Statistics Report")
    print("=" * 80)
    
    total_imported = sum(count for desc, count, success, _ in results if "[Import]" in desc and success)
    total_cleaned = sum(count for desc, count, success, _ in results if "[Clean]" in desc and success)
    
    print(f"# 📥 Total imported records: {total_imported:,}")
    print(f"# 🧹 Total cleaned records: {total_cleaned:,}")
    print(f"# ⏱️ Total time: {duration:.2f} seconds ({duration/60:.1f} minutes)")
    print(f"# ⏰ Completion time: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Verify cleaning results
    verify_cleaning()
    
    print("\n" + "=" * 80)
    print("# 🎉 All done! Database has been rebuilt and cleaned!")
    print("=" * 80)

if __name__ == "__main__":
    main()
