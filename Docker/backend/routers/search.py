import os
import json
from fastapi import APIRouter, Query

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/data")
REPORTS_DIR = os.path.join(DATA_DIR, "Analysis-Report")

_search_index_cache = None


def load_search_index():
    global _search_index_cache
    index_path = os.path.join(REPORTS_DIR, "search_index.json")
    if not os.path.exists(index_path):
        return None
    with open(index_path) as f:
        _search_index_cache = json.load(f)
    return _search_index_cache


def fuzzy_match(text: str | None, query: str) -> bool:
    if not text:
        return False
    t = text.lower()
    q = query.lower()
    if t.find(q) >= 0:
        return True
    idx = 0
    for ch in t:
        if idx < len(q) and ch == q[idx]:
            idx += 1
        if idx == len(q):
            return True
    return False


@router.get("")
async def search(q: str = Query("")):
    if not q or len(q.strip()) < 2:
        return {"movies": [], "keywords": []}

    index = load_search_index()
    if not index:
        return {"movies": [], "keywords": []}

    query = q.strip()
    matched_movies = []
    for m in index.get("movies", []):
        if fuzzy_match(m.get("title"), query) or fuzzy_match(m.get("original_title"), query):
            matched_movies.append(m)
        if len(matched_movies) >= 20:
            break
    matched_movies.sort(key=lambda x: (x.get("vote_count") or 0), reverse=True)

    matched_keywords = []
    for kw in index.get("keywords", []):
        if fuzzy_match(kw.get("name"), query):
            matched_keywords.append(kw)
        if len(matched_keywords) >= 10:
            break

    return {"movies": matched_movies, "keywords": matched_keywords}


@router.get("/movie/{movie_id}")
async def get_movie_detail(movie_id: int):
    index = load_search_index()
    if not index:
        return {"success": False, "error": "Search index not found"}
    for m in index.get("movies", []):
        if m.get("id") == movie_id:
            return {"success": True, "movie": m}
    return {"success": False, "error": "Movie not found"}


@router.get("/keyword/{keyword_name}")
async def get_keyword_detail(keyword_name: str):
    index = load_search_index()
    if not index:
        return {"success": False, "error": "Search index not found"}
    for kw in index.get("keywords", []):
        if kw.get("name") == keyword_name:
            return {"success": True, "keyword": kw}
    return {"success": False, "error": "Keyword not found"}
