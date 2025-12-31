"""Fuzzy matching utilities for song title and artist matching."""
import re
from rapidfuzz import fuzz
from typing import Tuple, List
from unidecode import unidecode


def norm(s: str) -> str:
    """
    Normalize string for comparison: lowercase, remove accents, remove special chars.
    
    Args:
        s: Input string
        
    Returns:
        Normalized string
    """
    if not isinstance(s, str):
        return ""
    # Remove accents
    s = unidecode(s)
    # Lowercase
    s = s.lower()
    # Remove special characters except spaces
    s = re.sub(r'[^\w\s]', '', s)
    # Normalize whitespace
    s = re.sub(r'\s+', ' ', s.strip())
    return s


def clean_title(title: str) -> str:
    """
    Clean song title by removing common suffixes and prefixes.
    
    Removes:
    - (From "Movie Name")
    - [Live]
    - Official Video
    - (Official Audio)
    - etc.
    
    Args:
        title: Raw song title
        
    Returns:
        Cleaned title
    """
    if not isinstance(title, str):
        return ""
    
    # Remove (From "...")
    title = re.sub(r'\(From\s+["\'].*?["\']\)', '', title, flags=re.IGNORECASE)
    # Remove [Live], [Official], etc.
    title = re.sub(r'\[.*?\]', '', title)
    # Remove (Official Video), (Official Audio), etc.
    title = re.sub(r'\(Official\s+(Video|Audio|Lyric|Lyrics?)\)', '', title, flags=re.IGNORECASE)
    # Remove - Official Video, etc.
    title = re.sub(r'\s*-\s*Official\s+(Video|Audio|Lyric|Lyrics?)', '', title, flags=re.IGNORECASE)
    # Remove extra whitespace
    title = re.sub(r'\s+', ' ', title.strip())
    
    return title


def clean_artists(artists: str) -> List[str]:
    """
    Split and clean artist names from a string.
    
    Handles separators: ; , & feat. ft. featuring
    
    Args:
        artists: Artist string (e.g., "Artist1; Artist2, Artist3 & Artist4")
        
    Returns:
        List of cleaned artist names
    """
    if not isinstance(artists, str):
        return []
    
    # Split by common separators
    separators = r'[;,&]|\bfeat\.?\b|\bft\.?\b|\bfeaturing\b'
    parts = re.split(separators, artists, flags=re.IGNORECASE)
    
    # Clean each part
    cleaned = []
    for part in parts:
        part = part.strip()
        if part:
            cleaned.append(part)
    
    return cleaned if cleaned else [artists.strip()]


def score_candidate(
    target_title: str,
    target_artists: List[str],
    candidate_text: str,
    title_weight: float = 0.65,
    artist_weight: float = 0.35
) -> float:
    """
    Score a candidate result against target title and artists.
    
    Args:
        target_title: Cleaned target song title
        target_artists: List of target artist names
        candidate_text: Full text from search result (title + artist)
        title_weight: Weight for title match (default 0.65)
        artist_weight: Weight for artist match (default 0.35)
        
    Returns:
        Score between 0-100
    """
    # Normalize inputs
    target_title_norm = norm(target_title)
    candidate_norm = norm(candidate_text)
    
    # Score title match
    title_score = fuzz.partial_ratio(target_title_norm, candidate_norm)
    
    # Score artist match (best match among all artists)
    artist_score = 0.0
    if target_artists:
        for artist in target_artists:
            artist_norm = norm(artist)
            score = fuzz.partial_ratio(artist_norm, candidate_norm)
            artist_score = max(artist_score, score)
    else:
        artist_score = 50.0  # Neutral if no artist provided
    
    # Weighted combination
    final_score = (title_weight * title_score) + (artist_weight * artist_score)
    
    return final_score

