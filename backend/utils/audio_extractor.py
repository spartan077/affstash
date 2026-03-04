"""
Audio extraction utilities using ffmpeg.
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from backend.config import settings


def extract_audio_from_video(video_path: str, output_format: str = 'mp3') -> Optional[str]:
    """
    Extract audio from video file using ffmpeg.

    Args:
        video_path: Path to input video file
        output_format: Audio format (default: mp3)

    Returns:
        Path to extracted audio file, or None if extraction fails
    """
    try:
        # Create temp file for audio output
        temp_dir = settings.temp_dir
        audio_path = os.path.join(temp_dir, f"audio_{os.urandom(8).hex()}.{output_format}")

        # Build ffmpeg command
        cmd = [
            'ffmpeg',
            '-i', video_path,          # Input file
            '-vn',                      # No video
            '-acodec', 'libmp3lame' if output_format == 'mp3' else 'aac',
            '-ab', '192k',              # Audio bitrate
            '-ar', '44100',             # Sample rate
            '-y',                       # Overwrite output
            audio_path
        ]

        # Run ffmpeg
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=300  # 5 minute timeout
        )

        if result.returncode == 0 and os.path.exists(audio_path):
            return audio_path
        else:
            print(f"ffmpeg error: {result.stderr.decode()}")
            return None

    except subprocess.TimeoutExpired:
        print("ffmpeg extraction timed out")
        return None
    except Exception as e:
        print(f"Error extracting audio: {e}")
        return None


def extract_audio_from_youtube_dl(output_path: str) -> Optional[str]:
    """
    Extract audio from a file downloaded by yt-dlp.

    Args:
        output_path: Path to file downloaded by yt-dlp

    Returns:
        Path to extracted audio file in mp3 format
    """
    return extract_audio_from_video(output_path, output_format='mp3')


def cleanup_temp_file(file_path: str) -> None:
    """
    Safely remove a temporary file.

    Args:
        file_path: Path to file to remove
    """
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Warning: Could not delete temp file {file_path}: {e}")


def get_video_duration(file_path: str) -> Optional[float]:
    """
    Get video file duration using ffprobe.

    Args:
        file_path: Path to video file

    Returns:
        Duration in seconds, or None if failed
    """
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            file_path
        ]

        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30
        )

        if result.returncode == 0:
            duration_str = result.stdout.decode().strip()
            return float(duration_str)

        return None

    except Exception as e:
        print(f"Error getting video duration: {e}")
        return None
