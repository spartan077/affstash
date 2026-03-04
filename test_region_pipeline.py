"""
Test script to trace region through the entire pipeline.
"""
import asyncio
import sys
sys.path.insert(0, '/h/nanoclaw/affstash')

from backend.services.researcher import (
    search_amazon_listings,
    research_affiliate_opportunities,
    research_generic_products
)
from backend.models.schemas import ExtractedEntities

async def test_search_listings():
    """Test the search_amazon_listings function directly."""
    print("=" * 60)
    print("TEST 1: search_amazon_listings with region='in'")
    print("=" * 60)

    results = await search_amazon_listings(
        brand="Generic",
        product="phone stand",
        region="in",
        max_results=5
    )

    print(f"\nResults ({len(results)} URLs):")
    for url in results:
        print(f"  - {url}")

    # Check domains
    amazon_in = [u for u in results if 'amazon.in' in u.lower()]
    amazon_com = [u for u in results if 'amazon.com' in u.lower()]

    print(f"\nDomain breakdown:")
    print(f"  amazon.in: {len(amazon_in)}")
    print(f"  amazon.com: {len(amazon_com)}")

    if amazon_com:
        print("\nERROR: Found amazon.com URLs in results!")
        for url in amazon_com:
            print(f"  {url}")

    return len(amazon_com) == 0  # Return True if test passed


async def test_research_generic():
    """Test the research_generic_products function directly."""
    print("\n" + "=" * 60)
    print("TEST 2: research_generic_products with region='in'")
    print("=" * 60)

    entities = ExtractedEntities(
        specific_products=["phone stand", "mobile holder"],
        categories=["phone accessories"],
        brands=[],
        sentiment_map={},
        target_audience="smartphone users",
        video_topic="phone stands"
    )

    report = await research_generic_products(entities, region="in")

    print(f"\nReport brands ({len(report.brands)}):")
    for brand_result in report.brands:
        print(f"\n  Brand: {brand_result.brand}")
        print(f"  Listings ({len(brand_result.amazon_listings)}):")
        for url in brand_result.amazon_listings[:3]:
            print(f"    - {url}")

    # Check all URLs
    all_urls = []
    for brand_result in report.brands:
        all_urls.extend(brand_result.amazon_listings)

    amazon_in = [u for u in all_urls if 'amazon.in' in u.lower()]
    amazon_com = [u for u in all_urls if 'amazon.com' in u.lower()]

    print(f"\nAll URLs breakdown:")
    print(f"  Total: {len(all_urls)}")
    print(f"  amazon.in: {len(amazon_in)}")
    print(f"  amazon.com: {len(amazon_com)}")

    if amazon_com:
        print("\nERROR: Found amazon.com URLs in report!")
        for url in amazon_com[:3]:
            print(f"  {url}")

    return len(amazon_com) == 0  # Return True if test passed


async def main():
    """Run all tests."""
    print("\nREGION PIPELINE TEST SUITE\n")

    test1_passed = await test_search_listings()
    test2_passed = await test_research_generic()

    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Test 1 (search_amazon_listings): {'PASSED' if test1_passed else 'FAILED'}")
    print(f"Test 2 (research_generic_products): {'PASSED' if test2_passed else 'FAILED'}")

    if test1_passed and test2_passed:
        print("\nAll tests passed! Region filtering is working correctly.")
        return 0
    else:
        print("\nSome tests failed! Region filtering has issues.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
