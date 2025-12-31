"""Excel reading, text cleaning, and safe filename utilities."""
import pandas as pd
import re
from pathlib import Path
from typing import Optional


def read_excel(path: str, sheet: int = 0) -> pd.DataFrame:
    """
    Read Excel file and return DataFrame.
    
    Args:
        path: Path to Excel file
        sheet: Sheet index (0-based) or sheet name
        
    Returns:
        DataFrame with song data
    """
    return pd.read_excel(path, sheet_name=sheet)


def clean_text(s: str) -> str:
    """
    Clean text by removing extra whitespace and normalizing.
    
    Args:
        s: Input string
        
    Returns:
        Cleaned string
    """
    if not isinstance(s, str):
        return ""
    # Remove extra whitespace
    s = re.sub(r'\s+', ' ', s.strip())
    return s


def safe_filename(title: str, artist: str, max_length: int = 200) -> str:
    """
    Create a safe filename from title and artist.
    
    Args:
        title: Song title
        artist: Artist name(s)
        max_length: Maximum filename length
        
    Returns:
        Safe filename string (without extension)
    """
    # Clean inputs
    title = clean_text(str(title) if title else "Unknown")
    artist = clean_text(str(artist) if artist else "Unknown")
    
    # Combine
    filename = f"{artist} - {title}"
    
    # Remove invalid filename characters
    invalid_chars = r'[<>:"/\\|?*]'
    filename = re.sub(invalid_chars, '_', filename)
    
    # Remove leading/trailing dots and spaces
    filename = filename.strip('. ')
    
    # Truncate if too long
    if len(filename) > max_length:
        filename = filename[:max_length].rstrip()
    
    return filename if filename else "Unknown_Song"

