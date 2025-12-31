"""Compliance utilities: robots.txt, whitelist, and blocklist management."""
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
from typing import Set, Optional

# Whitelist of domains allowed for lyrics scraping (only for licensed use)
DOMAIN_WHITELIST: Set[str] = set()

# Blocklist of domains that should never be scraped
BLOCKLIST: Set[str] = {
    "genius.com",  # Only URL search allowed, no lyrics
    "azlyrics.com",
    "lyrics.com",
    "metrolyrics.com",
    "songlyrics.com",
}


def robots_allows(url: str, user_agent: str = "Mozilla/5.0") -> bool:
    """
    Check if robots.txt allows access to the URL.
    
    Args:
        url: Full URL to check
        user_agent: User agent string
        
    Returns:
        True if allowed, False otherwise
    """
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        
        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        
        return rp.can_fetch(user_agent, url)
    except Exception:
        # If robots.txt check fails, default to False (conservative)
        return False


def is_blocked(domain: str) -> bool:
    """
    Check if a domain is in the blocklist.
    
    Args:
        domain: Domain name (e.g., "genius.com")
        
    Returns:
        True if blocked, False otherwise
    """
    domain_lower = domain.lower().strip()
    return domain_lower in BLOCKLIST


def is_whitelisted(domain: str) -> bool:
    """
    Check if a domain is in the whitelist (for licensed scraping).
    
    Args:
        domain: Domain name
        
    Returns:
        True if whitelisted, False otherwise
    """
    domain_lower = domain.lower().strip()
    return domain_lower in DOMAIN_WHITELIST

