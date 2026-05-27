import os
import json
from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/data")
REPORTS_DIR = os.path.join(DATA_DIR, "Analysis-Report")


@router.get("")
async def get_report():
    summary_path = os.path.join(REPORTS_DIR, "analysis_summary.json")
    if not os.path.exists(summary_path):
        return {"success": False, "error": "No analysis report found. Run analysis first."}

    with open(summary_path) as f:
        summary = json.load(f)

    figures = sorted([f for f in os.listdir(REPORTS_DIR) if f.endswith(".png")])

    return {"success": True, "summary": summary, "figures": figures}


@router.get("/figures/{filename}")
async def get_figure(filename: str):
    filepath = os.path.join(REPORTS_DIR, filename)
    if not os.path.exists(filepath):
        return {"error": "File not found"}
    return FileResponse(filepath, media_type="image/png")
