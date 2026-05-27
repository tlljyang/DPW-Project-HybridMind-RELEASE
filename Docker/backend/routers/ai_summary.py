import os
import json
from fastapi import APIRouter
from pydantic import BaseModel
from celery.result import AsyncResult
from sse_starlette import EventSourceResponse
import asyncio
from tasks import run_ai_summary

router = APIRouter()

DATA_DIR = os.environ.get("DATA_DIR", "/data")
REPORTS_DIR = os.path.join(DATA_DIR, "Analysis-Report")


class AISummaryRequest(BaseModel):
    api_key: str = ""


@router.post("/start")
async def start_ai_summary(req: AISummaryRequest):
    api_key = req.api_key or os.environ.get("ARK_API_KEY", "")
    task = run_ai_summary.delay(REPORTS_DIR, api_key)
    return {"task_id": task.id}


@router.get("/status/{task_id}")
async def ai_summary_status(task_id: str):
    result = AsyncResult(task_id)
    response = {"task_id": task_id, "status": result.status}
    if result.ready():
        response["result"] = result.result
    return response


@router.get("/stream/{task_id}")
async def stream_ai_summary(task_id: str):
    async def event_generator():
        from celery_app import celery_app as app
        last_state = None
        while True:
            meta = app.backend.get_task_meta(task_id)
            state = meta.get("status", "PENDING")
            result = meta.get("result")

            if state == "PROGRESS":
                info = meta.get("result") or {}
                yield {"event": "progress", "data": json.dumps(info)}
            elif state in ("SUCCESS", "FAILURE", "REVOKED"):
                yield {"event": "done", "data": json.dumps({"status": "completed", "result": result})}
                return
            elif state != last_state:
                yield {"event": "state", "data": json.dumps({"state": state})}
            last_state = state
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
