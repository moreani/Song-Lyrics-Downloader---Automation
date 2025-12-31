#!/usr/bin/env python3
"""Merge all lyrics txt files into a single file."""

import os
from pathlib import Path
from datetime import datetime

def merge_lyrics():
    """Merge all txt files from genius_urls_txt into one merged file."""
    
    # Define paths
    input_dir = Path("genius_urls_txt")
    output_dir = Path("merged")
    
    # Create merged directory
    output_dir.mkdir(exist_ok=True)
    
    # Output file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = output_dir / f"all_lyrics_{timestamp}.txt"
    
    print(f"📂 Reading from: {input_dir}/")
    print(f"💾 Merging into: {output_file}")
    print()
    
    # Collect all txt files
    txt_files = sorted(input_dir.glob("*.txt"))
    
    if not txt_files:
        print("❌ No txt files found in genius_urls_txt/")
        return 1
    
    print(f"📊 Found {len(txt_files)} files to merge\n")
    
    # Merge files
    total_chars = 0
    song_count = 0
    
    with open(output_file, 'w', encoding='utf-8') as outfile:
        # Write header
        outfile.write("=" * 80 + "\n")
        outfile.write("ALL LYRICS MERGED FILE\n")
        outfile.write("=" * 80 + "\n")
        outfile.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        outfile.write(f"Total songs: {len(txt_files)}\n")
        outfile.write("=" * 80 + "\n\n")
        
        for idx, txt_file in enumerate(txt_files, 1):
            try:
                with open(txt_file, 'r', encoding='utf-8') as infile:
                    content = infile.read()
                
                # Write to merged file with separator
                outfile.write(f"\n\n{'#' * 80}\n")
                outfile.write(f"# Song {idx} of {len(txt_files)}\n")
                outfile.write(f"{'#' * 80}\n\n")
                outfile.write(content)
                outfile.write("\n")
                
                total_chars += len(content)
                song_count += 1
                
                # Progress indicator
                if idx % 10 == 0:
                    print(f"  ✓ Merged {idx}/{len(txt_files)} files...")
                
            except Exception as e:
                print(f"  ⚠️  Error reading {txt_file.name}: {e}")
        
        # Write footer
        outfile.write("\n\n" + "=" * 80 + "\n")
        outfile.write("END OF MERGED LYRICS\n")
        outfile.write("=" * 80 + "\n")
    
    # Print summary
    file_size_mb = output_file.stat().st_size / (1024 * 1024)
    
    print(f"\n✅ Merge complete!")
    print(f"   Songs merged: {song_count}")
    print(f"   Total characters: {total_chars:,}")
    print(f"   File size: {file_size_mb:.2f} MB")
    print(f"   Output file: {output_file}")
    print(f"\n📂 Merged folder: {output_dir}/")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(merge_lyrics())
