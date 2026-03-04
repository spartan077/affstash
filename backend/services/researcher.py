"""
Affiliate opportunity research orchestrator.
For each brand, searches Amazon and direct affiliate programs.
"""

import asyncio
import re
from typing import List, Dict
from backend.models.schemas import (
    ExtractedEntities,
    BrandResult,
    AffiliateReport,
    SearchResult,
    AffiliateStatus
)
from backend.services.search import search, fetch_page_text
from backend.services.browser_agent import navigate_and_extract
from backend.services.llm import call_llm
from backend.config import settings


async def search_amazon_listings(brand: str, product: str, region: str = "us", max_results: int = 3) -> List[str]:
    """
    Search Amazon for specific product listings in the specified region.
    Uses MULTIPLE query strategies to ensure we find the products.

    Args:
        brand: Brand name
        product: Product name
        region: Region code (us, uk, in, ca, de, au, jp)
        max_results: Maximum number of results

    Returns:
        List of Amazon product URLs (raw, NOT affiliate links)
    """
    from backend.config import settings

    # Get regional Amazon domain
    amazon_domain = settings.regional_amazon_domains.get(region, "amazon.com")

    try:
        # Generate MULTIPLE search query variations for better results
        query_variations = []

        # Strategy 1: Exact match with brand and product
        query_variations.append(f"{brand} {product}")

        # Strategy 2: Just the product (if it includes the brand)
        if brand.lower() not in product.lower():
            query_variations.append(product)

        # Strategy 3: Just the brand + category (extracted from product)
        product_words = product.split()
        if len(product_words) > 2:
            # For "Samsung Galaxy S25 Ultra", try "Samsung Galaxy S25" and "Samsung S25"
            if "ultra" in product.lower():
                query_variations.append(f"{brand} {' '.join(product_words[:-1])}")  # Without "Ultra"
                query_variations.append(f"{brand} {product_words[-2]} {product_words[-1]}")  # Last 2 words

        # Strategy 4: Model number variations (common patterns)
        if any(char.isdigit() for char in product):
            # Extract model-like patterns: S25, 15 Pro, etc.
            import re
            model_patterns = re.findall(r'[A-Z]?\d+\s?[A-Z]+?', product, re.IGNORECASE)
            for pattern in model_patterns[:2]:  # Limit to avoid too many queries
                query_variations.append(f"{brand} {pattern}")

        # Remove duplicates while preserving order
        seen = set()
        query_variations = [x for x in query_variations if not (x in seen or seen.add(x))]

        print(f"[SEARCH] Trying {len(query_variations)} query variations for '{brand} {product}'")

        # Try each query variation until we get results
        all_amazon_urls = []
        for i, query in enumerate(query_variations[:3], 1):  # Try first 3 variations
            full_query = f"{query} site:{amazon_domain}"
            print(f"[SEARCH] Query {i}: '{full_query}'")
            results = await search(full_query, max_results=max_results)
            print(f"[SEARCH] Got {len(results)} raw results")

            # Filter for Amazon URLs from the correct region ONLY
            for r in results:
                url = r.url
                url_lower = url.lower()

                # MUST match the exact regional Amazon domain by parsing the URL
                # Build the expected domain patterns
                expected_patterns = [
                    f"//{amazon_domain}/",
                    f".{amazon_domain}/"
                ]

                # Check if URL matches the exact regional domain
                matches_region = any(pattern in url_lower for pattern in expected_patterns)

                if not matches_region:
                    print(f"  [FILTER] Excluded non-regional URL: {url[:80]}...")
                    continue

                # Exclude AWS/documentation URLs
                if any(exclude in url_lower for exclude in ['docs.aws', 'developer.amazon', 'aws.amazon', 'forums.aws', 's3.', 'ec2.', 'docs.', 'aws-amazon']):
                    print(f"  [FILTER] Excluded AWS/docs URL: {url[:80]}...")
                    continue

                # Clean up URL (remove tracking parameters)
                clean_url = re.sub(r'/ref=[\w-]*', '', url)
                clean_url = re.sub(r'[?&]tag=.*', '', clean_url)

                # Add to results if not already there
                if clean_url not in all_amazon_urls:
                    all_amazon_urls.append(clean_url)
                    print(f"  [OK] Added: {clean_url[:80]}")

                if len(all_amazon_urls) >= max_results:
                    break

            # If we have enough results, stop trying more queries
            if len(all_amazon_urls) >= max_results:
                print(f"[OK] Found {len(all_amazon_urls)} listings, stopping search")
                break

            # Small delay between query variations
            if i < len(query_variations[:3]):
                await asyncio.sleep(0.5)

        print(f"  [OK] Found {len(all_amazon_urls)} total listings on {amazon_domain}")
        return all_amazon_urls[:max_results]  # Return up to max_results

    except Exception as e:
        print(f"Error searching {amazon_domain} for {brand} {product}: {e}")
        return []


