# 🎵 Lyrics Automation Project

Automated song metadata processing using **Playwright** and **Python**.  
This project reads songs from an Excel file, performs smart searches on Genius.com, and saves song URLs (no lyrics scraping).

## ⚠️ Important Compliance Notice

- ✅ **Genius.com**: URL search only, no lyric copying
- ✅ **Licensed sites**: Allowed only via whitelist & robots.txt
- ✅ **No APIs, scraping, or third-party TOS violations**

## 📂 Project Structure

```
lyrics-automation/
  README.md
  requirements.txt
  src/
    genius_url_finder.py              # Main script: searches Genius & saves URLs
    utils/
      io_helpers.py                   # Excel reading, text cleaning, safe filename
      compliance.py                   # robots.txt, whitelist, blocklist
      fuzzy.py                        # title/artist cleanup + fuzzy scoring
      browser.py                      # Playwright context setup
  config/
    sites_example.py                  # Template for licensed-site scraping selectors
  scripts/
    setup.sh                          # pip install + playwright install
    smoke.sh                          # quick sanity test on 3 rows
  Song Lyrics Download Template.xlsx  # Input Excel file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

Or manually:
```bash
pip install -r requirements.txt
python -m playwright install
```

### 2. Run the Script

**Easy way (recommended):**
```bash
./start
```

**Advanced way (with custom options):**
```bash
python src/genius_url_finder.py \
  --input "Song Lyrics Download Template.xlsx" \
  --output-dir "genius_urls_txt" \
  --timeout-ms 45000 \
  --pause-seconds 1.2 \
  --max-rows 10
```

### 3. Test with Small Sample

```bash
chmod +x scripts/smoke.sh
./scripts/smoke.sh
```

## 📋 Command Line Options

| Flag | Default | Description |
|------|---------|-------------|
| `--input` | `Song Lyrics Download Template.xlsx` | Excel file path |
| `--sheet` | `0` | Sheet index or name |
| `--title-col` | `track_name` | Column for song title |
| `--artist-col` | `artist_names` | Column for artist name(s) |
| `--output-dir` | `genius_urls_txt` | Folder for .txt files |
| `--timeout-ms` | `30000` | Playwright page timeout |
| `--pause-seconds` | `1.0` | Delay between songs |
| `--max-rows` | `None` | Limit rows for testing |
| `--headful` | `False` | Show browser window |
| `--log-file` | `None` | Path to log file (default: auto-generated in `logs/`) |
| `--log-level` | `INFO` | Logging level: DEBUG, INFO, WARNING, ERROR |

## 📝 Output Format

Each song is saved as a `.txt` file with:

```
Title: Tum Se Hi
Artist(s): Mohit Chauhan
Genius URL: https://genius.com/Mohit-chauhan-tum-se-hi-lyrics
```

## 🧠 How It Works

1. **Normalize**: Cleans song titles (removes `(From "...")`, `[Live]`, etc.) and splits multiple artists
2. **Search Genius**: Uses Playwright with Google Chrome to search Genius.com
3. **Fuzzy Match**: Scores results using RapidFuzz (65% title, 35% artist)
4. **Save**: Only saves if best score ≥ 70
5. **Compliance**: Respects robots.txt and blocklist

## 🌐 Browser Configuration

The script uses **Google Chrome** (if installed) with a separate user profile:
- **Chrome Location**: Automatically detected (macOS: `/Applications/Google Chrome.app`)
- **User Profile**: `~/.chrome-automation-profile` (separate from your regular Chrome)
- **Fallback**: Uses Playwright's Chromium if Chrome not found
- **Headless Mode**: Runs in background by default (use `--headful` to see browser)

## 📝 Logging

The script automatically logs all activities to a file in the `logs/` directory:
- **Log file location**: `logs/lyrics_automation_YYYYMMDD_HHMMSS.log`
- **What's logged**:
  - Start/end of processing
  - Each song being processed
  - Search queries and results
  - Success/failure of saves
  - All errors with full stack traces
  - Summary statistics

### Log Levels

- **DEBUG**: Detailed information including search queries and candidate evaluation
- **INFO**: General information about processing (default)
- **WARNING**: Non-critical issues (e.g., songs not found)
- **ERROR**: Errors and exceptions with stack traces

### Example Log Output

```
2025-01-15 10:30:45 | INFO     | genius_url_finder | Starting Genius URL Finder
2025-01-15 10:30:45 | INFO     | genius_url_finder | Processing row 0: 'Sajni' by Arijit Singh
2025-01-15 10:30:48 | INFO     | genius_url_finder | Found 5 search results for query: "Sajni" Arijit Singh
2025-01-15 10:30:48 | INFO     | genius_url_finder | Saved song file: Arijit Singh - Sajni.txt
2025-01-15 10:30:50 | WARNING  | genius_url_finder | Row 1: No search results found for 'Unknown Song'
2025-01-15 10:30:52 | ERROR    | genius_url_finder | Timeout error searching Genius.com for 'Song Name': ...
```

### Custom Log File

```bash
python src/genius_url_finder.py --log-file "my_custom.log" --log-level DEBUG
```

## 🧪 Example Output

```
[0] SAVED → genius_urls_txt/Arijit Singh - Sajni.txt (https://genius.com/Arijit-singh-sajni-lyrics)
[1] NOT FOUND → Yo Yo Honey Singh - Millionaire
[2] ERROR search → Pritam - Tum Se Hi (timeout)
Done. URL files in: genius_urls_txt/
```

## 🔧 Troubleshooting

### Playwright Browser Not Found
```bash
python -m playwright install chromium
```

### Excel File Not Found
Ensure `Song Lyrics Download Template.xlsx` is in the project root directory.

### No Search Results
- Check internet connection
- Try increasing `--timeout-ms`
- Run with `--headful` to see what's happening

### Low Match Scores
- Verify Excel column names match `--title-col` and `--artist-col`
- Check that song titles and artists are correctly formatted

## 📜 License & Compliance

This project is designed for compliance with Genius.com Terms of Service:
- ✅ Only searches and saves URLs
- ✅ No lyrics text is scraped
- ✅ Respects robots.txt
- ✅ Includes rate limiting (pause between requests)

## 🤝 Contributing

When adding new features:
1. Maintain compliance with all TOS
2. Update `compliance.py` blocklist as needed
3. Test with `--max-rows 5` first
4. Document any new dependencies

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review the code comments
3. Test with `--headful` to debug browser behavior

---

© 2025 Lyrics Automation Blueprint — Playwright Smart Search Edition

# Song-Lyrics-Downloader
