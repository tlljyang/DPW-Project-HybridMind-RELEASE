#!/usr/bin/env python3
import os
import sys
import json
import ast
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values

DB_HOST = "xxx.xxx"
DB_PORT = 123456
DB_USER = "postgres"
DB_PASSWORD = "postgres"
INITIAL_DB = "postgres"
TARGET_DB = "dpw"

DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Dataset-Origin")

CHUNK_SIZE = 5000


def create_database():
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, dbname=INITIAL_DB
    )
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TARGET_DB,))
    if cur.fetchone():
        print(f"Database '{TARGET_DB}' already exists, dropping and recreating...")
        cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(TARGET_DB)))
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TARGET_DB)))
    print(f"Database '{TARGET_DB}' created successfully.")
    cur.close()
    conn.close()


def get_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, dbname=TARGET_DB
    )


def create_tables(conn):
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS movies (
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
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS credits (
            id INTEGER PRIMARY KEY,
            cast_data JSONB,
            crew_data JSONB
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS keywords (
            id INTEGER PRIMARY KEY,
            keywords JSONB
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS links (
            movie_id INTEGER PRIMARY KEY,
            imdb_id TEXT,
            tmdb_id INTEGER
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS links_small (
            movie_id INTEGER PRIMARY KEY,
            imdb_id TEXT,
            tmdb_id INTEGER
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            movie_id INTEGER,
            rating NUMERIC,
            timestamp BIGINT
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings_small (
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            movie_id INTEGER,
            rating NUMERIC,
            timestamp BIGINT
        );
    """)

    conn.commit()
    cur.close()
    print("All tables created successfully.")


def safe_parse_json_like(value):
    if value is None or (isinstance(value, float) and str(value) == "nan"):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value or value.lower() == "nan":
            return None
        try:
            parsed = ast.literal_eval(value)
            return json.dumps(parsed, ensure_ascii=False)
        except (ValueError, SyntaxError):
            return None
    return None


def import_movies_metadata(conn):
    import pandas as pd

    filepath = os.path.join(DATASET_DIR, "movies_metadata.csv")
    print(f"Importing movies_metadata.csv ...")

    df = pd.read_csv(filepath, low_memory=False)
    print(f"  Read {len(df)} rows from CSV")

    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)

    df = df.drop_duplicates(subset=["id"], keep="first")

    df["adult"] = df["adult"].map({"False": False, "True": True, False: False, True: True})
    df["adult"] = df["adult"].where(df["adult"].isin([True, False]), None)

    df["video"] = df["video"].map({False: False, True: True, "False": False, "True": True})
    df["video"] = df["video"].where(df["video"].isin([True, False]), None)

    df["budget"] = pd.to_numeric(df["budget"], errors="coerce")

    df["popularity"] = pd.to_numeric(df["popularity"], errors="coerce")

    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")

    df["runtime"] = pd.to_numeric(df["runtime"], errors="coerce")

    df["vote_average"] = pd.to_numeric(df["vote_average"], errors="coerce")

    df["vote_count"] = pd.to_numeric(df["vote_count"], errors="coerce")

    json_columns = [
        "belongs_to_collection",
        "genres",
        "production_companies",
        "production_countries",
        "spoken_languages",
    ]
    for col in json_columns:
        df[col] = df[col].apply(safe_parse_json_like)

    cur = conn.cursor()
    inserted = 0

    cols = [
        "id", "adult", "belongs_to_collection", "budget", "genres", "homepage",
        "imdb_id", "original_language", "original_title", "overview", "popularity",
        "poster_path", "production_companies", "production_countries", "release_date",
        "revenue", "runtime", "spoken_languages", "status", "tagline", "title",
        "video", "vote_average", "vote_count",
    ]

    insert_sql = sql.SQL("INSERT INTO movies ({}) VALUES %s ON CONFLICT (id) DO NOTHING").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in cols)
    )

    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start : start + CHUNK_SIZE]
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
        print(f"  Inserted {inserted}/{len(df)} rows...", end="\r")

    conn.commit()
    cur.close()
    print(f"\n  movies_metadata: {inserted} rows imported.")


def import_credits(conn):
    import pandas as pd

    filepath = os.path.join(DATASET_DIR, "credits.csv")
    print(f"Importing credits.csv ...")

    df = pd.read_csv(filepath, low_memory=False)
    print(f"  Read {len(df)} rows from CSV")

    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)
    df = df.drop_duplicates(subset=["id"], keep="first")

    df["cast"] = df["cast"].apply(safe_parse_json_like)
    df["crew"] = df["crew"].apply(safe_parse_json_like)

    cur = conn.cursor()
    inserted = 0

    insert_sql = sql.SQL(
        "INSERT INTO credits (id, cast_data, crew_data) VALUES %s ON CONFLICT (id) DO NOTHING"
    )

    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start : start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            cast_val = row["cast"]
            crew_val = row["crew"]
            if pd.isna(cast_val) if not isinstance(cast_val, str) else False:
                cast_val = None
            if pd.isna(crew_val) if not isinstance(crew_val, str) else False:
                crew_val = None
            values.append((row["id"], cast_val, crew_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"  Inserted {inserted}/{len(df)} rows...", end="\r")

    conn.commit()
    cur.close()
    print(f"\n  credits: {inserted} rows imported.")


def import_keywords(conn):
    import pandas as pd

    filepath = os.path.join(DATASET_DIR, "keywords.csv")
    print(f"Importing keywords.csv ...")

    df = pd.read_csv(filepath, low_memory=False)
    print(f"  Read {len(df)} rows from CSV")

    df["id"] = pd.to_numeric(df["id"], errors="coerce")
    df = df.dropna(subset=["id"])
    df["id"] = df["id"].astype(int)
    df = df.drop_duplicates(subset=["id"], keep="first")

    df["keywords"] = df["keywords"].apply(safe_parse_json_like)

    cur = conn.cursor()
    inserted = 0

    insert_sql = sql.SQL(
        "INSERT INTO keywords (id, keywords) VALUES %s ON CONFLICT (id) DO NOTHING"
    )

    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start : start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            kw_val = row["keywords"]
            if pd.isna(kw_val) if not isinstance(kw_val, str) else False:
                kw_val = None
            values.append((row["id"], kw_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"  Inserted {inserted}/{len(df)} rows...", end="\r")

    conn.commit()
    cur.close()
    print(f"\n  keywords: {inserted} rows imported.")


def import_links(conn, filename, table_name):
    import pandas as pd

    filepath = os.path.join(DATASET_DIR, filename)
    print(f"Importing {filename} ...")

    df = pd.read_csv(filepath, low_memory=False)
    print(f"  Read {len(df)} rows from CSV")

    df["movieId"] = pd.to_numeric(df["movieId"], errors="coerce")
    df["imdbId"] = pd.to_numeric(df["imdbId"], errors="coerce")
    df["tmdbId"] = pd.to_numeric(df["tmdbId"], errors="coerce")
    df = df.dropna(subset=["movieId"])
    df["movieId"] = df["movieId"].astype(int)
    df = df.drop_duplicates(subset=["movieId"], keep="first")

    cur = conn.cursor()
    inserted = 0

    insert_sql = sql.SQL(
        "INSERT INTO {} (movie_id, imdb_id, tmdb_id) VALUES %s ON CONFLICT (movie_id) DO NOTHING"
    ).format(sql.Identifier(table_name))

    for start in range(0, len(df), CHUNK_SIZE):
        chunk = df.iloc[start : start + CHUNK_SIZE]
        values = []
        for _, row in chunk.iterrows():
            imdb_val = str(int(row["imdbId"])) if pd.notna(row["imdbId"]) else None
            tmdb_val = int(row["tmdbId"]) if pd.notna(row["tmdbId"]) else None
            values.append((int(row["movieId"]), imdb_val, tmdb_val))
        execute_values(cur, insert_sql, values, page_size=CHUNK_SIZE)
        inserted += len(values)
        print(f"  Inserted {inserted}/{len(df)} rows...", end="\r")

    conn.commit()
    cur.close()
    print(f"\n  {filename}: {inserted} rows imported.")


def import_ratings(conn, filename, table_name):
    import pandas as pd

    filepath = os.path.join(DATASET_DIR, filename)
    print(f"Importing {filename} ...")

    cur = conn.cursor()
    inserted = 0

    insert_sql = sql.SQL(
        "INSERT INTO {} (user_id, movie_id, rating, timestamp) VALUES %s"
    ).format(sql.Identifier(table_name))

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
        print(f"  Inserted {inserted} rows...", end="\r")

    conn.commit()
    cur.close()
    print(f"\n  {filename}: {inserted} rows imported.")


def create_indexes(conn):
    conn.autocommit = True
    cur = conn.cursor()

    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_movies_release_date ON movies (release_date);",
        "CREATE INDEX IF NOT EXISTS idx_movies_original_language ON movies (original_language);",
        "CREATE INDEX IF NOT EXISTS idx_movies_status ON movies (status);",
        "CREATE INDEX IF NOT EXISTS idx_movies_title ON movies (title);",
        "CREATE INDEX IF NOT EXISTS idx_ratings_user_id ON ratings (user_id);",
        "CREATE INDEX IF NOT EXISTS idx_ratings_movie_id ON ratings (movie_id);",
        "CREATE INDEX IF NOT EXISTS idx_ratings_small_user_id ON ratings_small (user_id);",
        "CREATE INDEX IF NOT EXISTS idx_ratings_small_movie_id ON ratings_small (movie_id);",
        "CREATE INDEX IF NOT EXISTS idx_links_tmdb_id ON links (tmdb_id);",
        "CREATE INDEX IF NOT EXISTS idx_links_small_tmdb_id ON links_small (tmdb_id);",
        "CREATE INDEX IF NOT EXISTS idx_credits_id ON credits (id);",
        "CREATE INDEX IF NOT EXISTS idx_keywords_id ON keywords (id);",
    ]

    for i, idx_sql in enumerate(indexes, 1):
        print(f"  Creating index {i}/{len(indexes)}: {idx_sql[:70]}...")
        cur.execute(idx_sql)
        print(f"  Done!")

    conn.autocommit = False
    cur.close()
    print("Indexes created successfully.")


def main():

    print("\n[1/9] Creating database...")
    create_database()

    print("\n[2/9] Connecting to database and creating tables...")
    conn = get_connection()
    create_tables(conn)

    print("\n[3/9] Importing movies_metadata.csv...")
    import_movies_metadata(conn)

    print("\n[4/9] Importing credits.csv...")
    import_credits(conn)

    print("\n[5/9] Importing keywords.csv...")
    import_keywords(conn)

    print("\n[6/9] Importing links.csv...")
    import_links(conn, "links.csv", "links")

    print("\n[7/9] Importing links_small.csv...")
    import_links(conn, "links_small.csv", "links_small")

    print("\n[8/9] Importing ratings (this may take a while for the full dataset)...")
    import_ratings(conn, "ratings_small.csv", "ratings_small")
    import_ratings(conn, "ratings.csv", "ratings")

    print("\n[9/9] Creating indexes...")
    create_indexes(conn)

    conn.close()

    print("\n" + "=" * 60)
    print("All datasets imported successfully!")
    print(f"Database: {TARGET_DB} on {DB_HOST}:{DB_PORT}")
    print("=" * 60)


if __name__ == "__main__":
    main()