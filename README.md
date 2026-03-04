# AFFISTASH - Affiliate Auto-Pilot MVP

**AI-Powered Affiliate Opportunity Finder for Content Creators**

A fully functional web application that automatically extracts products from video content and finds affiliate marketing opportunities.

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Setup & Installation](#setup--installation)
6. [Database Schema](#database-schema)
7. [API Documentation](#api-documentation)
8. [Core Workflows](#core-workflows)
9. [Implementation Details](#implementation-details)
10. [Bug Fixes & Applied Patches](#bug-fixes--applied-patches)
11. [Known Issues & Limitations](#known-issues--limitations)
12. [Troubleshooting](#troubleshooting)
13. [Development Notes](#development-notes)

---

## Overview

AFFISTASH is an MVP application that helps content creators monetize their videos by:
- Accepting YouTube URLs or uploaded video files
- Extracting speech transcripts using AI/STT
- Identifying products and brands mentioned in the content
- Researching affiliate programs for those products
- Displaying Amazon listings and brand affiliate program links

### Key Features
- ✅ **Dual Input Methods**: YouTube URL or direct video upload
- ✅ **Cascading Fallback Architecture**: Multiple providers for reliability
- ✅ **Generic Product Detection**: Extracts both branded and generic products (e.g., "phone stand", "case")
- ✅ **Keyword Fallback Extraction**: Ensures products are found even when LLM fails
- ✅ **Brave Search Integration**: Primary search provider with DuckDuckGo fallback
- ✅ **Real-time Job Processing**: Background task pipeline with status tracking

---

## Architecture

### High-Level Flow

```
User Input (YouTube URL/Video Upload)
    ↓
Video Processing Layer
    ├── YouTube: yt-dlp subtitles → Audio download → Whisper STT
    └── Upload: ffmpeg audio extraction → Whisper STT
        ↓
Entity Extraction Layer
    ├── Primary: LLM (LM Studio → Chutes API)
    └── Fallback: Keyword-based extraction
        ↓
Research Layer
    ├── Search: Brave Search API → DuckDuckGo
    ├── Affiliate Program Detection: brand + "affiliate program" search
    └── Amazon Listing Search: product + "amazon" search
        ↓
Results Display
    └── Dashboard with product cards and affiliate links
```

### Technology Components

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Next.js 14 (App Router) | React-based UI with TypeScript |
| **Backend** | FastAPI | Async Python API with background tasks |
| **Database** | Supabase (PostgreSQL) | User auth, job storage, RLS policies |
| **STT** | faster-whisper → Groq Whisper | Local transcription → API fallback |
| **Search** | Brave Search API → DuckDuckGo | Product/affiliate program research |
| **LLM** | LM Studio → Chutes API | Entity extraction from transcripts |

---

## Tech Stack

### Backend
```
Python 3.11+
├── FastAPI          # Web framework
├── Supabase-Py      # Database client
├── yt-dlp           # YouTube video/subtitle download
├── faster-whisper   # Local Whisper transcription
├── groq             # Cloud Whisper fallback
├── httpx            # Async HTTP client
├── pydantic         # Data validation
└── python-dotenv    # Environment configuration
```

### Frontend
```
Node.js 18+
├── Next.js 14       # React framework (App Router)
├── TypeScript       # Type safety
├── Tailwind CSS     # Styling
├── Supabase JS      # Auth client
└── React Query      # Data fetching (built-in)
```

### Infrastructure
```
Supabase Project: snvlvgyktjaniwnlcvzb
├── PostgreSQL Database
├── Auth Service (JWT-based)
├── Row-Level Security (RLS) policies
└── REST API via Supabase client
```

---

## Project Structure

```
affstash/
├── backend/
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Settings/environment variables
│   ├── database.py             # Supabase client initialization
│   ├── models/
│   │   └── schemas.py          # Pydantic models for API
│   ├── routers/
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── jobs.py             # Job creation/status endpoints
│   │   └── upload.py           # Video upload endpoint
│   ├── middleware/
│   │   └── auth.py             # JWT verification middleware
│   ├── services/
│   │   ├── llm.py              # LLM provider abstraction
│   │   ├── transcript.py       # STT services (Whisper, Groq, yt-dlp)
│   │   ├── extractor.py        # Entity extraction with fallback
│   │   ├── search.py           # Brave/DuckDuckGo search
│   │   ├── researcher.py       # Affiliate opportunity research
│   │   └── browser_agent.py    # Playwright automation (optional)
│   └── utils/
│       ├── subtitle_parser.py  # VTT/SRT parsing
│       └── audio_extractor.py  # ffmpeg audio extraction
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx            # Home/loading page
│   │   ├── signin/
│   │   │   └── page.tsx        # Sign-in page
│   │   ├── signup/
│   │   │   └── page.tsx        # Sign-up page
│   │   └── dashboard/
│   │       └── [jobId]/
│   │           └── page.tsx    # Job results page
│   ├── components/
│   │   ├── VideoInput.tsx      # URL input & file upload
│   │   ├── JobCard.tsx         # Job status display
│   │   └── ProductCard.tsx     # Affiliate product display
│   ├── lib/
│   │   ├── supabase.ts         # Supabase client config
│   │   ├── auth.ts             # Auth state management
│   │   └── api.ts              # API client functions
│   └── .env.local              # Frontend environment variables
│
├── tmp/                        # Temporary video/audio files
├── .env                        # Backend environment variables
└── README.md                   # This file
```

---

## Setup & Installation

### Prerequisites

1. **Python 3.11+** with pip
2. **Node.js 18+** with npm
3. **Supabase account** (free tier works)
4. **Optional**: LM Studio running on `http://localhost:1234/v1`
5. **Optional**: Groq API key for Whisper fallback
6. **Required**: Brave Search API key

### 1. Environment Setup

```bash
# Navigate to project
cd H:\nanoclaw\affstash

# Create Python virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install fastapi uvicorn supabase pydantic[email] python-dotenv
pip install yt-dlp faster-whisper groq httpx duckduckgo-search

# Install Node dependencies
cd frontend
npm install
cd ..
```

### 2. Environment Configuration

Create `.env` file in root directory:

```env
# Supabase Configuration
SUPABASE_URL=https://snvlvgyktjaniwnlcvzb.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Local LLM (LM Studio) - Optional
LOCAL_LLM_BASE_URL=http://localhost:1234/v1

# Fallback LLM API (Chutes) - Optional
CHUTES_API_KEY=your_chutes_api_key
CHUTES_API_URL=https://api.chutes.ai/v1

# STT Configuration
WHISPER_MODEL_SIZE=medium
WHISPER_LOCAL_TIMEOUT=30

# Groq Whisper Fallback - Optional
GROQ_API_KEY=your_groq_api_key

# Search Configuration
BRAVE_API_KEY=your_brave_search_api_key

# File Upload
MAX_UPLOAD_SIZE_MB=500
TEMP_DIR=./tmp
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_SUPABASE_URL=https://snvlvgyktjaniwnlcvzb.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Database Setup

The database migrations have already been applied. Key tables:
- `auth.users` (managed by Supabase)
- `jobs` (job tracking)
- `uploads` (uploaded file metadata)

**Important RLS Policies:**
- Users can only see their own jobs
- Service role key bypasses RLS for background tasks

**Auto-Confirm Email Trigger:**
```sql
CREATE OR REPLACE FUNCTION public.auto_confirm_email()
RETURNS TRIGGER AS $$
BEGIN
  NEW.email_confirmed_at := NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.auto_confirm_email();
```

### 4. Start Services

**Terminal 1 - Backend:**
```bash
cd H:\nanoclaw\affstash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Frontend:**
```bash
cd H:\nanoclaw\affstash\frontend
npm run dev
```

Access the app at `http://localhost:3000` (or the port shown in terminal)

---

## Database Schema

### Jobs Table
```sql
CREATE TABLE jobs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES auth.users(id) NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  input_type TEXT NOT NULL, -- 'youtube_url' or 'upload'
  input_value TEXT NOT NULL,
  transcript TEXT,
  stt_source TEXT,
  extracted_entities JSONB,
  affiliate_report JSONB,
  error_message TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- RLS Policy
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own jobs"
  ON jobs FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own jobs"
  ON jobs FOR INSERT
  WITH CHECK (auth.uid() = user_id);
```

### Uploads Table
```sql
CREATE TABLE uploads (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID REFERENCES auth.users(id) NOT NULL,
  filename TEXT NOT NULL,
  temp_path TEXT NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- RLS Policy
ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own uploads"
  ON uploads FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own uploads"
  ON uploads FOR INSERT
  WITH CHECK (auth.uid() = user_id);
```

---

## API Documentation

### Authentication Endpoints

#### POST `/auth/signup`
Register a new user account.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:** `201 Created`
```json
{
  "access_token": "jwt_token_here",
  "refresh_token": "refresh_token_here",
  "user": {
    "id": "user_uuid",
    "email": "user@example.com"
  }
}
```

#### POST `/auth/signin`
Sign in with existing credentials.

**Request:** Same as signup

**Response:** Same as signup

#### POST `/auth/signout`
Sign out current user.

**Headers:** `Authorization: Bearer <token>`

**Response:** `200 OK`

---

### Job Endpoints

#### POST `/jobs`
Create a new processing job.

**Headers:** `Authorization: Bearer <token>`

**Request:**
```json
{
  "youtube_url": "https://www.youtube.com/watch?v=xxxxx"
}
```
OR
```json
{
  "upload_id": "uuid_from_upload_endpoint"
}
```

**Validation:**
- Must provide exactly one of `youtube_url` or `upload_id`
- YouTube URLs must match pattern: `^https?://(www\.)?(youtube\.com|youtu\.be)/.*`

**Response:** `201 Created`
```json
{
  "job_id": "job_uuid"
}
```

#### GET `/jobs/{job_id}`
Get job status and results.

**Headers:** `Authorization: Bearer <token>`

**Response:** `200 OK`
```json
{
  "job_id": "uuid",
  "status": "complete",
  "created_at": "2026-03-01T10:00:00Z",
  "input_type": "youtube_url",
  "input_value": "https://www.youtube.com/watch?v=xxxxx",
  "transcript": "full transcript text here...",
  "stt_source": "subtitles",
  "extracted_entities": {
    "brands": ["Samsung", "Sony"],
    "categories": ["Phone Accessories"],
    "specific_products": ["Phone Stand", "Wireless Charger"],
    "sentiment_map": {
      "Phone Stand": "positive",
      "Samsung": "neutral"
    }
  },
  "affiliate_report": {
    "brands": [
      {
        "brand": "Samsung",
        "amazon_listings": [
          "https://amazon.com/samsung-phone-stand"
        ],
        "affiliate_status": "program_found",
        "affiliate_url": "https://www.samsung.com/us/affiliate/",
        "network_name": "Samsung Affiliate Program"
      }
    ],
    "amazon_guide_shown": true
  }
}
```

**Status Values:**
- `pending` - Job queued, not started
- `transcribing` - Extracting speech from video
- `extracting` - Identifying products/brands
- `researching` - Finding affiliate programs
- `complete` - Job finished successfully
- `failed` - Job failed with error

#### GET `/jobs`
List user's recent jobs.

**Headers:** `Authorization: Bearer <token>`

**Query Params:**
- `limit` (default: 20) - Maximum jobs to return

---

### Upload Endpoints

#### POST `/upload`
Upload a video file for processing.

**Headers:** `Authorization: Bearer <token>`, `Content-Type: multipart/form-data`

**Form Data:**
- `file`: Video file (mp4, mov, webm, avi, mkv, flv, wmv)
- Max size: 500MB (configurable)

**Response:** `201 Created`
```json
{
  "upload_id": "uuid",
  "filename": "video.mp4"
}
```

---

## Core Workflows

### 1. YouTube Video Processing

```
User submits YouTube URL
    ↓
backend/routers/jobs.py: create_job()
    ↓
Job created in database with status='pending'
    ↓
Background task: run_full_pipeline()
    ↓
Stage 1: Transcribing
    ├→ Try YouTube subtitles (yt-dlp)
    │   └→ parse_subtitle_file()
    ├→ Fallback: Download audio
    │   └→ download_youtube_audio()
    └→ Transcribe with Whisper
        └→ transcribe_audio()
            ├→ Local Whisper (30s timeout)
            └→ Groq Whisper (fallback)
    ↓
Stage 2: Extracting
    └→ extract_entities()
        ├→ Try LLM extraction
        │   ├→ LM Studio (localhost)
        │   └→ Chutes API (fallback)
        └→ Keyword fallback (if empty)
            └→ _extract_keywords_fallback()
    ↓
Stage 3: Researching
    └→ research_affiliate_opportunities()
        ├→ For each brand:
        │   ├→ Search affiliate program
        │   └→ Search Amazon listings
        └→ For generic products:
            └→ research_generic_products()
    ↓
Job status updated to 'complete'
```

### 2. Entity Extraction with Fallback

```
services/extractor.py: extract_entities()
    ↓
Try LLM extraction (45s timeout)
    ├→ LM Studio (http://localhost:1234/v1)
    └→ Chutes API (fallback)
    ↓
IF LLM returns empty OR fails:
    ↓
    Keyword fallback triggers
    ├→ Search for 20+ product keywords
    │   "phone stand", "case", "cable", etc.
    ├→ Search for 15+ brand keywords
    │   "samsung", "apple", "sony", etc.
    └→ Generate categories from products
        "Phone Accessories", "Computer Accessories"
    ↓
Return ExtractedEntities object
```

---

## Bug Fixes & Applied Patches

### 1. RLS Policy Violation (42501 Error)

**Problem:**
When running jobs from multiple browsers simultaneously, uploads would fail with RLS violation.

**Fix:**
Removed the `uploads.processed` field update that was triggering RLS. The field was not used anywhere.

**Files Modified:**
- `backend/routers/jobs.py` (line 85)
- `backend/routers/upload.py` (line 74)

---

### 2. YouTube URL Variable Name Bug

**Problem:**
Frontend error: `youtube_url is not defined`

**Fix:**
Changed variable name from `youtube_url` to `youtubeUrl` in `frontend/components/VideoInput.tsx`

---

### 3. Windows Console Unicode Encoding Errors

**Problem:**
Backend crashes on Windows with Unicode encoding errors from checkmarks (✓/✗).

**Fix:**
- Replaced all Unicode symbols with ASCII-safe text ([OK]/[ERROR])
- Added UTF-8 wrapper in backend startup

---

### 4. Whisper Timeout Issues

**Problem:**
Local Whisper timing out after 10 seconds with `large-v3` model.

**Fix:**
- Changed model from `large-v3` to `medium`
- Increased timeout from 10s to 30s

---

### 5. Empty Entity Extraction Results

**Problem:**
Jobs completing with empty `extracted_entities` despite transcripts containing product mentions.

**Fix:**
Added keyword fallback when LLM returns empty or fails:
```python
if not specific_products and not categories and not brands:
    print("[WARN] LLM returned empty entities, using keyword fallback")
    specific_products, categories, brands = _extract_keywords_fallback(transcript)
```

**Keyword List:**
- Products: "phone stand", "case", "cable", "charger", "earbuds", etc. (20+ keywords)
- Brands: "samsung", "apple", "sony", "logitech", etc. (15+ brands)

---

### 6. Search Provider Configuration

**Problem:**
DuckDuckGo returns unreliable results for affiliate program searches.

**Fix:**
Made Brave Search the primary provider with DuckDuckGo as fallback.

---

### 7. Email Confirmation Blocking Signups

**Problem:**
Users unable to sign in without email confirmation from Supabase.

**Fix:**
Created auto-confirm email trigger in database to automatically confirm all new users.

---

### 8. Frontend Infinite Loading Issue

**Problem:**
Frontend hanging on loading screen when checking auth status.

**Fix:**
Added 3-second timeout to Supabase `getSession()` call with error handling.

---

## Known Issues & Limitations

### 1. LLM Availability
Both LM Studio and Chutes API currently returning 404 errors. Keyword fallback is handling all extraction successfully.

**To Fix:**
- **LM Studio:** Open http://localhost:1234 and load a model
- **Chutes API:** Update API key and model name in `.env`

---

### 2. Whisper Model Selection
Using `medium` model for speed (4x faster than large-v3). Slight accuracy trade-off.

---

### 3. Generic Product Research
Generic products don't have specific affiliate programs. Returns Amazon search result pages only.

---

## Troubleshooting

### Backend Not Starting

**Port 8000 Already in Use:**
```bash
# Kill process on port 8000
pkill -9 -f "uvicorn"
```

**Import Errors:**
```bash
pip install --force-reinstall supabase pydantic[email]
```

---

### Frontend Stuck Loading

**Check Browser Console (F12):**
- CORS errors → Backend not running
- Network errors → Check API URL in `.env.local`

**Manual Workaround:**
Navigate directly to: `http://localhost:3003/signin`

---

### Jobs Completing with Empty Results

**Check Backend Logs:**
```bash
tail -100 backend.log | grep -E "(EXTRACT|FALLBACK|products|brands)"
```

---

## Development Notes

### Adding New Product Keywords

Edit `backend/services/extractor.py`:
```python
product_keywords = [
    # Add new keywords here
    "your new product keyword",
]
```

Restart backend for changes to take effect.

---

### Testing the Extraction Pipeline

```python
cd H:\nanoclaw\affstash
python -c "
import asyncio
from backend.services.extractor import extract_entities

transcript = '''phone stand is great. I love this Samsung product.'''

async def test():
    result = await extract_entities(transcript)
    print(f'Products: {result.specific_products}')
    print(f'Brands: {result.brands}')

asyncio.run(test())
"
```

---

## License

MIT

---

**Last Updated:** March 1, 2026
**Version:** 1.0.0
**Database:** Supabase Project `snvlvgyktjaniwnlcvzb`
