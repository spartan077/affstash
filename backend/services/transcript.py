"""
Transcription service: YouTube subtitle extraction → Local Whisper → Groq fallback.
"""

import asyncio
import os
import tempfile
from pathlib import Path
from typing import Literal, Optional
import yt_dlp
from faster_whisper import WhisperModel
from groq import Groq
from backend.config import settings
from backend.models.schemas import TranscriptResult, STTSource
from backend.utils import (
    parse_subtitle_file,
    extract_audio_from_youtube_dl,
    cleanup_temp_file
)


class STTUnavailableError(Exception):
    """Raised when all STT methods fail."""
    pass


async def get_youtube_subtitles(url: str) -> tuple[Optional[str], Optional[str]]:
    """
    Fetch subtitles from YouTube using yt-dlp.

    Args:
        url: YouTube video URL

    Returns:
        Tuple of (subtitle_text, subtitle_format) or (None, None) if not found
    """
    try:
        ydl_opts = {
            'skip_download': True,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en'],
            'subtitlesformat': 'vtt',
            'quiet': True,
            'no_warnings': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            # Check for manual subtitles first
            if 'subtitles' in info and 'en' in info['subtitles']:
                sub_data = info['subtitles']['en'][0]
                return sub_data.get('data'), 'vtt'

            # Check for auto-generated subtitles
            if 'automatic_captions' in info and 'en' in info['automatic_captions']:
                sub_data = info['automatic_captions']['en'][0]
                return sub_data.get('data'), 'vtt'

        return None, None

    except Exception as e:
        print(f"Error fetching YouTube subtitles: {e}")
        return None, None


async def download_youtube_audio(url: str) -> Optional[str]:
    """
    Download audio-only stream from YouTube.

    Args:
        url: YouTube video URL

    Returns:
        Path to downloaded audio file, or None if failed
    """
    try:
        temp_dir = settings.temp_dir
        output_template = os.path.join(temp_dir, 'youtube_audio_%(id)s.%(ext)s')

        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': output_template,
            'quiet': True,
            'no_warnings': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_id = info.get('id', 'unknown')

            # Find the downloaded file
            audio_path = os.path.join(temp_dir, f'youtube_audio_{video_id}.mp3')

            if os.path.exists(audio_path):
                return audio_path

        return None

    except Exception as e:
        print(f"Error downloading YouTube audio: {e}")
        return None


async def transcribe_with_local_whisper(audio_path: str) -> Optional[TranscriptResult]:
    """
    Transcribe audio using local faster-whisper.

    Args:
        audio_path: Path to audio file

    Returns:
        TranscriptResult if successful, None if failed
    """
    try:
        # Run in thread pool since faster-whisper is synchronous
        loop = asyncio.get_event_loop()

        def _transcribe():
            # Determine compute type based on available resources
            compute_type = "float16"
            model_size = settings.whisper_model_size

            model = WhisperModel(
                model_size,
                compute_type=compute_type,
                device="cpu"  # Use CPU, will auto-detect GPU if available
            )

            segments, info = model.transcribe(
                audio_path,
                language="en",
                beam_size=5,
                vad_filter=True,
                word_timestamps=False
            )

            # Combine all segments
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text)

            return " ".join(text_parts).strip()

        # Hard timeout of 10 seconds
        text = await asyncio.wait_for(
            loop.run_in_executor(None, _transcribe),
            timeout=settings.whisper_local_timeout
        )

        if text:
            print(f"[OK] Local Whisper transcribed {len(text)} characters")
            return TranscriptResult(text=text, source=STTSource.WHISPER_LOCAL)

        return None

    except asyncio.TimeoutError:
        print(f"Local Whisper timed out after {settings.whisper_local_timeout}s")
        return None
    except Exception as e:
        print(f"Local Whisper error: {e}")
        return None


async def transcribe_with_groq(audio_path: str) -> Optional[TranscriptResult]:
    """
    Transcribe audio using Groq Whisper API (fallback).

    Args:
        audio_path: Path to audio file

    Returns:
        TranscriptResult if successful, None if failed
    """
    if not settings.groq_api_key:
        print("Groq API key not configured")
        return None

    try:
        client = Groq(api_key=settings.groq_api_key)

        with open(audio_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                file=(audio_path, audio_file.read()),
                model="whisper-large-v3-turbo",
                language="en",
                response_format="text"
            )

        if transcription:
            print(f"[OK] Groq Whisper transcribed {len(transcription)} characters (fallback)")
            return TranscriptResult(text=transcription, source=STTSource.WHISPER_GROQ)

        return None

    except Exception as e:
        print(f"Groq Whisper error: {e}")
        return None


async def transcribe_audio(audio_path: str) -> TranscriptResult:
    """
    Transcribe audio with cascading fallback: Local Whisper → Groq API.

    Args:
        audio_path: Path to audio file

    Returns:
        TranscriptResult

    Raises:
        STTUnavailableError: If both methods fail
    """
    # Try local Whisper first
    print(f"Attempting local Whisper transcription (timeout: {settings.whisper_local_timeout}s)")

    result = await transcribe_with_local_whisper(audio_path)
    if result:
        return result

    # Fallback to Groq
    print("Local Whisper failed, falling back to Groq API")

    result = await transcribe_with_groq(audio_path)
    if result:
        return result

    raise STTUnavailableError("Both local Whisper and Groq API failed")


async def get_transcript_from_youtube(url: str) -> TranscriptResult:
    """
    Get transcript from YouTube video.
    1. Try subtitles first
    2. If no subtitles, download audio and transcribe

    Args:
        url: YouTube video URL

    Returns:
        TranscriptResult

    Raises:
        STTUnavailableError: If all methods fail
    """
    # Step 1: Try to get subtitles
    print("Fetching YouTube subtitles...")

    subtitle_data, format_type = await get_youtube_subtitles(url)

    if subtitle_data:
        print(f"[OK] Found {format_type.upper()} subtitles")
        # Parse and clean subtitles
        text = parse_subtitle_file(subtitle_data, format_type)

        if text and len(text.strip()) > 50:  # Minimum meaningful content
            print(f"[OK] Parsed {len(text)} characters from subtitles")
            return TranscriptResult(text=text, source=STTSource.SUBTITLES)

        print("Subtitles too short or empty, falling back to transcription")

    # Step 2: Download audio
    print("No usable subtitles found, downloading audio...")
    audio_path = await download_youtube_audio(url)

    if not audio_path:
        raise STTUnavailableError("Failed to download YouTube audio")

    try:
        # Step 3: Transcribe audio
        result = await transcribe_audio(audio_path)
        return result

    finally:
        # Step 4: Always cleanup
        cleanup_temp_file(audio_path)


async def get_transcript_from_upload(file_path: str) -> TranscriptResult:
    """
    Extract transcript from uploaded video file.

    Args:
        file_path: Path to uploaded video file

    Returns:
        TranscriptResult

    Raises:
        STTUnavailableError: If all methods fail
    """
    # Extract audio from video
    print("Extracting audio from uploaded video...")

    audio_path = extract_audio_from_youtube_dl(file_path)

    if not audio_path:
        raise STTUnavailableError("Failed to extract audio from video")

    try:
        # Transcribe the extracted audio
        return await transcribe_audio(audio_path)

    finally:
        # Cleanup audio file
        cleanup_temp_file(audio_path)
        # Also cleanup uploaded video file
        cleanup_temp_file(file_path)
