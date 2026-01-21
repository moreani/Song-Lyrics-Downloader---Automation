"""Parallel version of Genius URL Finder for faster processing (4 songs simultaneously)."""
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
from playwright.sync_api import sync_playwright
import asyncio

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.io_helpers import read_excel, safe_filename
from src.utils.fuzzy import clean_title, clean_artists, score_candidate
from src.utils.browser import new_context
from src.utils.compliance import robots_allows
from src.utils.logger import setup_logger
from src.genius_url_finder import search_genius, extract_lyrics_from_page, take_full_page_screenshot, save_song_file

# Lock for thread-safe Excel updates
df_lock = Lock()

def process_single_song(song_data, output_dir, logger):
    """Process a single song (runs in parallel). Includes lyrics extraction and screenshots."""
    idx, title_raw, artist_raw, title_col, artist_col, album_col = song_data
    
    try:
        from playwright.sync_api import sync_playwright
        from src.utils.io_helpers import safe_filename
        from src.utils.fuzzy import clean_title
        from src.genius_url_finder import extract_lyrics_from_page, take_full_page_screenshot
        
        # Check if file already exists
        title = clean_title(title_raw)
        filename = safe_filename(title, artist_raw) + ".txt"
        filepath = output_dir / filename
        if filepath.exists():
            return (idx, None, "Already Downloaded", None)
        
        with sync_playwright() as p:
            context = new_context(p, headless=True)
            page = context.new_page()
            page.set_default_timeout(30000)
            
            # Clean data
            title = clean_title(title_raw)
            artists = clean_artists(artist_raw)
            artist_names_str = ', '.join(artists) if artists else artist_raw
            query = f'"{title}" {artist_names_str}'
            
            # Search (includes navigation to song page + lyrics extraction)
            candidates = search_genius(page, query, logger=logger)
            
            if not candidates:
                context.close()
                return (idx, None, "Not Found - No results", None)
            
            # Get best match
            candidate = candidates[0]
            if len(candidate) >= 2:
                candidate_text = candidate[0]
                best_url = candidate[1]
                lyrics_text = candidate[2] if len(candidate) > 2 else ""
                screenshot_path = candidate[3] if len(candidate) > 3 else ""
            else:
                context.close()
                return (idx, None, "Not Found - Invalid candidate", None)
            
            # Score
            score = score_candidate(title, artists, candidate_text) if candidate_text else 100.0
            
            if score >= 70.0:
                # Save file (with lyrics and screenshot)
                save_song_file(output_dir, title, artist_raw, best_url, lyrics_text, screenshot_path, logger=logger)
                context.close()
                return (idx, best_url, "Done", score)
            else:
                context.close()
                return (idx, None, f"Not Found - Low score ({score:.1f})", score)
                
    except Exception as e:
        logger.error(f"Error processing row {idx}: {e}", exc_info=True)
        return (idx, None, f"Error - {str(e)[:50]}", None)

def main():
    parser = argparse.ArgumentParser(description="Parallel Genius URL Finder with full features (lyrics + screenshots)")
    parser.add_argument('--input', default='Song Lyrics Download Template.xlsx', help='Excel file path')
    parser.add_argument('--sheet', default=0, help='Sheet index or name')
    parser.add_argument('--title-col', default='track_name', help='Title column')
    parser.add_argument('--artist-col', default='artist_names', help='Artist column')
    parser.add_argument('--album-col', default='album_name', help='Album column')
    parser.add_argument('--output-dir', default='genius_urls_txt', help='Output directory')
    parser.add_argument('--workers', type=int, default=4, help='Number of parallel workers (default: 4, recommended: 4-8)')
    parser.add_argument('--max-rows', type=int, default=None, help='Limit rows for testing')
    parser.add_argument('--log-level', default='INFO', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'])
    
    args = parser.parse_args()
    
    # Setup logger
    log_level = getattr(logging, args.log_level.upper())
    logger = setup_logger(name="genius_parallel", level=log_level)
    
    logger.info("=" * 80)
    logger.info("Starting Parallel Genius URL Finder")
    logger.info(f"Workers: {args.workers}")
    logger.info(f"Expected speed: ~{args.workers * 15} songs per minute")
    logger.info("=" * 80)
    
    # Read Excel
    print(f"📖 Reading: {args.input}")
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
    
    print(f"🎵 Processing {len(df)} songs in parallel ({args.workers} workers)...\n")
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Prepare song data
    songs_to_process = []
    for idx, row in df.iterrows():
        # Skip already processed
        remark = str(row.get('remark', ''))
        if remark and ('Done' in remark or 'Not Found' in remark):
            print(f"[{idx}] SKIP → Already processed: {remark}")
            continue
        
        title_raw = str(row[args.title_col]) if pd.notna(row[args.title_col]) else ""
        if not title_raw:
            df.at[idx, 'remark'] = 'Skipped - Empty title'
            continue
        
        artist_raw = str(row[args.artist_col]) if pd.notna(row[args.artist_col]) else ""
        songs_to_process.append((idx, title_raw, artist_raw, args.title_col, args.artist_col, args.album_col))
    
    print(f"Processing {len(songs_to_process)} new songs...\n")
    
    # Process in parallel
    completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(process_single_song, song_data, output_dir, logger): song_data[0]
            for song_data in songs_to_process
        }
        
        for future in as_completed(futures):
            idx, url, remark, score = future.result()
            
            with df_lock:
                df.at[idx, 'remark'] = remark
            
            status = "✓" if url else "✗"
            score_str = f" ({score:.1f})" if score else ""
            print(f"[{idx}] {status} {remark}{score_str}")
            
            completed += 1
            if completed % 10 == 0:
                print(f"   Progress: {completed}/{len(songs_to_process)}")
    
    # Save Excel
    print(f"\n💾 Updating Excel file...")
    try:
        df.to_excel(args.input, index=False)
        logger.info("Excel file updated")
    except Exception as e:
        logger.error(f"Error saving Excel: {e}")
    
    # Summary
    saved = sum(1 for r in df['remark'] if 'Done' in str(r))
    not_found = sum(1 for r in df['remark'] if 'Not Found' in str(r))
    
    print(f"\n✅ Complete!")
    print(f"   Saved: {saved}")
    print(f"   Not found: {not_found}")
    print(f"   Files: {output_dir}/")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
