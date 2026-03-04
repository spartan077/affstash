"""
Browser agent using browser-use library with Playwright.
Invoked only when lightweight fetching is insufficient.
"""

import asyncio
from typing import Optional
from backend.config import settings
from backend.services.llm import call_llm


class BrowserAgentError(Exception):
    """Raised when browser agent fails."""
    pass


async def navigate_and_extract(
    url: str,
    goal: str,
    timeout: int = 60
) -> str:
    """
    Use browser-use agent to navigate a page and extract information.

    Args:
        url: URL to navigate to
        goal: Description of what to find/extract
        timeout: Operation timeout in seconds

    Returns:
        Extracted text/URL or empty string on failure
    """
    try:
        # Import browser-use here to avoid import errors if not installed
        from browser_use import Agent
        from playwright.async_api import async_playwright

        # Create agent with local LLM
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            try:
                # Navigate to URL
                await asyncio.wait_for(
                    page.goto(url, wait_until="domcontentloaded"),
                    timeout=30.0
                )

                # Simple extraction: Look for relevant links or text based on goal
                # This is a simplified implementation for MVP

                if "affiliate" in goal.lower() and "link" in goal.lower():
                    # Look for affiliate program links
                    affiliate_links = await page.query_selector_all(
                        'a[href*="affiliate"], a[href*="partner"], a[href*="referral"]'
                    )

                    if affiliate_links:
                        for link in affiliate_links[:5]:  # Check first 5
                            href = await link.get_attribute('href')
                            text = await link.inner_text()

                            # Return first promising link
                            if href and any(term in text.lower() for term in
                                           ['join', 'sign up', 'apply', 'program', 'register']):
                                # Make absolute URL
                                if href.startswith('/'):
                                    from urllib.parse import urlparse
                                    base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
                                    href = base_url + href
                                return href

                # If no specific link found, use LLM to analyze page content
                content = await page.inner_text('body')
                content = content[:5000]  # Limit content

                messages = [
                    {
                        "role": "system",
                        "content": f"You are analyzing a webpage to: {goal}. "
                                  f"Extract the relevant information and return ONLY the result "
                                  f"(URL, text, or 'not found')."
                    },
                    {
                        "role": "user",
                        "content": f"Page URL: {url}\n\nPage content:\n{content}"
                    }
                ]

                result = await asyncio.wait_for(
                    call_llm(messages, task_complexity="simple", timeout=30),
                    timeout=timeout
                )

                return result

            finally:
                await browser.close()

    except ImportError:
        print("browser-use not installed, skipping browser automation")
        return ""
    except asyncio.TimeoutError:
        print(f"Browser agent timed out after {timeout}s")
        return ""
    except Exception as e:
        print(f"Browser agent error: {e}")
        return ""
