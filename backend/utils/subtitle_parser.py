"""
Subtitle parsing utilities for extracting clean text from VTT and SRT files.
"""

import re
from typing import Optional


def clean_vtt(content: str) -> str:
    """
    Extract plain text from WebVTT format.

    Args:
        content: Raw VTT file content

    Returns:
        Clean text without timing tags and metadata
    """
    lines = content.split('\n')
    clean_lines = []

    for line in lines:
        # Skip VTT header
        if line.strip().startswith('WEBVTT'):
            continue

        # Skip timing lines (e.g., 00:00:00.000 --> 00:00:05.000)
        if '-->' in line:
            continue

        # Skip empty lines and note identifiers
        line = line.strip()
        if line and not line.startswith('NOTE') and not re.match(r'^\d+$', line):
            clean_lines.append(line)

    return ' '.join(clean_lines)


def clean_srt(content: str) -> str:
    """
    Extract plain text from SRT format.

    Args:
        content: Raw SRT file content

    Returns:
        Clean text without timing tags and metadata
    """
    lines = content.split('\n')
    clean_lines = []

    for line in lines:
        # Skip subtitle index numbers
        if re.match(r'^\d+$', line.strip()):
            continue

        # Skip timing lines (e.g., 00:00:00,000 --> 00:00:05,000)
        if '-->' in line:
            continue

        # Skip empty lines
        line = line.strip()
        if line:
            clean_lines.append(line)

    return ' '.join(clean_lines)


def parse_subtitle_file(content: str, format_type: str = 'vtt') -> str:
    """
    Parse subtitle file and return clean text.

    Args:
        content: Raw subtitle file content
        format_type: Either 'vtt' or 'srt'

    Returns:
        Clean transcript text
    """
    # Remove BOM if present
    content = content.replace('\ufeff', '')

    if format_type == 'vtt':
        return clean_vtt(content)
    elif format_type == 'srt':
        return clean_srt(content)
    else:
        raise ValueError(f"Unsupported subtitle format: {format_type}")


def detect_subtitle_format(content: str) -> Optional[str]:
    """
    Detect subtitle format from content.

    Args:
        content: Raw subtitle file content

    Returns:
        'vtt', 'srt', or None if undetectable
    """
    content_lower = content.lower().strip()

    if content_lower.startswith('webvtt'):
        return 'vtt'

    # SRT files typically start with a number index
    lines = content.split('\n')
    if lines and re.match(r'^\d+$', lines[0].strip()):
        # Check if second line looks like a timestamp
        if len(lines) > 1 and '-->' in lines[1]:
            return 'srt'

    return None
