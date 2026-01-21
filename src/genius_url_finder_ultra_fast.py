"""Ultra-fast parallel Genius URL Finder: 8 workers, minimal overhead, 1-2 hours for 10,000 songs."""
import argparse
import sys
import logging
import pandas as pd
from pathlib import Path
from time import sleep
import random
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.io_helpers import read_excel, safe_filename
from src.utils.fuzzy import clean_title, clean_artists, score_candidate
from src.utils.browser import new_context
from src.utils.logger import setup_logger
from urllib.parse import quote_plus

# Lock for thread-safe Excel updates
df_lock = Lock()

def search_genius_fast(page, query: str, logger=None) -> tuple:
    """
    Lightweight search (no lyrics extraction, no screenshots).
    Returns (result_text, result_url, score) or (None, None, 0).
    """
    try:
        search_url = f"https://genius.com/search?q={quote_plus(query)}"
        page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        
        # Wait minimal time for results
        sleep(1.0)
        
        try:
            first_song = page.query_selector('a.mini_card')
            if first_song:
                href = first_song.get_attribute('href')
                if not href:
                    return (None, None, 0)
                
                # Normalize URL
                if href.startswith('/'):
                    url = f"https://genius.com{href}"
                elif not href.startswith('http'):
                    url = f"https://genius.com/{href.lstrip('/')}"
                else:
                    url = href
                
                # Get text
                try:
                    title_elem = first_song.query_selector('.mini_card-title')
                    subtitle_elem = first_song.query_selector('.mini_card-subtitle')
                    
                    title = title_elem.inner_text().strip() if title_elem else ""
                    subtitle = subtitle_elem.inner_text().strip() if subtitle_elem else ""
                    
                    if title and subtitle:
                        result_text = f"{title} - {subtitle}"
                    elif title:
                        result_text = title
                    else:
                        result_text = first_song.inner_text().strip() or "Song"
                except:
                    result_text = first_song.inner_text().strip() or "Song"
                
                return (result_text, url, 100.0)
        except:
            pass
        
        return (None, None, 0)
    
    except PlaywrightTimeoutError:
        if logger:
            logger.debug(f"Timeout searching for: {query}")
        return (None, None, 0)
    except Exception as e:
        if logger:
            logger.debug(f"Search error for '{query}': {e}")
        return (None, None, 0)


def process_single_song(song_data, output_dir, logger):
    """Process a single song (minimal overhead, fast)."""
    idx, title_raw, artist_raw, title_col, artist_col, album_col = song_data
    
    try:
        # Check if file already exists
        title = clean_title(title_raw)
        filename = safe_filename(title, artist_raw) + ".txt"
        filepath = output_dir / filename
        
        if filepath.exists():
            return (idx, None, "Already Downloaded", None)
        
        # Start browser once per song
        with sync_playwright() as p:
            context = new_context(p, headless=True)
            page = context.new_page()
            page.set_default_timeout(20000)  # Reduced timeout
            
            # Clean data
            title = clean_title(title_raw)
            artists = clean_artists(artist_raw)
            artist_names_str = ', '.join(artists) if artists else artist_raw
            query = f'"{title}" {artist_names_str}'
            
            # Search (fast, no lyrics/screenshots)
            result_text, best_url, search_score = search_genius_fast(page, query, logger)
            
            context.close()
            
            if not best_url:
                return (idx, None, "Not Found", None)
            
            # Score match
            score = score_candidate(title, artists, result_text) if result_text else 100.0
            
            if score >= 70.0:
                # Save URL-only file (minimal write)
                try:
                    output_dir.mkdir(parents=True, exist_ok=True)
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(f"Title: {title}\n")
                        f.write(f"Artist(s): {artist_raw}\n")
                        f.write(f"Genius URL: {best_url}\n")
                    
                    return (idx, best_url, "Done", score)
                except Exception as e:
                    if logger:
                        logger.error(f"Error saving file for row {idx}: {e}")
                    return (idx, None, f"Save Error", None)
            else:
                return (idx, None, f"Low score ({score:.1f})", score)
    
    except Exception as e:
        if logger:
            logger.error(f"Error processing row {idx}: {e}", exc_info=True)
        return (idx, None, f"Error", None)


