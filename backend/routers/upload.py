"""
Upload router: handle video file uploads.
"""

import os
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends
from typing import Dict
from backend.database import supabase_admin
from backend.models.schemas import UploadResponse
from backend.middleware.auth import get_current_user
from backend.config import settings

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    current_user: Dict = Depends(get_current_user)
):
    """
    Upload a video file for processing.

    Accepted formats: mp4, mov, webm, avi, mkv
    Max size: configured in settings (default 500MB)

    Args:
        file: Video file
        current_user: Authenticated user from JWT

    Returns:
        Upload ID to be used with job creation

    Raises:
        HTTPException: 400 if file invalid, 413 if too large
    """
    # Validate file type
    allowed_extensions = {".mp4", ".mov", ".webm", ".avi", ".mkv", ".flv", ".wmv"}
    file_ext = os.path.splitext(file.filename or "")[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Generate unique upload ID and path
    upload_id = str(uuid.uuid4())
    temp_dir = settings.temp_dir
    file_path = os.path.join(temp_dir, f"{upload_id}{file_ext}")

    try:
        # Save file to disk
        content = await file.read()

        # Check file size
        max_size = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Max size: {settings.max_upload_size_mb}MB"
            )

        with open(file_path, "wb") as f:
            f.write(content)

        # Create upload record
        upload_data = {
            "id": upload_id,
            "user_id": current_user["id"],
            "filename": file.filename,
            "temp_path": file_path
        }

        response = supabase_admin.table("uploads").insert(upload_data).execute()

        if not response.data:
            # Cleanup if DB insert fails
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create upload record"
            )

        return UploadResponse(
            upload_id=upload_id,
            filename=file.filename
        )

    except HTTPException:
        raise

    except Exception as e:
        # Cleanup file if it exists
        if os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )
