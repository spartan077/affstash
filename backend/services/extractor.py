"""
Entity extraction from transcript using LLM with context-aware audience analysis.
"""

import json
import asyncio
from typing import Dict, List, Tuple
from backend.models.schemas import ExtractedEntities
from backend.services.llm import call_llm_with_json


async def analyze_audience_and_topic(transcript: str) -> Dict[str, str]:
    """
    First pass: Analyze the video to understand target audience and main topic.
    This helps extract relevant products in context.

    Args:
        transcript: Video transcript text

    Returns:
        Dict with 'audience', 'topic', and 'keywords' keys
    """
    # Try to load the detailed prompt from file
    try:
        prompt_path = "backend/prompts/audience_analysis_prompt.md"
        with open(prompt_path, 'r', encoding='utf-8') as f:
            system_prompt = f.read()
        print(f"[PROMPT] Loaded audience analysis prompt from file")
    except Exception as e:
        print(f"[WARN] Could not load audience prompt file: {e}")
        # Fallback to built-in prompt
        system_prompt = """You analyze video transcripts to identify the target audience and main topic.

Return JSON ONLY:
{
  "audience": "Who is watching? (e.g., 'smartphone users', 'gamers', 'content creators')",
  "topic": "What is the video about? (e.g., 'phone stands', 'gaming setup')",
  "keywords": ["main", "product", "keywords"]
}

Rules:
- Audience should be specific (not just 'people')
- Topic should be the main product category discussed
- Keywords should be 5-10 relevant search terms for finding these products"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": f"""Analyze this video transcript and identify:
1. Who is the target audience?
2. What is the main topic/product category?
3. What are the key product keywords?

Transcript:
{transcript[:3000]}...

Return JSON ONLY."""
        }
    ]

    try:
        result = await call_llm_with_json(
            messages=messages,
            task_complexity="simple",
            timeout=20,
            max_retries=1
        )

        audience = result.get("audience", "tech enthusiasts")
        topic = result.get("topic", "tech products")
        keywords = result.get("keywords", [])

        print(f"[AUDIENCE] {audience} | Topic: {topic}")
        print(f"[AUDIENCE] Keywords: {keywords}")

        return {
            "audience": audience,
            "topic": topic,
            "keywords": keywords
        }
    except Exception as e:
        print(f"[WARN] Audience analysis failed: {e}")
        # Default fallback
        return {
            "audience": "tech enthusiasts",
            "topic": "tech accessories",
            "keywords": []
        }


async def extract_entities(transcript: str) -> ExtractedEntities:
    """
    Extract products, brands, categories, and sentiment from transcript.
    Uses audience analysis first to ensure context-aware extraction.

    Args:
        transcript: Video transcript text

    Returns:
        ExtractedEntities with products, brands, categories, and sentiment map
    """
    # Truncate transcript if too long (token limit considerations)
    max_chars = 15000
    if len(transcript) > max_chars:
        transcript = transcript[:max_chars] + "..."

    # STEP 1: Analyze audience and topic
    print("[EXTRACT] Step 1: Analyzing video audience and topic...")
    audience_info = await analyze_audience_and_topic(transcript)

    # STEP 2: Extract entities with context
    print("[EXTRACT] Step 2: Extracting products in context...")

    # Try to load the detailed prompt from file
    try:
        prompt_path = "backend/prompts/entity_extraction_prompt.md"
        with open(prompt_path, 'r', encoding='utf-8') as f:
            entity_prompt = f.read()
        print(f"[PROMPT] Loaded entity extraction prompt from file")
    except Exception as e:
        print(f"[WARN] Could not load entity prompt file: {e}")
        # Fallback to built-in prompt
        entity_prompt = f"""You analyze video transcripts to find products and brands in CONTEXT.

Video Context:
- Target Audience: {audience_info['audience']}
- Main Topic: {audience_info['topic']}

Extract products that are RELEVANT to this video's topic and audience.

IMPORTANT: Only extract products that are actually featured/discussed in the video.
- If the video is about "phone stands", extract: phone stand, desk stand, mobile holder
- DO NOT extract generic terms like "mount" or "holder" unless they're part of the featured product
- DO NOT extract unrelated products just because they're mentioned

Return JSON ONLY:
{{
  "specific_products": ["exact product names featured in video"],
  "categories": ["relevant product categories"],
  "brands": ["brand names mentioned"],
  "sentiment_map": {{"product": "positive/neutral"}}
}}

Rules:
- Be PRECISE - only extract products actually shown/discussed
- Include the topic in product names (e.g., "phone stand" not just "stand")
- Extract brands if mentioned (Sony, Apple, Samsung, etc.)
- Default sentiment to "positive" for recommended products
- Better to miss a product than to include irrelevant ones"""

    messages = [
        {
            "role": "system",
            "content": entity_prompt
        },
        {
            "role": "user",
            "content": f"""This video is about: {audience_info['topic']}
Target audience: {audience_info['audience']}

Extract ONLY the products that are featured/discussed in this video:

{transcript}

