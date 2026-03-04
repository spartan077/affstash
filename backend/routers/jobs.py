"""
Jobs router: create and monitor processing jobs.
"""

import asyncio
import os
from datetime import datetime
from fastapi import APIRouter, HTTPException, status, BackgroundTasks, Depends
from typing import Dict, Any
from backend.database import supabase_admin
from backend.models.schemas import (
    JobInput,
    JobCreateResponse,
    JobResponse,
    JobStatus,
    TranscriptResult,
    STTSource,
    ExtractedEntities,
    AffiliateReport
)
from backend.middleware.auth import get_current_user
from backend.services.transcript import (
    get_transcript_from_youtube,
    get_transcript_from_upload
)
from backend.services.extractor import extract_entities
from backend.services.researcher import research_affiliate_opportunities
from backend.config import settings
import uuid

router = APIRouter(prefix="/jobs", tags=["jobs"])


async def update_job_status(job_id: str, status: JobStatus, **updates) -> None:
    """
    Update job status and optionally other fields in database.

    Args:
        job_id: Job UUID
        status: New status value
        **updates: Additional fields to update
    """
    try:
        update_data = {"status": status.value, **updates}

        supabase_admin.table("jobs").update(update_data).eq("id", job_id).execute()

    except Exception as e:
        print(f"Error updating job status: {e}")


async def run_full_pipeline(job_id: str, input_type: str, input_value: str, user_id: str, region: str = "us") -> None:
    """
    Orchestrate the full processing pipeline:
    1. Transcribe
    2. Extract entities
    3. Research affiliate opportunities

    Args:
        job_id: Job UUID
        input_type: 'youtube_url' or 'upload'
        input_value: YouTube URL or upload ID
        user_id: User ID for ownership
        region: Region code for Amazon domain (us, uk, in, ca, de, au, jp)
    """
    print(f"[PIPELINE] Starting job {job_id} with region: {region}")
    try:
        # Stage 1: Transcribing
        await update_job_status(job_id, JobStatus.TRANSCRIBING)

        if input_type == "youtube_url":
            transcript_result = await get_transcript_from_youtube(input_value)
        else:  # upload
            # Get upload file path
            upload_response = supabase_admin.table("uploads").select("*").eq("id", input_value).execute()

            if not upload_response.data:
                raise Exception("Upload not found")

            file_path = upload_response.data[0].get("temp_path")
            if not file_path or not os.path.exists(file_path):
                raise Exception("Uploaded file not found")

            transcript_result = await get_transcript_from_upload(file_path)

        # Store transcript
        await update_job_status(
            job_id,
            JobStatus.EXTRACTING,
            transcript=transcript_result.text,
            stt_source=transcript_result.source.value
        )

        # Stage 2: Extract entities
        entities = await extract_entities(transcript_result.text)

        # Store entities
        await update_job_status(
            job_id,
            JobStatus.RESEARCHING,
            extracted_entities=entities.model_dump()
        )

        # Stage 3: Research affiliate opportunities
        affiliate_report = await research_affiliate_opportunities(entities, region)

        # Complete
        await update_job_status(
            job_id,
            JobStatus.COMPLETE,
            affiliate_report=affiliate_report.model_dump()
        )

        print(f"[OK] Job {job_id} completed successfully")

    except Exception as e:
        print(f"[ERROR] Job {job_id} failed: {e}")

        await update_job_status(
            job_id,
            JobStatus.FAILED,
            error_message=str(e)
        )


@router.post("", response_model=JobCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    input: JobInput,
    background_tasks: BackgroundTasks,
    current_user: Dict = Depends(get_current_user)
):
    """
    Create a new processing job.

    Accepts either a YouTube URL or an upload ID.
    Runs the full pipeline in background: transcribe → extract → research.

    Args:
        input: JobInput with youtube_url OR upload_id
        background_tasks: FastAPI BackgroundTasks
        current_user: Authenticated user from JWT

    Returns:
        Job ID for tracking

    Raises:
        HTTPException: 400 if input validation fails
    """
    try:
        # Determine input type and value
        if input.youtube_url:
            input_type = "youtube_url"
            input_value = input.youtube_url
        elif input.upload_id:
            input_type = "upload"
            input_value = input.upload_id
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide either youtube_url or upload_id"
            )

        # Create job record
        job_data = {
            "user_id": current_user["id"],
            "status": JobStatus.PENDING.value,
            "input_type": input_type,
            "input_value": input_value,
        }

        response = supabase_admin.table("jobs").insert(job_data).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create job"
            )

        job_id = response.data[0]["id"]

        # Get region from input (default to "us")
        region = getattr(input, 'region', 'us')
        print(f"[JOB] Created job {job_id} with region: {region}")

        # Start background processing
        background_tasks.add_task(
            run_full_pipeline,
            job_id,
            input_type,
            input_value,
            current_user["id"],
            region
        )

        return JobCreateResponse(job_id=job_id)

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create job: {str(e)}"
        )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_status(
    job_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get job status and results.

    Users can only access their own jobs.

    Args:
        job_id: Job UUID
        current_user: Authenticated user from JWT

    Returns:
        Job status and results if complete

    Raises:
        HTTPException: 404 if job not found or doesn't belong to user
    """
    try:
        response = supabase_admin.table("jobs").select("*").eq("id", job_id).execute()

        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )

        job = response.data[0]

        # Verify ownership
        if job["user_id"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job not found"
            )

        # Parse and return
        return JobResponse(
            job_id=job["id"],
            status=JobStatus(job["status"]),
            created_at=job["created_at"],
            input_type=job["input_type"],
            input_value=job["input_value"],
            transcript=job.get("transcript"),
            stt_source=STTSource(job["stt_source"]) if job.get("stt_source") else None,
            extracted_entities=ExtractedEntities(**job["extracted_entities"]) if job.get("extracted_entities") else None,
            affiliate_report=AffiliateReport(**job["affiliate_report"]) if job.get("affiliate_report") else None,
            error_message=job.get("error_message")
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch job: {str(e)}"
        )


@router.get("", response_model=list[JobResponse])
async def list_jobs(
    current_user: Dict = Depends(get_current_user),
    limit: int = 20
):
    """
    List recent jobs for current user.

    Args:
        current_user: Authenticated user from JWT
        limit: Maximum number of jobs to return

    Returns:
        List of user's jobs
    """
    try:
        response = supabase_admin.table("jobs") \
            .select("*") \
            .eq("user_id", current_user["id"]) \
            .order("created_at", desc=True) \
            .limit(limit) \
            .execute()

        jobs = []
        for job in response.data:
            jobs.append(JobResponse(
                job_id=job["id"],
                status=JobStatus(job["status"]),
                created_at=job["created_at"],
                input_type=job["input_type"],
                input_value=job["input_value"],
                transcript=job.get("transcript"),
                stt_source=STTSource(job["stt_source"]) if job.get("stt_source") else None,
                extracted_entities=ExtractedEntities(**job["extracted_entities"]) if job.get("extracted_entities") else None,
                affiliate_report=AffiliateReport(**job["affiliate_report"]) if job.get("affiliate_report") else None,
                error_message=job.get("error_message")
            ))

        return jobs

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list jobs: {str(e)}"
        )
