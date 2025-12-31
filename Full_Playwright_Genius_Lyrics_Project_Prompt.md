# 🎵 Full Playwright Lyrics Automation Project (with Genius Smart Search - URL Only)

## 🧭 Overview
This project automates song metadata processing using **Playwright** and **Python**.  
It reads songs from an Excel file (`track_name`, `artist_names`), performs a **smart search on Genius.com**, and saves a `.txt` file per song containing:
- Cleaned song title and artist(s)
- The **official Genius song URL**

⚠️ **No lyrics text is scraped** — the system only captures the **song page link** in full compliance with Genius’ Terms of Service.

It also optionally includes a second script for **licensed domains** to fetch full lyrics from sites you have permission to use.

---

## 📂 Project Structure

```
lyrics-automation/
  README.md
  requirements.txt
  .env.example
  src/
    genius_url_finder.py              # Playwright script: searches Genius & saves song URLs only
    playwright_lyrics_txt.py          # Optional: whitelisted-domain scraper (licensed sites only)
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
```

---

## 🧩 Genius URL Finder (src/genius_url_finder.py)

### 🎯 Goal
- Read songs from Excel (`track_name`, `artist_names`)
- Open **https://genius.com**
- Perform search: `"Song Title Artist Name"`
- Fuzzy-match top results and pick the best one
- Save `.txt` per song:
  ```
  Title: Tum Se Hi
  Artist(s): Mohit Chauhan
  Genius URL: https://genius.com/Mohit-chauhan-tum-se-hi-lyrics
  ```

### 🧠 Logic Summary
1. **Normalize**:
   - Clean song title (`(From “...”)`, `[Live]`, `Official Video` → removed)
   - Split multiple artists (`; , & feat. ft.` → unified list)
2. **Search Genius**:
   - Launch Playwright → Chromium headless
   - Navigate to `https://genius.com`
   - Fill `input[name='q']` and press Enter
   - Wait for `.mini_card` or `.search_result`
   - Collect up to 8 results (anchor text + href)
3. **Score candidates** using RapidFuzz:
   ```
   score = 0.65 * title_score + 0.35 * artist_score
   ```
4. **Save** only if best score ≥ 70.
5. **Respect robots.txt** (skip if disallowed).
6. **No lyric scraping** — only URLs saved.

### 🧱 CLI
```
python src/genius_url_finder.py   --input "Song Lyrics Download Template.xlsx"   --output-dir "genius_urls_txt"   --timeout-ms 45000 --pause-seconds 1.2 --max-rows 10
```

#### Flags
| Flag | Default | Description |
|------|----------|-------------|
| `--input` | `Song Lyrics Download Template.xlsx` | Excel file |
| `--sheet` | `0` | Sheet index or name |
| `--title-col` | `track_name` | Column for song title |
| `--artist-col` | `artist_names` | Column for artist name(s) |
| `--output-dir` | `genius_urls_txt` | Folder for .txt files |
| `--timeout-ms` | `30000` | Playwright page timeout |
| `--pause-seconds` | `1.0` | Delay between songs |
| `--max-rows` | `None` | Limit rows for testing |
| `--headful` | `False` | Show browser window |

---

## ⚙️ Whitelisted-Domain Lyrics Scraper (Optional)
This optional script (`src/playwright_lyrics_txt.py`) is used **only for licensed sources**.

### ✅ Features
- Reads same Excel input
- Searches whitelisted site(s) using Playwright
- Extracts lyrics using CSS selectors
- Saves one `.txt` file per song
- Respects `robots.txt` and skips if disallowed

### ⚠️ Compliance
- Whitelist enforced via `DOMAIN_WHITELIST` in `compliance.py`
- Blocklist disallows `genius.com`, `azlyrics.com`, etc.
- Robots.txt validated before fetching lyrics.

### Configuration Example (`config/sites_example.py`)
```python
SITES = {
  "your-licensed-lyrics.com": {
    "base_url": "https://your-licensed-lyrics.com",
    "build_search_url": lambda q: f"https://your-licensed-lyrics.com/search?q={q}",
    "search_wait_for": ".song-card",
    "result_selector": ".song-card a.title",
    "lyrics_wait_for": "div.lyrics",
    "lyrics_selector": "div.lyrics"
  }
}
```

---

## 🧰 Shared Utilities

### `utils/io_helpers.py`
- `read_excel(path, sheet)`
- `safe_filename(title, artist)`
- `clean_text(s)`

### `utils/compliance.py`
- `robots_allows(url, user_agent)`
- `DOMAIN_WHITELIST`
- `BLOCKLIST`
- `is_blocked(domain)`

### `utils/fuzzy.py`
- `clean_title()`
- `clean_artists()`
- `norm()`
- `score_candidate(title, artist, text)`

### `utils/browser.py`
- `new_context(playwright, user_agent, headless=True)`

---

## 💻 Requirements

```bash
pip install pandas openpyxl playwright rapidfuzz unidecode tenacity beautifulsoup4 lxml
python -m playwright install
```

---

## 🧪 Example Run

### Genius URL Finder
```
[0] SAVED → genius_urls_txt/Arijit Singh - Sajni.txt (https://genius.com/Arijit-singh-sajni-lyrics)
[1] NOT FOUND → Yo Yo Honey Singh - Millionaire
[2] ERROR search → Pritam - Tum Se Hi (timeout)
Done. URL files in: genius_urls_txt/
```

### Licensed Domain Scraper (if configured)
```
[0] your-licensed-lyrics.com ✓ found → /song/123
[0] SAVED → lyrics_txt/Arijit Singh - Sajni.txt
[1] SKIP (robots.txt disallows)
Done. Files in: lyrics_txt/
```

---

## 📜 Compliance Summary

- ✅ Genius.com: URL search only, no lyric copying.  
- ✅ Licensed sites: allowed only via whitelist & robots.txt.  
- ✅ No APIs, scraping, or third-party TOS violations.

---

## 📦 Deliverables

- Complete project structure as described.
- `README.md` and `requirements.txt`
- `src/genius_url_finder.py` fully implemented and tested.
- Optional `src/playwright_lyrics_txt.py` for licensed use.
- Example configuration file in `config/sites_example.py`.

---

## 💬 Prompt for Cursor
Paste this specification into **Cursor’s Command Panel** and run:
> “Create a full Python project for lyrics automation based on this spec (Playwright + Excel + Genius URL search). Follow directory structure and implement the Genius search script exactly as defined.”

Cursor will generate all code modules, docs, and setup scripts automatically.

---

© 2025 Lyrics Automation Blueprint — Playwright Smart Search Edition
