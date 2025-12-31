"""
Example configuration for licensed lyrics sites.

⚠️ IMPORTANT: Only add domains you have explicit permission to scrape.
This is a template - customize for your licensed sources.
"""

SITES = {
    # Example structure (DO NOT USE - this is just a template)
    "your-licensed-lyrics.com": {
        "base_url": "https://your-licensed-lyrics.com",
        "build_search_url": lambda q: f"https://your-licensed-lyrics.com/search?q={q}",
        "search_wait_for": ".song-card",
        "result_selector": ".song-card a.title",
        "lyrics_wait_for": "div.lyrics",
        "lyrics_selector": "div.lyrics"
    }
}

# Instructions:
# 1. Replace "your-licensed-lyrics.com" with your actual licensed domain
# 2. Update selectors based on the site's HTML structure
# 3. Add the domain to DOMAIN_WHITELIST in src/utils/compliance.py
# 4. Ensure you have permission to scrape the site
# 5. Test with a small sample before running full automation

