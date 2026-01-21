# 🚀 Optimized Download - Full Features (Lyrics + Screenshots)

## Quick Start

### Default (4 workers, ~4-5 hours for 10,000 songs):
```bash
cd "/Users/aniket/Desktop/Suno AI Automation/Song Lyrics Downloader"
chmod +x start_optimized
./start_optimized
```

### With 8 workers (faster, ~2-3 hours for 10,000 songs):
```bash
./start_optimized 8
```

### Or direct Python:
```bash
python src/genius_url_finder_parallel.py --workers 4
```

---

## What You Get

Each song saves:
- ✅ **Song URL** (Genius link)
- ✅ **Extracted Lyrics** (full text in .txt file)
- ✅ **Full-Page Screenshot** (.png file)
- ✅ **Excel Status** (marked "Done" when complete)

### Example Output File:
```
Title: Sajni
Artist(s): Arijit Singh
Genius URL: https://genius.com/Arijit-singh-sajni-lyrics
Screenshot: screenshots/arijit_singh_sajni_lyrics_20250102_073000.png

============================================================
LYRICS:
============================================================

[Verse 1]
Sajni, tu meri jaan...

[Chorus]
Sajni, tu meri jaan...

============================================================
```

---

## Configuration Options

### Increase workers (faster):
```bash
python src/genius_url_finder_parallel.py --workers 6
```

### Limit to test first:
```bash
python src/genius_url_finder_parallel.py --workers 4 --max-rows 10
```

### Resume from interruption:
Just run the same command again. It skips songs marked "Done" in Excel.

### Full options:
```bash
python src/genius_url_finder_parallel.py --help
```

---

## Performance

| Workers | Time (10,000 songs) | Speed |
|---------|-------------------|-------|
| 1 (sequential) | 12-15 hours | Baseline |
| 2 | 6-8 hours | 2x faster |
| 4 (default) | 4-5 hours | 3x faster |
| 6 | 2.5-3 hours | 5x faster |
| 8 | 2-2.5 hours | 6x faster |

---

## Safety

✅ Respects robots.txt  
✅ Rate limited (pauses between requests)  
✅ Standard user-agent  
✅ Auto-resumes on interruption  
✅ Tracks progress in Excel  

---

## Monitor Progress

In another terminal:
```bash
# Check log file
tail -f logs/lyrics_automation_*.log

# Count downloaded files
ls genius_urls_txt/ | wc -l

# Check screenshots
ls screenshots/ | wc -l
```

---

## Common Commands

```bash
# 4 workers (balanced, ~4-5 hours)
python src/genius_url_finder_parallel.py --workers 4

# 6 workers (faster, ~3 hours)
python src/genius_url_finder_parallel.py --workers 6

# 8 workers (fastest, ~2-2.5 hours)
python src/genius_url_finder_parallel.py --workers 8

# Test with 100 songs
python src/genius_url_finder_parallel.py --workers 4 --max-rows 100

# DEBUG mode with detailed logs
python src/genius_url_finder_parallel.py --workers 4 --log-level DEBUG
```

---

## Output Structure

```
Song Lyrics Downloader/
├── genius_urls_txt/          # Downloaded .txt files with lyrics
│   ├── Artist - Song1.txt
│   ├── Artist - Song2.txt
│   └── ... (10,000+ files)
│
├── screenshots/              # Full-page screenshots
│   ├── artist_song1_*.png
│   ├── artist_song2_*.png
│   └── ... (matching files)
│
└── logs/                      # Processing logs
    └── lyrics_automation_*.log
```

---

## Recommendation

**Use 4-6 workers for best balance:**
```bash
python src/genius_url_finder_parallel.py --workers 4
```

- ✅ 4-5 hours for 10,000 songs
- ✅ All features (URLs, lyrics, screenshots)
- ✅ Safe (respects rate limits)
- ✅ Auto-resumes if interrupted

Done! 🎉