Return JSON ONLY."""
        }
    ]

    try:
        result = await call_llm_with_json(
            messages=messages,
            task_complexity="simple",
            timeout=45,
            max_retries=2
        )

        # Validate and construct result
        specific_products = result.get("specific_products", [])
        categories = result.get("categories", [])
        brands = result.get("brands", [])
        sentiment_map = result.get("sentiment_map", {})

        print(f"[EXTRACT] LLM returned: products={len(specific_products)}, categories={len(categories)}, brands={len(brands)}")

        # Deduplicate lists
        specific_products = list(dict.fromkeys(specific_products))
        categories = list(dict.fromkeys(categories))
        brands = list(dict.fromkeys(brands))

        # FALLBACK: If LLM returned empty results, use context-aware keyword extraction
        if not specific_products and not categories and not brands:
            print("[WARN] LLM returned empty entities, using context-aware keyword fallback")
            specific_products, categories, brands = _extract_keywords_fallback(transcript, audience_info)
            print(f"[FALLBACK] Context-aware extraction returned: products={specific_products}")

        entities = ExtractedEntities(
            specific_products=specific_products,
            categories=categories,
            brands=brands,
            sentiment_map=sentiment_map,
            target_audience=audience_info.get('audience'),
            video_topic=audience_info.get('topic')
        )

        print(f"[OK] Extracted {len(brands)} brands, {len(specific_products)} products")
        print(f"  Brands: {', '.join(brands)}")
        print(f"  Products: {', '.join(specific_products[:5])}")
        print(f"  Audience: {audience_info.get('audience')} | Topic: {audience_info.get('topic')}")

        return entities

    except Exception as e:
        print(f"Error extracting entities: {e}")
        # Fallback to context-aware keyword extraction on error
        print("[WARN] Using context-aware keyword fallback due to error")
        specific_products, categories, brands = _extract_keywords_fallback(transcript, audience_info)
        return ExtractedEntities(
            specific_products=specific_products,
            categories=categories,
            brands=brands,
            sentiment_map={},
            target_audience=audience_info.get('audience'),
            video_topic=audience_info.get('topic')
        )


def _extract_keywords_fallback(transcript: str, audience_info: Dict[str, str]) -> Tuple[List[str], List[str], List[str]]:
    """
    Context-aware keyword extraction when LLM fails or returns empty results.
    Filters products based on the video's topic and audience.
    STRICT: Only multi-word product terms, no single words.
    """
    topic = audience_info.get('topic', '').lower()
    audience_keywords = [k.lower() for k in audience_info.get('keywords', [])]

    print(f"[FALLBACK] Video topic: '{topic}'")
    print(f"[FALLBACK] Audience keywords: {audience_keywords}")

    # Context-aware product keywords - ALL multi-word only
    product_keywords_map = {
        'phone': ['phone stand', 'smartphone stand', 'phone holder', 'mobile stand', 'phone case'],
        'smartphone': ['smartphone stand', 'phone holder', 'mobile stand'],
        'mobile': ['mobile stand', 'phone holder', 'mobile holder'],
        'tablet': ['tablet stand', 'ipad stand', 'tablet holder'],
        'ipad': ['ipad stand', 'tablet stand'],
        'laptop': ['laptop stand', 'laptop holder', 'desk stand'],
        'computer': ['desk stand', 'monitor stand', 'computer accessories'],
        'gaming': ['gaming accessories', 'gaming headset', 'gaming setup'],
        'desk': ['desk stand', 'desk organizer', 'desk accessories'],
        'charger': ['wireless charger', 'phone charger', 'usb charger'],
        'audio': ['earbuds', 'headphones', 'bluetooth speaker'],
        'camera': ['webcam stand', 'tripod stand', 'camera mount'],
        'keyboard': ['mechanical keyboard', 'keyboard stand'],
        'mouse': ['mouse pad', 'wireless mouse'],
    }

    # Select relevant keyword groups based on topic
    relevant_keywords = []
    topic_lower = topic.lower()

    for key, keywords in product_keywords_map.items():
        if key in topic_lower or any(keyword in topic_lower for keyword in keywords):
            relevant_keywords.extend(keywords)
            print(f"[FALLBACK] Including keyword group: {key}")

    # Also include audience-specific keywords if available
    if audience_keywords:
        relevant_keywords.extend([f"{k} stand" for k in audience_keywords if 'stand' in k.lower()])
        relevant_keywords.extend([f"{k} accessories" for k in audience_keywords])

    # Remove duplicates
    relevant_keywords = list(set(relevant_keywords))

    # Brand keywords (always check for brands)
    brand_keywords = [
        "samsung", "apple", "sony", "lg", "google",
        "microsoft", "dell", "hp", "lenovo", "asus",
        "logitech", "anker", "belkin", "tp-link", "amazon basics"
    ]

    transcript_lower = transcript.lower()

    # Find products using context-aware keywords
    found_products = []
    for keyword in relevant_keywords:
        if keyword in transcript_lower:
            found_products.append(keyword.title())

    # Find brands
    found_brands = []
    for brand in brand_keywords:
        if brand.lower() in transcript_lower:
            found_brands.append(brand.title())

    # Generate categories based on topic and found products
    categories = []
    if found_products:
        # Use topic to generate category
        if any(x in topic_lower for x in ['phone', 'mobile', 'smartphone']):
            categories.append("Phone Accessories")
        elif any(x in topic_lower for x in ['laptop', 'computer', 'desk']):
            categories.append("Computer Accessories")
        elif any(x in topic_lower for x in ['tablet', 'ipad']):
            categories.append("Tablet Accessories")
        elif any(x in topic_lower for x in ['gaming', 'gamer']):
            categories.append("Gaming Accessories")
        else:
            categories.append("Tech Accessories")

    print(f"[FALLBACK] Found {len(found_products)} relevant products, {len(found_brands)} brands")
    if found_products:
        print(f"[FALLBACK] Products: {', '.join(found_products)}")

    return found_products[:5], list(set(categories)), list(set(found_brands))
