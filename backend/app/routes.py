from fastapi import APIRouter
from app.schemas import DocumentRequest
from app.redis_client import redis_client
from app.tasks import process_repo

import uuid

router = APIRouter()

@router.post("/document")
def document_repo(request: DocumentRequest):
    job_id = str(uuid.uuid4())
    redis_client.set(job_id, "PENDING")

    process_repo.delay(job_id,request.github_url)  # background task

    return {"job_id": job_id}


@router.get("/status/{job_id}")
def get_status(job_id: str):
    status = redis_client.get(job_id)

    if not status:
        return {"error": "Job not found"}

    return {
        "job_id": job_id,
        "status": status
    }