async def judge_affiliate_program(url: str, brand: str) -> tuple[AffiliateStatus, str | None, str | None]:
    """
    Judge if a URL is a direct affiliate program or uses a network.

    Args:
        url: URL to check
        brand: Brand name

    Returns:
        Tuple of (status, affiliate_url, network_name)
    """
    try:
        # First, fetch page content
        content = await fetch_page_text(url)

        # Use LLM to analyze
        messages = [
            {
                "role": "system",
                "content": f"""You are analyzing a webpage to determine if {brand} has a direct affiliate program.

Analyze the content and determine:
1. Is this a direct affiliate program signup page for {brand}?
2. Or does {brand} use an affiliate network (Impact, ShareASale, CJ, Rakuten, etc.)?

Return valid JSON only:
{{
  "has_direct_program": true/false,
  "uses_network": true/false,
  "network_name": "network name or null",
  "application_url": "signup URL or null"
}}

No markdown, no explanation."""
            },
            {
                "role": "user",
                "content": f"URL: {url}\n\nPage content:\n{content[:3000]}"
            }
        ]

        result = await call_llm(messages, task_complexity="complex", timeout=30)

        # Parse JSON response
        import json
        # Clean response
        result = result.strip()
        if result.startswith("```"):
            result = result.split("```")[1]
            if result.startswith("json"):
                result = result[4:]
        result = result.strip()

        data = json.loads(result)

        if data.get("has_direct_program"):
            return AffiliateStatus.HAS_DIRECT_PROGRAM, data.get("application_url"), None
        elif data.get("uses_network") and data.get("network_name"):
            return AffiliateStatus.USES_NETWORK, data.get("application_url"), data["network_name"]
        else:
            return AffiliateStatus.NO_PROGRAM_FOUND, None, None

    except Exception as e:
        print(f"Error judging affiliate program for {url}: {e}")
        return AffiliateStatus.NO_PROGRAM_FOUND, None, None


async def find_affiliate_program(brand: str) -> tuple[AffiliateStatus, str | None, str | None]:
    """
    Find affiliate program for a brand using MULTIPLE search strategies.

    Tries different ways companies might name their affiliate programs:
    - "affiliate program"
    - "partner program"
    - "influencer program"
    - "creator program"
    - "associates" (Amazon-specific)

    Args:
        brand: Brand name

    Returns:
        Tuple of (status, affiliate_url, network_name)
    """
    try:
        # MULTIPLE search query variations to find affiliate programs
        search_queries = [
            f'"{brand}" affiliate program',
            f'"{brand}" partner program',
            f'"{brand}" influencer program',
            f'"{brand}" creator program',
            f'"{brand}" associates',
            f'"{brand}" affiliates',
            f'how to join {brand} affiliate program',
            f'{brand}.com affiliate program',
        ]

        print(f"[AFFILIATE] Trying {len(search_queries)} search strategies for {brand}")

        # Try each search query
        for query in search_queries[:5]:  # Try first 5 variations
            print(f"[AFFILIATE] Searching: '{query}'")
            results = await search(query, max_results=3)

            if not results:
                continue

            # Check each result
            for result in results[:2]:  # Check top 2 results per query
                url = result.url
                url_lower = url.lower()

                # Skip obvious non-program pages
                if any(skip in url_lower for skip in ['amazon.com', 'wikipedia.org', 'youtube.com', 'reddit.com', 'twitter.com', 'facebook.com']):
                    continue

                # Skip product pages, blog posts, news articles
                if any(skip in url_lower for skip in ['/product/', '/products/', '/blog/', '/news/', '/review/', '/reviews/']):
                    continue

                print(f"[AFFILIATE] Checking URL: {url[:80]}...")

                # Judge if this is an affiliate program
                status, aff_url, network = await judge_affiliate_program(url, brand)

                if status != AffiliateStatus.NO_PROGRAM_FOUND:
                    print(f"[AFFILIATE] FOUND: {brand} has {status} at {aff_url}")
                    return status, aff_url, network

            # Small delay between searches
            await asyncio.sleep(0.3)

        # If still not found, try browser agent on official site
        print(f"[AFFILIATE] Searches failed, trying browser agent for {brand}")
        try:
            # Find official website
            official_query = f"{brand} official website"
            official_results = await search(official_query, max_results=1)

            if official_results:
                official_url = official_results[0].url

                # Use browser agent to navigate
                goal = f"Find the affiliate, partner, or influencer program link on {brand}'s website. Look for pages about 'affiliates', 'partners', 'influencers', or 'creators' in the footer or navigation."
                agent_result = await navigate_and_extract(official_url, goal, timeout=45)

                if agent_result and agent_result.startswith("http"):
                    # Found a URL
                    print(f"[AFFILIATE] Browser agent found: {agent_result[:80]}...")
                    status, aff_url, network = await judge_affiliate_program(agent_result, brand)
                    if status != AffiliateStatus.NO_PROGRAM_FOUND:
                        print(f"[AFFILIATE] FOUND: {brand} has {status}")
                        return status, aff_url, network

        except Exception as e:
            print(f"[AFFILIATE] Browser agent failed for {brand}: {e}")

        print(f"[AFFILIATE] No program found for {brand}")
        return AffiliateStatus.NO_PROGRAM_FOUND, None, None

    except Exception as e:
        print(f"[AFFILIATE] Error finding affiliate program for {brand}: {e}")
        return AffiliateStatus.NO_PROGRAM_FOUND, None, None


