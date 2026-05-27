import os
import json
from fastapi import APIRouter
from celery.result import AsyncResult
from sse_starlette import EventSourceResponse
import asyncio
from tasks import run_analysis

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/data")
DATASET_DIR = os.path.join(DATA_DIR, "Dataset-Modified")
REPORTS_DIR = os.path.join(DATA_DIR, "Analysis-Report")


@router.get("/dataset-info")
async def dataset_info():
    required = "movies_metadata.csv"
    path = os.path.join(DATASET_DIR, required)
    exists = os.path.exists(path)
    files = []
    if exists or os.path.isdir(DATASET_DIR):
        files = [f for f in os.listdir(DATASET_DIR) if f.endswith(".csv")] if os.path.isdir(DATASET_DIR) else []
    return {"valid": exists, "files": files, "dataset_dir": DATASET_DIR}


@router.post("/start")
async def start_analysis():
    task = run_analysis.delay()
    return {"task_id": task.id}


@router.get("/status/{task_id}")
async def task_status(task_id: str):
    result = AsyncResult(task_id)
    response = {"task_id": task_id, "status": result.status}
    if result.ready():
        response["result"] = result.result
    return response


@router.get("/stream/{task_id}")
async def stream_progress(task_id: str):
    async def event_generator():
        from celery_app import celery_app as app
        last_progress = None
        while True:
            meta = app.backend.get_task_meta(task_id)
            state = meta.get("status", "PENDING")
            result = meta.get("result")

            if state == "PROGRESS":
                info = meta.get("result") or {}
                progress_data = {
                    "current": info.get("current", 0),
                    "total": info.get("total", 0),
                    "message": info.get("message", ""),
                }
                key = f"{info.get('current')}/{info.get('total')}"
                if key != last_progress:
                    yield {"event": "progress", "data": json.dumps(progress_data)}
                    last_progress = key
            elif state in ("SUCCESS", "FAILURE", "REVOKED"):
                yield {"event": "done", "data": json.dumps({"status": "completed", "result": result})}
                return
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
