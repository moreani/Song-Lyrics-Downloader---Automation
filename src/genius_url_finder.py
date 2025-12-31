"""Genius URL Finder: Search Genius.com and save song URLs with lyrics extraction."""
import argparse
import sys
import logging
import pandas as pd
from pathlib import Path
from time import sleep
import random
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.io_helpers import read_excel, safe_filename
from src.utils.fuzzy import clean_title, clean_artists, score_candidate
from src.utils.browser import new_context
from src.utils.compliance import robots_allows
from src.utils.logger import setup_logger


def human_delay(min_seconds: float = 0.0, max_seconds: float = 0.0):
    """
    Add a random human-like delay (disabled for speed).
    
    Args:
        min_seconds: Minimum delay in seconds (ignored)
        max_seconds: Maximum delay in seconds (ignored)
    """
    # Delays disabled for faster processing
    pass


def extract_lyrics_from_page(page, logger=None) -> str:
    """
    Extract lyrics text from the Genius lyrics page.
    
    Args:
        page: Playwright page object (on lyrics page)
        logger: Logger instance (optional)
        
    Returns:
        Extracted lyrics text as string
    """
    try:
        if logger:
            logger.debug("Extracting lyrics from page")
        
        # Get ALL lyrics containers (Genius splits lyrics across multiple [data-lyrics-container] divs)
        lyrics_text = ""
        
        try:
            # Use JavaScript to extract ALL lyrics containers
            lyrics_text = page.evaluate('''
                () => {
                    // Get all lyrics containers (NOT just the first one)
                    let containers = document.querySelectorAll('[data-lyrics-container]');
                    
                    if (containers.length > 0) {
                        let allLyrics = [];
                        for (let container of containers) {
                            let text = container.innerText || container.textContent;
                            if (text && text.trim()) {
                                allLyrics.push(text.trim());
                            }
                        }
                        return allLyrics.join('\\n\\n');
                    }
                    return '';
                }
            ''')
            
            if lyrics_text and len(lyrics_text.strip()) > 50:
                if logger:
                    logger.debug(f"Found lyrics from {lyrics_text.count('[Verse')} verse sections using [data-lyrics-container]")
                return lyrics_text.strip()
        except Exception as e:
            if logger:
                logger.debug(f"Container extraction failed: {e}")
        
        # Fallback: Try to find lyrics by looking for common patterns (more efficient)
        if not lyrics_text or len(lyrics_text.strip()) < 50:
            try:
                # Find all lyrics by collecting all [Verse], [Chorus], etc. sections
                # This handles cases where ads are interspersed between lyrics
                result = page.evaluate('''
                    () => {
                        // Find main content area (where lyrics are)
                        let mainContent = document.querySelector('main, [role="main"], .main-content, #main-content');
                        let searchArea = mainContent || document.body;
                        
                        // Collect all text sections that contain lyrics markers
                        // Don't limit to first 100 - get ALL lyrics sections
                        let allElements = Array.from(searchArea.querySelectorAll('div, p'));
                        let fullLyrics = [];
                        
                        for (let el of allElements) {
                            let text = el.innerText || el.textContent;
                            
                            // Check if this element contains lyrics (verse/chorus/bridge/etc)
                            if (text && (
                                text.includes('[Verse') ||
                                text.includes('[Chorus') ||
                                text.includes('[Bridge') ||
                                text.includes('[Intro') ||
                                text.includes('[Outro') ||
                                text.includes('[Hook') ||
                                text.includes('[Pre-Chorus') ||
                                text.includes('[Refrain')
                            )) {
                                fullLyrics.push(text.trim());
                            }
                        }
                        
                        // If we found multiple lyrics sections, combine them
                        if (fullLyrics.length > 0) {
                            return fullLyrics.join('\\n\\n');
                        }
                        
                        // Alternative: Look for large text blocks with multiple lines
                        let largeBlocks = [];
                        for (let el of allElements) {
                            let text = el.innerText || el.textContent;
                            // Look for blocks with 200+ chars and multiple lines (likely lyrics)
                            if (text && text.length > 200 && text.split('\\n').length > 5) {
                                // Exclude common ad/nav text patterns
                                if (!text.includes('Sign up') && 
                                    !text.includes('Subscribe') && 
                                    !text.includes('Advertisement') &&
                                    !text.includes('Learn more') &&
                                    !text.includes('Cookie') &&
                                    !text.includes('terms')) {
                                    largeBlocks.push(text);
                                }
                            }
                        }
                        
                        // Return the longest block (most likely the full lyrics)
                        if (largeBlocks.length > 0) {
                            return largeBlocks.sort((a, b) => b.length - a.length)[0];
                        }
                        return '';
                    }
                ''')
                
                if result and len(result.strip()) > 50:
                    lyrics_text = result
                    if logger:
                        logger.debug("Found lyrics using comprehensive pattern matching")
            except Exception as e:
                if logger:
                    logger.debug(f"Pattern matching failed: {e}")
        
        if lyrics_text:
            # Clean up the lyrics text
            lyrics_text = lyrics_text.strip()
            if logger:
                logger.info(f"Extracted {len(lyrics_text)} characters of lyrics")
        else:
            if logger:
                logger.warning("Could not extract lyrics text from page")
        
        return lyrics_text
        
    except Exception as e:
        if logger:
            logger.error(f"Error extracting lyrics: {e}", exc_info=True)
        return ""