async def research_single_brand(
    brand: str,
    products: List[str],
    sentiment_map: Dict[str, str],
    region: str = "us"
) -> BrandResult:
    """
    Research affiliate opportunities for a single brand.

    Args:
        brand: Brand name
        products: List of products from this brand
        sentiment_map: Sentiment analysis for products/brands
        region: Region code for Amazon domain

    Returns:
        BrandResult with Amazon listings and affiliate program info
    """
    from backend.config import settings

    # Check sentiment - skip if negative
    brand_sentiment = sentiment_map.get(brand, "neutral").lower()
    if brand_sentiment == "negative":
        print(f"⚠ Skipping {brand} due to negative sentiment")
        return BrandResult(
            brand=brand,
            amazon_listings=[],
            affiliate_status=AffiliateStatus.NO_PROGRAM_FOUND,
            affiliate_url=None,
            network_name=None
        )

    amazon_domain = settings.regional_amazon_domains.get(region, "amazon.com")
    print(f"Researching {brand} on {amazon_domain}...")

    # Search Amazon listings for EACH product (not just 2!)
    amazon_listings = []
    for product in products[:5]:  # Up to 5 products per brand
        print(f"[RESEARCH] Searching for {brand} - {product}")
        listings = await search_amazon_listings(brand, product, region, max_results=2)
        amazon_listings.extend(listings)

        # Add small delay to avoid rate limiting
        await asyncio.sleep(0.5)

    # Remove duplicates
    amazon_listings = list(dict.fromkeys(amazon_listings))

    # Find affiliate program
    affiliate_status, affiliate_url, network_name = await find_affiliate_program(brand)

    print(f"  [OK] Found {len(amazon_listings)} Amazon listings, affiliate: {affiliate_status}")

    return BrandResult(
        brand=brand,
        amazon_listings=amazon_listings,
        affiliate_status=affiliate_status,
        affiliate_url=affiliate_url,
        network_name=network_name
    )


async def research_affiliate_opportunities(entities: ExtractedEntities, region: str = "us") -> AffiliateReport:
    """
    Main orchestrator - research affiliate opportunities for all extracted brands.

    Args:
        entities: Extracted entities from transcript
        region: Region code for Amazon domain (us, uk, in, ca, de, au, jp)

    Returns:
        AffiliateReport with results for all brands
    """
    from backend.config import settings
    amazon_domain = settings.regional_amazon_domains.get(region, "amazon.com")
    print(f"[REGION] Searching on {amazon_domain} for region: {region}")

    # If we have brands, research them normally
    if entities.brands:
        return await research_brands(entities, region)

    # If no brands but we have categories or products, search for generic items
    if entities.categories or entities.specific_products:
        return await research_generic_products(entities, region)

    print("No products or categories found in transcript")
    return AffiliateReport(brands=[], amazon_guide_shown=True)


