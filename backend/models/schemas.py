"""
Pydantic models for all request/response validation.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import List, Dict, Optional, Literal, Union
from enum import Enum


class AuthInput(BaseModel):
    """Input for signup/signin."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=100)
    region: str = Field(default="in", description="User's preferred region (us, uk, in, ca, de, au, jp)")

    @field_validator("region")
    @classmethod
    def validate_region(cls, v: str) -> str:
        """Validate region code."""
        valid_regions = {"us", "uk", "in", "ca", "de", "au", "jp"}
        if v.lower() not in valid_regions:
            raise ValueError(f"Invalid region. Must be one of: {', '.join(valid_regions)}")
        return v.lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Ensure password meets minimum requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        return v


class SignupResponse(BaseModel):
    """Response for successful signup."""
    message: str = "Check your email to confirm your account"


class SigninResponse(BaseModel):
    """Response for successful signin."""
    access_token: str
    refresh_token: str
    user: Dict[str, str]


class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    detail: Optional[str] = None


class JobInput(BaseModel):
    """Input for creating a new job."""
    youtube_url: Optional[str] = Field(None, pattern=r'^https?://(www\.)?(youtube\.com|youtu\.be)/.*')
    upload_id: Optional[str] = Field(None, min_length=1)
    region: str = Field(default="us", description="Region code (us, uk, in, ca, de, au, jp)")

    @field_validator("region")
    @classmethod
    def validate_region(cls, v: str) -> str:
        """Validate region code."""
        valid_regions = {"us", "uk", "in", "ca", "de", "au", "jp"}
        if v.lower() not in valid_regions:
            raise ValueError(f"Invalid region. Must be one of: {', '.join(valid_regions)}")
        return v.lower()

    @field_validator("upload_id")
    @classmethod
    def validate_exactly_one(cls, v: Optional[str], info) -> Optional[str]:
        """Ensure exactly one of youtube_url or upload_id is provided."""
        values = info.data
        has_youtube = values.get("youtube_url") is not None
        has_upload = v is not None

        if has_youtube and has_upload:
            raise ValueError("Provide either youtube_url OR upload_id, not both")
        if not has_youtube and not has_upload:
            raise ValueError("Provide either youtube_url OR upload_id")
        return v


class JobCreateResponse(BaseModel):
    """Response for job creation."""
    job_id: str


class STTSource(str, Enum):
    """Source of speech-to-text transcription."""
    SUBTITLES = "subtitles"
    WHISPER_LOCAL = "whisper_local"
    WHISPER_GROQ = "whisper_groq"


class JobStatus(str, Enum):
    """Status of a processing job."""
    PENDING = "pending"
    TRANSCRIBING = "transcribing"
    EXTRACTING = "extracting"
    RESEARCHING = "researching"
    COMPLETE = "complete"
    FAILED = "failed"


class TranscriptResult(BaseModel):
    """Result of transcription process."""
    text: str
    source: STTSource


class ExtractedEntities(BaseModel):
    """Entities extracted from transcript."""
    specific_products: List[str] = Field(default_factory=list)
    categories: List[str] = Field(default_factory=list)
    brands: List[str] = Field(default_factory=list)
    sentiment_map: Dict[str, str] = Field(default_factory=dict)
    # Audience analysis results
    target_audience: Optional[str] = None
    video_topic: Optional[str] = None


class SearchResult(BaseModel):
    """Result from web search."""
    title: str
    url: str
    snippet: str


class AffiliateStatus(str, Enum):
    """Status of brand affiliate program."""
    HAS_DIRECT_PROGRAM = "has_direct_program"
    USES_NETWORK = "uses_network"
    NO_PROGRAM_FOUND = "no_program_found"


class BrandResult(BaseModel):
    """Affiliate research result for a single brand."""
    brand: str
    amazon_listings: List[str] = Field(default_factory=list)
    affiliate_status: AffiliateStatus
    affiliate_url: Optional[str] = None
    network_name: Optional[str] = None


class AffiliateReport(BaseModel):
    """Complete affiliate opportunity report."""
    brands: List[BrandResult] = Field(default_factory=list)
    amazon_guide_shown: bool = True


class JobResponse(BaseModel):
    """Response for job status query."""
    job_id: str
    status: JobStatus
    created_at: str
    input_type: str
    input_value: str
    transcript: Optional[str] = None
    stt_source: Optional[STTSource] = None
    extracted_entities: Optional[ExtractedEntities] = None
    affiliate_report: Optional[AffiliateReport] = None
    error_message: Optional[str] = None


class UploadResponse(BaseModel):
    """Response for file upload."""
    upload_id: str
    filename: str


class SignoutResponse(BaseModel):
    """Response for signout."""
    message: str = "Signed out"
