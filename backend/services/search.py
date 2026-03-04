"""
Web search layer with cascading fallback: DuckDuckGo → Brave Search API.
"""

import asyncio
from typing import List, Literal
from duckduckgo_search import DDGS
from duckduckgo_search.exceptions import RatelimitException, DuckDuckGoSearchException
import httpx
from backend.config import settings
from backend.models.schemas import SearchResult


class SearchUnavailableError(Exception):
    """Raised when all search providers fail."""
    pass


async def search_ddgs(query: str, max_results: int = 5) -> List[SearchResult]:
    """
    Search using DuckDuckGo via ddgs library.

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        List of search results
    """
    try:
        ddgs = DDGS()

        # Run ddgs in thread pool since it's synchronous
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: list(ddgs.text(query, max_results=max_results))
        )

        return [
            SearchResult(
                title=r.get("title", ""),
                url=r.get("link", ""),
                snippet=r.get("body", "")
            )
            for r in results
        ]

    except RatelimitException as e:
        print(f"DuckDuckGo rate limited: {e}")
        raise
    except DuckDuckGoSearchException as e:
        print(f"DuckDuckGo search error: {e}")
        raise
    except Exception as e:
        print(f"DuckDuckGo unexpected error: {e}")
        raise


async def search_brave(query: str, max_results: int = 5) -> List[SearchResult]:
    """
    Search using Brave Search API (fallback).

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        List of search results

    Raises:
        SearchUnavailableError: If Brave API is not configured or fails
    """
    if not settings.brave_api_key:
        raise SearchUnavailableError("Brave API key not configured")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                params={
                    "q": query,
                    "count": max_results,
                    "text_decorations": "false",
                    "search_lang": "en"
                },
                headers={
                    "Accept": "application/json",
                    "Accept-Encoding": "gzip",
                    "X-Subscription-Token": settings.brave_api_key
                }
            )

            if response.status_code != 200:
                print(f"Brave API error: {response.status_code}")
                raise SearchUnavailableError(f"Brave API returned {response.status_code}")

            data = response.json()
            web_results = data.get("web", {}).get("results", [])

            return [
                SearchResult(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("description", "") or r.get("snippet", "")
                )
                for r in web_results
            ]

    except httpx.TimeoutException:
        print("Brave API timed out")
        raise SearchUnavailableError("Brave API timed out")
    except Exception as e:
        print(f"Brave API error: {e}")
        raise SearchUnavailableError(f"Brave API failed: {e}")


async def search(
    query: str,
    max_results: int = 5
) -> List[SearchResult]:
    """
    Search using Brave Search API (DuckDuckGo disabled for testing).

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        List of search results

    Raises:
        SearchUnavailableError: If all search providers fail
    """
    # Skip DuckDuckGo, use Brave directly
    print(f"[INFO] Using Brave Search for: {query}")

    try:
        results = await search_brave(query, max_results)
        print(f"[OK] Brave search returned {len(results)} results")
        return results
    except Exception as brave_error:
        print(f"[ERROR] Brave search failed: {brave_error}")

        # Fallback to DuckDuckGo if Brave fails
        print("[INFO] Falling back to DuckDuckGo...")
        try:
            results = await search_ddgs(query, max_results)
            print(f"[OK] DuckDuckGo search returned {len(results)} results (fallback)")
            return results
        except Exception as ddg_error:
            print(f"[ERROR] DuckDuckGo also failed: {ddg_error}")
            raise SearchUnavailableError("All search providers failed")


async def fetch_page_text(url: str, max_chars: int = 3000) -> str:
    """
    Lightweight URL fetcher. Returns readable plain text.

    Args:
        url: URL to fetch
        max_chars: Maximum characters to return

    Returns:
        Plain text content of the page
    """
    try:
        async with httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "Mozilla/5.0 (compatible; AffiliateAutoPilot/1.0)"}
        ) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Simple HTML tag stripping
            import re
            html = response.text

            # Remove script and style tags
            html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)

            # Remove all HTML tags
            html = re.sub(r'<[^>]+>', ' ', html)

            # Decode HTML entities
            import html as html_module
            html = html_module.unescape(html)

            # Clean up whitespace
            html = re.sub(r'\s+', ' ', html).strip()

            return html[:max_chars]

    except Exception as e:
        print(f"Error fetching page {url}: {e}")
        return ""