async def research_brands(entities: ExtractedEntities, region: str = "us") -> AffiliateReport:
    """Research when we have specific brands."""
    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(settings.max_concurrent_brand_research)

    async def research_with_semaphore(brand: str) -> BrandResult:
        async with semaphore:
            # Get products for this brand (filter by brand name in product)
            brand_products = [
                p for p in entities.specific_products
                if brand.lower() in p.lower()
            ] or ["products"]  # Fallback if no specific products found

            return await research_single_brand(brand, brand_products, entities.sentiment_map, region)

    # Research all brands concurrently
    print(f"Researching {len(entities.brands)} brands concurrently...")

    brand_results = await asyncio.gather(
        *[research_with_semaphore(brand) for brand in entities.brands],
        return_exceptions=True
    )

    # Filter out any exceptions
    valid_results = []
    for result in brand_results:
        if isinstance(result, Exception):
            print(f"Error in brand research: {result}")
        elif isinstance(result, BrandResult):
            valid_results.append(result)

    print(f"[OK] Research complete: {len(valid_results)} brands processed")

    return AffiliateReport(brands=valid_results, amazon_guide_shown=True)


async def research_generic_products(entities: ExtractedEntities, region: str = "us") -> AffiliateReport:
    """
    Research generic products when no specific brands are mentioned.
    Searches Amazon for product categories and generic product names.
    Uses audience context to generate relevant search terms.
    """
    from backend.config import settings

    amazon_domain = settings.regional_amazon_domains.get(region, "amazon.com")

    print(f"No brands found, searching for {len(entities.categories)} categories and {len(entities.specific_products)} generic products")
    print(f"[REGION] Using Amazon domain: {amazon_domain}")

    # Use video topic and audience to generate better search terms
    topic = entities.video_topic or "tech accessories"
    audience = entities.target_audience or "tech enthusiasts"

    print(f"[AUDIENCE] Target: {audience}")
    print(f"[AUDIENCE] Topic: {topic}")

    # Combine categories and specific products as search terms
    search_terms = list(set(entities.categories + entities.specific_products))

    # Also add topic-related search terms for better Amazon results
    if topic:
        # Extract key phrase from topic
        topic_phrases = [topic]
        # Add audience-specific terms
        if "phone" in topic.lower() or "mobile" in topic.lower():
            topic_phrases.extend(["phone accessories", "mobile accessories"])
        elif "laptop" in topic.lower() or "desk" in topic.lower():
            topic_phrases.extend(["desk accessories", "computer accessories"])

        search_terms.extend(topic_phrases)

    # Deduplicate
    search_terms = list(set(search_terms))

    if not search_terms:
        return AffiliateReport(brands=[], amazon_guide_shown=True)

    print(f"[RESEARCH] Using {len(search_terms)} search terms: {search_terms[:5]}")

    # Create a generic brand result
    generic_results = []

    # Search for ALL terms (up to 10 to avoid overwhelming)
    for term in search_terms[:10]:
        try:
            # Use audience-aware search query with regional Amazon domain
            if entities.video_topic and term.lower() in entities.video_topic.lower():
                # This term is from the topic, make it more specific
                query = f"{entities.video_topic} site:{amazon_domain} best sellers"
            else:
                query = f"{term} site:{amazon_domain}"

            print(f"[RESEARCH] Searching: '{query}' for region '{region}'")
            results = await search(query, max_results=3)
            print(f"[RESEARCH] Got {len(results)} raw results")

            # Extract Amazon URLs from the correct region ONLY
            amazon_urls = []
            for r in results:
                url = r.url
                url_lower = url.lower()

                # MUST match the exact regional Amazon domain by parsing the URL
                expected_patterns = [
                    f"//{amazon_domain}/",
                    f".{amazon_domain}/"
                ]

                # Check if URL matches the exact regional domain
                matches_region = any(pattern in url_lower for pattern in expected_patterns)

                if not matches_region:
                    print(f"  [FILTER] Excluded non-regional URL: {url[:80]}...")
                    continue

                # Exclude AWS/documentation URLs
                if any(exclude in url_lower for exclude in ['docs.aws', 'developer.amazon', 'aws.amazon', 'forums.aws', 's3.', 'ec2.', 'docs.', 'aws-amazon']):
                    print(f"  [FILTER] Excluded docs/AWS URL: {url[:80]}...")
                    continue

                amazon_urls.append(url)

            if amazon_urls:
                generic_results.append(BrandResult(
                    brand=term.title(),  # Use the category as the "brand" name
                    amazon_listings=amazon_urls[:3],  # Limit to 3 URLs
                    affiliate_status=AffiliateStatus.NO_PROGRAM_FOUND,
                    affiliate_url=None,
                    network_name=None
                ))
                print(f"  [OK] Found {len(amazon_urls)} Amazon listings for '{term}'")

            # Small delay to avoid rate limiting
            await asyncio.sleep(0.3)

        except Exception as e:
            print(f"  Error searching for '{term}': {e}")

    print(f"[OK] Generic research complete: {len(generic_results)} product categories found")

    return AffiliateReport(brands=generic_results, amazon_guide_shown=True)