def main():
    parser = argparse.ArgumentParser(description="Ultra-fast Genius URL Finder (8+ workers, 1-2 hours)")
    parser.add_argument('--input', default='Song Lyrics Download Template.xlsx', help='Excel file path')
    parser.add_argument('--sheet', default=0, help='Sheet index or name')
    parser.add_argument('--title-col', default='track_name', help='Title column')
    parser.add_argument('--artist-col', default='artist_names', help='Artist column')
    parser.add_argument('--album-col', default='album_name', help='Album column')
    parser.add_argument('--output-dir', default='genius_urls_txt', help='Output directory')
    parser.add_argument('--workers', type=int, default=8, help='Parallel workers (default: 8, max: 16)')
    parser.add_argument('--max-rows', type=int, default=None, help='Limit rows for testing')
    parser.add_argument('--log-level', default='WARNING', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], help='Logging level')
    
    args = parser.parse_args()
    
    # Cap workers for safety
    args.workers = min(args.workers, 16)
    
    # Setup logger (minimal console output)
    log_level = getattr(logging, args.log_level.upper())
    logger = setup_logger(name="genius_ultra_fast", level=log_level)
    
    logger.info("=" * 80)
    logger.info(f"Starting Ultra-Fast Genius URL Finder ({args.workers} workers)")
    logger.info(f"Expected speed: ~{args.workers * 20} songs/minute")
    logger.info(f"Estimated time for 10,000: {10000 / (args.workers * 20 / 60):.1f} minutes")
    logger.info("=" * 80)
    
    print(f"🚀 Ultra-Fast Mode: {args.workers} workers")
    print(f"⚡ Estimated: ~{10000 / (args.workers * 20 / 60):.0f} minutes for 10,000 songs\n")
    
    # Read Excel
    try:
        df = read_excel(args.input, args.sheet)
        logger.info(f"Read {len(df)} rows")
    except Exception as e:
        logger.error(f"Error reading Excel: {e}")
        print(f"❌ Error: {e}")
        return 1
    
    # Add remark column
    if 'remark' not in df.columns:
        df['remark'] = ''
    df['remark'] = df['remark'].astype(str)
    
    # Limit rows
    if args.max_rows:
        df = df.head(args.max_rows).copy()
        logger.info(f"Limited to {len(df)} rows")
    
    print(f"📖 Processing {len(df)} songs...\n")
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Prepare song data (skip already processed)
    songs_to_process = []
    for idx, row in df.iterrows():
        remark = str(row.get('remark', ''))
        if remark and ('Done' in remark or 'Not Found' in remark):
            continue
        
        title_raw = str(row[args.title_col]) if pd.notna(row[args.title_col]) else ""
        if not title_raw:
            df.at[idx, 'remark'] = 'Empty'
            continue
        
        artist_raw = str(row[args.artist_col]) if pd.notna(row[args.artist_col]) else ""
        songs_to_process.append((idx, title_raw, artist_raw, args.title_col, args.artist_col, args.album_col))
    
    if not songs_to_process:
        print("✅ All songs already processed!")
        return 0
    
    print(f"⏳ Processing {len(songs_to_process)} songs in parallel ({args.workers} workers)...\n")
    
    # Process in parallel
    completed = 0
    saved = 0
    not_found = 0
    
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(process_single_song, song_data, output_dir, logger): song_data[0]
            for song_data in songs_to_process
        }
        
        for future in as_completed(futures):
            idx, url, remark, score = future.result()
            
            with df_lock:
                df.at[idx, 'remark'] = remark
            
            completed += 1
            
            if url:
                saved += 1
                status = "✓"
            else:
                not_found += 1
                status = "✗"
            
            # Minimal console output (suppress for speed)
            if completed % 50 == 0:
                pct = (completed / len(songs_to_process)) * 100
                print(f"  Progress: {completed}/{len(songs_to_process)} ({pct:.0f}%) - Saved: {saved}")
    
    # Save Excel
    try:
        df.to_excel(args.input, index=False)
        logger.info("Excel file updated")
    except Exception as e:
        logger.error(f"Error saving Excel: {e}")
    
    print(f"\n✅ Complete!")
    print(f"   Saved: {saved}")
    print(f"   Not found: {not_found}")
    print(f"   Files: {output_dir}/")
    print(f"   Total time: Check logs for detailed timing")
    
    logger.info("=" * 80)
    logger.info(f"Complete! Saved: {saved}, Not found: {not_found}")
    logger.info("=" * 80)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
