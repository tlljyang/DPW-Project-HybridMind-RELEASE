import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import analysis, report, search, ml, ai_summary

app = FastAPI(title="HybridMind API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.environ.get("DATA_DIR", "/data")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")

os.makedirs(REPORTS_DIR, exist_ok=True)

app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])
app.include_router(report.router, prefix="/api/report", tags=["report"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(ml.router, prefix="/api/ml", tags=["ml"])
app.include_router(ai_summary.router, prefix="/api/ai-summary", tags=["ai-summary"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