def take_full_page_screenshot(page, url, logger=None) -> str:
    """
    Take a full page screenshot of the lyrics page.
    Ensures full page is scrolled and loaded before taking screenshot.
    
    Args:
        page: Playwright page object
        url: Current page URL (for filename)
        logger: Logger instance (optional)
        
    Returns:
        Path to saved screenshot file
    """
    try:
        if logger:
            logger.debug("Taking full page screenshot")
        
        # Ensure we're at the top of the page
        page.evaluate('window.scrollTo(0, 0)')
        human_delay(0.3, 0.5)
        
        # Get full page height
        page_height = page.evaluate('document.body.scrollHeight')
        viewport_height = page.evaluate('window.innerHeight')
        
        if logger:
            logger.debug(f"Page height: {page_height}px, Viewport: {viewport_height}px")
        
        # Scroll through entire page to trigger lazy loading and ensure all content loads
        # This is important for pages with lazy-loaded ads and content
        scroll_position = 0
        scroll_increment = viewport_height * 0.6  # Smaller increments to ensure all content loads
        max_scrolls = 100  # Increased safety limit
        
        no_change_count = 0
        last_height = 0
        
        while no_change_count < 5:  # Continue until height doesn't change for 5 scrolls
            scroll_position += scroll_increment
            page.evaluate(f'window.scrollTo(0, {scroll_position})')
            human_delay(0.4, 0.7)  # Wait longer for content to load
            
            # Check current page height (may grow with lazy loading)
            current_height = page.evaluate('document.body.scrollHeight')
            
            # If we've scrolled past the bottom, we're done
            if scroll_position >= current_height - 100:
                break
            
            # If height hasn't changed, increment counter
            if current_height == last_height:
                no_change_count += 1
            else:
                no_change_count = 0  # Reset if height changed
                last_height = current_height
        
        # Scroll back to top
        page.evaluate('window.scrollTo(0, 0)')
        human_delay(0.5, 1.0)  # Wait for page to settle
        
        # Create screenshots directory
        screenshots_dir = Path("screenshots")
        screenshots_dir.mkdir(exist_ok=True)
        
        # Generate filename from URL
        url_part = url.replace("https://genius.com/", "").replace("/", "_").replace("-", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{url_part}_{timestamp}.png"
        screenshot_path = screenshots_dir / filename
        
        # Take full page screenshot
        page.screenshot(path=str(screenshot_path), full_page=True)
        
        if logger:
            logger.info(f"Screenshot saved: {screenshot_path}")
        
        return str(screenshot_path)
        
    except Exception as e:
        if logger:
            logger.error(f"Error taking screenshot: {e}", exc_info=True)
        return ""


def human_scroll(page, logger=None):
    """
    Simulate human-like scrolling behavior.
    
    Args:
        page: Playwright page object
        logger: Logger instance (optional)
    """
    try:
        # Random scroll down a bit (like human reading)
        scroll_amount = random.randint(100, 400)
        page.evaluate(f"window.scrollBy(0, {scroll_amount})")
        human_delay(0.3, 0.8)
        
        # Sometimes scroll back up a bit
        if random.random() < 0.3:
            scroll_back = random.randint(50, 200)
            page.evaluate(f"window.scrollBy(0, -{scroll_back})")
            human_delay(0.2, 0.5)
    except Exception:
        pass


def search_genius(page, query: str, max_results: int = 8, logger=None) -> list:
    """
    Search Genius.com using direct URL-based search (more reliable).
    
    Args:
        page: Playwright page object
        query: Search query string
        max_results: Maximum number of results to collect
        logger: Logger instance (optional)
        
    Returns:
        List of (result_text, result_url, lyrics_text, screenshot_path) tuples
    """
    from urllib.parse import quote_plus
    
    if logger:
        logger.debug(f"Searching Genius.com with query: {query}")
    
    try:
        # Use direct URL search - more reliable than homepage search
        search_url = f"https://genius.com/search?q={quote_plus(query)}"
        
        if logger:
            logger.debug(f"Navigating to search URL: {search_url}")
        
        # Human-like delay before navigation
        human_delay(0.5, 1.5)
        
        # Navigate to search page
        page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        
        # Wait for JavaScript to render - Genius uses React/dynamic rendering
        human_delay(3.0, 5.0)
        
        # Try to wait for search results using multiple strategies
        if logger:
            logger.debug("Waiting for search results to render...")
        
        # Check if we got search results
        current_url = page.url
        if logger:
            logger.debug(f"Current URL after navigation: {current_url}")
        
        # Strategy 1: Wait for song links to appear
        try:
            page.wait_for_selector('a[href*="/songs/"]', timeout=15000, state="attached")
            if logger:
                logger.debug("Song links found")
        except Exception as e:
            if logger:
                logger.debug(f"Initial song link selector timeout: {e}")
            # Wait longer for JavaScript to render
            human_delay(3.0, 5.0)
        
        # Strategy 2: Scroll to trigger lazy loading
        try:
            page.evaluate('window.scrollBy(0, 300)')
            human_delay(1.0, 1.5)
        except Exception:
            pass
        
        # Debug: Check what's on the page
        if logger:
            try:
                link_count = len(page.query_selector_all('a[href*="/songs/"]'))
                logger.debug(f"Found {link_count} song links on page")
            except:
                pass
        
        # Step 3: Find TOP RESULT or first song
        if logger:
            logger.debug("Looking for first song result")
        
        top_result_url = None
        top_result_text = None
        
        # Try to find first mini_card (most reliable selector on current Genius)
        # Note: Genius uses .mini_card for search results, not /songs/ in href
        try:
            first_song = page.query_selector('a.mini_card')
            if first_song:
                href = first_song.get_attribute('href')
                if href:
                    # Normalize URL (should already be full URL)
                    if href.startswith('/'):
                        top_result_url = f"https://genius.com{href}"
                    elif not href.startswith('http'):
                        top_result_url = f"https://genius.com/{href.lstrip('/')}"
                    else:
                        top_result_url = href
                    
                    # Get text (title + subtitle)
                    try:
                        title_elem = first_song.query_selector('.mini_card-title')
                        subtitle_elem = first_song.query_selector('.mini_card-subtitle')
                        
                        title = title_elem.inner_text().strip() if title_elem else ""
                        subtitle = subtitle_elem.inner_text().strip() if subtitle_elem else ""
                        
                        if title and subtitle:
                            top_result_text = f"{title} - {subtitle}"
                        elif title:
                            top_result_text = title
                        else:
                            top_result_text = first_song.inner_text().strip()
                    except:
                        top_result_text = first_song.inner_text().strip() or "Song"
                    
                    if logger:
                        logger.info(f"Found first result: {top_result_text} -> {top_result_url}")
        except Exception as e:
            if logger:
                logger.debug(f"Failed to get first mini_card: {e}")
            pass
        
        if not top_result_url:
            if logger:
                logger.warning(f"No search results found for query: {query}")
            return []
        
        # Human-like delay before navigating to result
        human_delay(0.5, 1.5)
        
        # Navigate to the song page
        if logger:
            logger.info(f"Opening song page: {top_result_url}")
        
        page.goto(top_result_url, wait_until="domcontentloaded", timeout=30000)
        
        # Wait for lyrics page to load
        human_delay(2.0, 3.5)
        
        # Try to wait for lyrics container
        try:
            page.wait_for_selector('[data-lyrics-container], .lyrics, [class*="Lyrics"]', timeout=10000)
            if logger:
                logger.debug("Lyrics container found")
        except Exception:
            if logger:
                logger.debug("Lyrics container selector timeout - continuing anyway")
        
        # Extract lyrics from page
        lyrics_text = ""
        try:
            lyrics_text = extract_lyrics_from_page(page, logger)
        except Exception as e:
            if logger:
                logger.debug(f"Could not extract lyrics: {e}")
        
        # Take screenshot
        screenshot_path = ""
        try:
            screenshot_path = take_full_page_screenshot(page, top_result_url, logger)
        except Exception as e:
            if logger:
                logger.debug(f"Could not take screenshot: {e}")
        
        final_url = page.url
        
        if logger:
            logger.info(f"Successfully loaded song page: {final_url}")
        
        # Return in expected format
        return [(top_result_text or "Song", final_url, lyrics_text, screenshot_path)]
    
    except PlaywrightTimeoutError as e:
        if logger:
            logger.error(f"Timeout error searching Genius.com for '{query}': {e}")
        return []
    except Exception as e:
        error_msg = f"Search error for '{query}': {str(e)}"
        if logger:
            logger.error(error_msg, exc_info=True)
        print(f"  ⚠️  Search error: {e}")
        return []


def find_best_match(
    title: str,
    artists: list,
    candidates: list,
    min_score: float = 70.0
) -> tuple:
    """
    Find best matching candidate from search results.
    
    Args:
        title: Cleaned song title
        artists: List of artist names
        candidates: List of (text, url, ...) tuples (handles both old and new format)
        min_score: Minimum score threshold
        
    Returns:
        (url, score) tuple or (None, 0) if no match
    """
    if not candidates:
        return (None, 0.0)
    
    best_url = None
    best_score = 0.0
    
    for candidate in candidates:
        # Handle both old format (text, url) and new format (text, url, lyrics, screenshot)
        if len(candidate) >= 2:
            candidate_text = candidate[0]
            candidate_url = candidate[1]
        else:
            continue
        
        score = score_candidate(title, artists, candidate_text)
        if score > best_score:
            best_score = score
            best_url = candidate_url
    
    if best_score >= min_score:
        return (best_url, best_score)
    
    return (None, best_score)


def save_song_file(output_dir: Path, title: str, artist: str, genius_url: str, lyrics_text: str = "", screenshot_path: str = "", logger=None):
    """
    Save song information to a .txt file with lyrics and screenshot info.
    
    Args:
        output_dir: Output directory path
        title: Song title
        artist: Artist name(s)
        genius_url: Genius song URL
        lyrics_text: Extracted lyrics text (optional)
        screenshot_path: Path to screenshot file (optional)
        logger: Logger instance (optional)
    """
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = safe_filename(title, artist) + ".txt"
        filepath = output_dir / filename
        
        content = f"Title: {title}\n"
        content += f"Artist(s): {artist}\n"
        content += f"Genius URL: {genius_url}\n"
        
        if screenshot_path:
            content += f"Screenshot: {screenshot_path}\n"
        
        if lyrics_text:
            content += f"\n{'='*60}\n"
            content += f"LYRICS:\n"
            content += f"{'='*60}\n\n"
            content += lyrics_text
            content += f"\n\n{'='*60}\n"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        success_msg = f"Saved song file: {filename} (URL: {genius_url})"
        if lyrics_text:
            success_msg += f" with {len(lyrics_text)} chars of lyrics"
        if screenshot_path:
            success_msg += f" and screenshot"
        
        if logger:
            logger.info(success_msg)
        print(f"  ✓ SAVED → {filename}" + (f" (with lyrics)" if lyrics_text else ""))
    except Exception as e:
        error_msg = f"Failed to save file for '{title}' by '{artist}': {str(e)}"
        if logger:
            logger.error(error_msg, exc_info=True)
        print(f"  ❌ ERROR saving file: {e}")
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Search Genius.com for songs and save URLs (no lyrics)"
    )
    parser.add_argument(
        '--input',
        default='Song Lyrics Download Template.xlsx',
        help='Excel file path'
    )
    parser.add_argument(
        '--sheet',
        default=0,
        help='Sheet index or name (default: 0)'
    )
    parser.add_argument(
        '--title-col',
        default='track_name',
        help='Column name for song title (default: track_name)'
    )
    parser.add_argument(
        '--artist-col',
        default='artist_names',
        help='Column name for artist(s) (default: artist_names)'
    )
    parser.add_argument(
        '--album-col',
        default='album_name',
        help='Column name for album name (default: album_name)'
    )
    parser.add_argument(
        '--output-dir',
        default='genius_urls_txt',
        help='Output directory for .txt files (default: genius_urls_txt)'
    )
    parser.add_argument(
        '--timeout-ms',
        type=int,
        default=30000,
        help='Page timeout in milliseconds (default: 30000)'
    )
    parser.add_argument(
        '--pause-seconds',
        type=float,
        default=2.0,
        help='Base delay between songs in seconds (default: 2.0, adds random 0.5-2s for human-like behavior)'
    )
    parser.add_argument(
        '--max-rows',
        type=int,
        default=None,
        help='Limit number of rows to process (for testing)'
    )
    parser.add_argument(
        '--headful',
        action='store_true',
        help='Show browser window (default: headless)'
    )
    parser.add_argument(
        '--log-file',
        default=None,
        help='Path to log file (default: logs/lyrics_automation_TIMESTAMP.log)'
    )
    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level (default: INFO)'
    )
    
    args = parser.parse_args()
    
    # Setup logger
    log_level = getattr(logging, args.log_level.upper())
    logger = setup_logger(
        name="genius_url_finder",
        log_file=args.log_file,
        level=log_level,
        console=True
    )
    
    logger.info("=" * 80)
    logger.info("Starting Genius URL Finder")
    logger.info(f"Input file: {args.input}")
    logger.info(f"Output directory: {args.output_dir}")
    logger.info(f"Max rows: {args.max_rows if args.max_rows else 'All'}")
    logger.info(f"Timeout: {args.timeout_ms}ms")
    logger.info(f"Pause between requests: {args.pause_seconds}s")
    logger.info("=" * 80)
    
    # Read Excel file
    print(f"📖 Reading: {args.input}")
    logger.info(f"Reading Excel file: {args.input}")
    try:
        df = read_excel(args.input, args.sheet)
        logger.info(f"Successfully read Excel file. Found {len(df)} rows")
    except FileNotFoundError as e:
        error_msg = f"Excel file not found: {args.input}"
        logger.error(error_msg)
        print(f"❌ Error: {error_msg}")
        return 1
    except Exception as e:
        error_msg = f"Error reading Excel file: {str(e)}"
        logger.error(error_msg, exc_info=True)
        print(f"❌ Error reading Excel: {e}")
        return 1
    
    if args.title_col not in df.columns or args.artist_col not in df.columns:
        error_msg = f"Missing required columns. Expected: {args.title_col}, {args.artist_col}. Found: {df.columns.tolist()}"
        logger.error(error_msg)
        print(f"❌ Missing columns. Found: {df.columns.tolist()}")
        return 1
    
    # Check if album column exists (optional)
    has_album_col = args.album_col in df.columns
    if has_album_col:
        logger.info(f"Using columns - Title: '{args.title_col}', Artist: '{args.artist_col}', Album: '{args.album_col}'")
    else:
        logger.info(f"Using columns - Title: '{args.title_col}', Artist: '{args.artist_col}' (Album column '{args.album_col}' not found)")
    
    # Add remark column if it doesn't exist (as string type to avoid dtype warnings)
    if 'remark' not in df.columns:
        df['remark'] = ''
        df['remark'] = df['remark'].astype(str)  # Ensure it's string type
        logger.info("Added 'remark' column to track processing status")
    else:
        # Ensure existing remark column is string type
        df['remark'] = df['remark'].astype(str)
    
    # Store full dataframe for saving later (before limiting rows)
    df_full = df.copy()
    # Ensure remark column is string type in df_full too
    if 'remark' in df_full.columns:
        df_full['remark'] = df_full['remark'].astype(str)
    
    # Limit rows if specified (for processing only)
    if args.max_rows:
        df = df.head(args.max_rows).copy()
        # Ensure remark column is string type in limited df too
        if 'remark' in df.columns:
            df['remark'] = df['remark'].astype(str)
        logger.info(f"Limited to {len(df)} rows for processing")
    
    print(f"🎵 Processing {len(df)} songs...\n")
    logger.info(f"Starting to process {len(df)} songs")
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Output directory: {output_dir}")
    
    # Check robots.txt
    robots_allowed = robots_allows("https://genius.com/search")
    if not robots_allowed:
        warning_msg = "robots.txt may disallow access to Genius.com (proceeding anyway - URL search only)"
        logger.warning(warning_msg)
        print("⚠️  Warning: robots.txt may disallow access to Genius.com")
        print("   Proceeding anyway (URL search only, no lyrics)...\n")
    else:
        logger.info("robots.txt check passed for Genius.com")
    
    # Process songs
    saved_count = 0
    not_found_count = 0
    error_count = 0
    
    with sync_playwright() as p:
        context = new_context(p, headless=not args.headful)
        
        # Persistent context already has a page, use it or create new one
        if context.pages:
            page = context.pages[0]
            logger.debug("Using existing page from persistent context")
        else:
            page = context.new_page()
            logger.debug("Created new page")
        
        page.set_default_timeout(args.timeout_ms)
        
        for idx, row in df.iterrows():
            try:
                title_raw = str(row[args.title_col]) if pd.notna(row[args.title_col]) else ""
                artist_raw = str(row[args.artist_col]) if pd.notna(row[args.artist_col]) else ""
                album_raw = str(row[args.album_col]) if has_album_col and pd.notna(row[args.album_col]) else ""
                
                # Check if already processed
                remark = str(row.get('remark', '')) if 'remark' in row else ""
                if remark and ('Done' in remark or 'Not Found' in remark or 'Skipped' in remark or 'Already' in remark):
                    skip_reason = remark.strip()
                    logger.debug(f"Row {idx}: Skipping - already processed: {skip_reason}")
                    print(f"[{idx}] SKIP → {skip_reason}")
                    continue
                
                # Check if file already exists
                title = clean_title(title_raw)
                filename = safe_filename(title, artist_raw) + ".txt"
                filepath = output_dir / filename
                if filepath.exists():
                    remark = "Already Downloaded"
                    df.at[idx, 'remark'] = str(remark)
                    logger.debug(f"Row {idx}: File already exists - {filename}")
                    print(f"[{idx}] SKIP → Already Downloaded: {filename}")
                    continue
                
                if not title_raw:
                    skip_msg = f"Row {idx}: Skipping - empty title"
                    logger.warning(skip_msg)
                    print(f"[{idx}] SKIP → Empty title")
                    df.at[idx, 'remark'] = str('Skipped - Empty title')
                    continue
                
                # Clean title, artists, and album
                title = clean_title(title_raw)
                artists = clean_artists(artist_raw)
                album = clean_title(album_raw) if album_raw else ""  # Use clean_title for album too
                
                logger.info(f"Processing row {idx}: '{title}' by {', '.join(artists) if artists else 'Unknown Artist'}" + (f" (Album: {album})" if album else ""))
                print(f"[{idx}] {title} - {', '.join(artists) if artists else 'Unknown Artist'}" + (f" [{album}]" if album else ""))
                
                # Human-like delay before starting search (thinking time)
                human_delay(0.3, 0.8)
                
                # Build search query: merge track name + artist name
                # Format: "Track Name" Artist Name (more effective for finding exact matches)
                artist_names_str = ', '.join(artists) if artists else artist_raw
                query = f'"{title}" {artist_names_str}'
                
                logger.debug(f"Search query: {query}")
                
                # Search Genius
                candidates = search_genius(page, query, logger=logger)
                
                # Human-like delay after search (reading results)
                if candidates:
                    human_delay(0.5, 1.5)
                
                if not candidates:
                    not_found_msg = f"Row {idx}: No search results found for '{title}' - Lyrics not available"
                    logger.warning(not_found_msg)
                    print(f"  ✗ NOT FOUND → No search results (Lyrics not available)")
                    df.at[idx, 'remark'] = str('Not Found - Lyrics not available')
                    not_found_count += 1
                    # Human-like pause before next song
                    base_pause = args.pause_seconds
                    random_variation = random.uniform(0.5, 2.0)
                    sleep(base_pause + random_variation)
                    continue
                
                logger.debug(f"Found {len(candidates)} candidates, evaluating matches...")
                
                # Process candidates - they now contain (text, url, lyrics, screenshot) tuples
                if candidates and len(candidates) > 0:
                    # Get the first candidate (which should be the TOP RESULT with lyrics already extracted)
                    candidate = candidates[0]
                    
                    # Extract data from candidate tuple
                    if len(candidate) >= 2:
                        candidate_text = candidate[0]
                        best_url = candidate[1]
                        lyrics_text = candidate[2] if len(candidate) > 2 else ""
                        screenshot_path = candidate[3] if len(candidate) > 3 else ""
                    else:
                        best_url = None
                        lyrics_text = ""
                        screenshot_path = ""
                    
                    if best_url:
                        # Score the match
                        score = score_candidate(title, artists, candidate_text) if candidate_text else 100.0
                        
                        if score >= 70.0:
                            logger.info(f"Row {idx}: Best match found (score: {score:.1f}) - {best_url}")
                            save_song_file(output_dir, title, artist_raw, best_url, lyrics_text, screenshot_path, logger=logger)
                            df.at[idx, 'remark'] = str('Done')
                            saved_count += 1
                        else:
                            not_found_msg = f"Row {idx}: Match score below threshold. Score: {score:.1f} (threshold: 70.0)"
                            logger.warning(not_found_msg)
                            print(f"  ✗ NOT FOUND → Best score: {score:.1f} (threshold: 70.0)")
                            df.at[idx, 'remark'] = str(f'Not Found - Low score ({score:.1f})')
                            not_found_count += 1
                    else:
                        not_found_msg = f"Row {idx}: No valid URL in candidates"
                        logger.warning(not_found_msg)
                        print(f"  ✗ NOT FOUND → No valid URL")
                        df.at[idx, 'remark'] = str('Not Found - No valid URL')
                        not_found_count += 1
                else:
                    # Fallback to old find_best_match if no candidates
                    best_url, score = find_best_match(title, artists, candidates, min_score=70.0)
                    
                    if best_url:
                        logger.info(f"Row {idx}: Best match found (score: {score:.1f}) - {best_url}")
                        save_song_file(output_dir, title, artist_raw, best_url, "", "", logger=logger)
                        df.at[idx, 'remark'] = str('Done')
                        saved_count += 1
                    else:
                        not_found_msg = f"Row {idx}: No match above threshold. Best score: {score:.1f} (threshold: 70.0)"
                        logger.warning(not_found_msg)
                        print(f"  ✗ NOT FOUND → Best score: {score:.1f} (threshold: 70.0)")
                        df.at[idx, 'remark'] = str(f'Not Found - Low score ({score:.1f})')
                        not_found_count += 1
                
                # Human-like pause between songs (randomized to look natural)
                # Base pause + random variation to avoid bot-like patterns
                base_pause = args.pause_seconds
                random_variation = random.uniform(0.5, 2.0)  # Add 0.5-2 seconds randomly
                total_pause = base_pause + random_variation
                
                if logger:
                    logger.debug(f"Pausing {total_pause:.2f}s before next song (human-like delay)")
                
                sleep(total_pause)
                
            except Exception as e:
                error_msg = f"Error processing row {idx}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                print(f"  ❌ ERROR processing row {idx}: {e}")
                df.at[idx, 'remark'] = str(f'Error - {str(e)[:50]}')
                error_count += 1
                continue
        
        context.close()
        logger.info("Browser context closed")
    
    # Save updated Excel file with remarks
    # Update the full dataframe with remarks from processed rows
    for idx in df.index:
        if idx in df_full.index:
            df_full.at[idx, 'remark'] = df.at[idx, 'remark']
    
    try:
        logger.info(f"Saving updated Excel file: {args.input}")
        df_full.to_excel(args.input, index=False)
        logger.info("Excel file updated successfully with remarks")
        print(f"\n💾 Updated Excel file with remarks column")
    except Exception as e:
        error_msg = f"Failed to save Excel file: {str(e)}"
        logger.error(error_msg, exc_info=True)
        print(f"⚠️  Warning: Could not update Excel file: {e}")
    
    # Summary
    summary = {
        'total_processed': len(df),
        'saved': saved_count,
        'not_found': not_found_count,
        'errors': error_count
    }
    
    logger.info("=" * 80)
    logger.info("Processing Complete - Summary")
    logger.info(f"Total songs processed: {summary['total_processed']}")
    logger.info(f"Successfully saved: {summary['saved']}")
    logger.info(f"Not found: {summary['not_found']}")
    logger.info(f"Errors: {summary['errors']}")
    logger.info(f"Output directory: {output_dir}/")
    logger.info("=" * 80)
    
    print(f"\n✅ Done!")
    print(f"   Saved: {saved_count}")
    print(f"   Not found: {not_found_count}")
    print(f"   Errors: {error_count}")
    print(f"   Files in: {output_dir}/")
    
    if logger:
        log_file_path = None
        for handler in logger.handlers:
            if hasattr(handler, 'baseFilename'):
                log_file_path = handler.baseFilename
                break
        if log_file_path:
            print(f"   Log file: {log_file_path}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

