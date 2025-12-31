# 🎵 Genius URL Finder - Technical Project Documentation

## 📋 Project Overview

**Purpose**: Automated song metadata processing system that searches Genius.com for songs listed in an Excel file and saves their URLs (no lyrics scraping).

**Technology Stack**: Python 3, Playwright, pandas, RapidFuzz

**Compliance**: Only searches and saves URLs - no lyrics text is scraped, fully compliant with Genius.com Terms of Service.

---

## 🏗️ Architecture Overview

### High-Level Data Flow

```
Excel File (track_name, artist_names)
    ↓
[io_helpers.read_excel()] → DataFrame
    ↓
For each row:
    ↓
[fuzzy.clean_title()] → Cleaned Title
[fuzzy.clean_artists()] → List of Artists
    ↓
Build Search Query: "Title" Artist1 Artist2
    ↓
[browser.new_context()] → Playwright Browser Context
    ↓
[genius_url_finder.search_genius()] → List of (text, url) candidates
    ↓
[fuzzy.score_candidate()] → Score each candidate (0-100)
    ↓
Select best match (score ≥ 70)
    ↓
[io_helpers.safe_filename()] → Safe filename
    ↓
[genius_url_finder.save_song_file()] → .txt file saved
```

### Module Dependency Graph

```
genius_url_finder.py (main entry point)
    ├── utils/io_helpers.py
    │   └── pandas, pathlib
    ├── utils/fuzzy.py
    │   └── rapidfuzz, unidecode, re
    ├── utils/browser.py
    │   └── playwright
    ├── utils/compliance.py
    │   └── urllib.robotparser
    └── utils/logger.py
        └── logging (stdlib)
```

---

## 📁 Project Structure

```
Song Lyrics Downloader/
├── PROJECT.md                    # This file - technical documentation for LLMs
├── README.md                     # User-facing documentation
├── requirements.txt              # Python dependencies
├── .gitignore                    # Git ignore patterns
├── start                         # Quick start script (executable)
│
├── src/
│   ├── __init__.py              # Package marker
│   ├── genius_url_finder.py    # Main script (entry point)
│   │
│   └── utils/                   # Utility modules
│       ├── __init__.py
│       ├── io_helpers.py       # Excel I/O, filename sanitization
│       ├── fuzzy.py             # Text cleaning, fuzzy matching
│       ├── browser.py           # Playwright browser setup
│       ├── compliance.py        # robots.txt, whitelist/blocklist
│       └── logger.py            # Logging configuration
│
├── config/
│   └── sites_example.py         # Template for licensed sites (not used in main flow)
│
├── scripts/
│   ├── setup.sh                 # Dependency installation
│   └── smoke.sh                 # Quick test (3 rows)
│
├── logs/                         # Auto-generated log files
│   └── lyrics_automation_*.log
│
├── genius_urls_txt/             # Output directory (auto-generated)
│   └── {Artist} - {Title}.txt
│
└── Song Lyrics Download Template.xlsx  # Input file
```

---

## 🔧 Module Specifications

### 1. `src/genius_url_finder.py` (Main Entry Point)

**Purpose**: Orchestrates the entire automation workflow.

**Key Functions**:

#### `search_genius(page, query: str, max_results: int = 8, logger=None) -> list`
- **Purpose**: Search Genius.com and extract song URLs
- **Input**: Playwright page object, search query string
- **Output**: List of `(result_text, result_url)` tuples
- **Process**:
  1. Navigate to `https://genius.com/search?q={query}`
  2. Wait for page load (2 seconds for dynamic content)
  3. Try multiple CSS selectors to find song links:
     - `'a[href*="/songs/"]'` (primary)
     - `.mini_card a`, `.search_result a`, etc. (fallbacks)
  4. Normalize URLs (handle relative paths)
  5. Filter to only `/songs/` URLs, deduplicate
  6. Return up to `max_results` candidates
- **Error Handling**: Returns empty list on timeout/exception, logs errors

#### `find_best_match(title: str, artists: list, candidates: list, min_score: float = 70.0) -> tuple`
- **Purpose**: Score and select best matching candidate
- **Input**: Cleaned title, list of artists, candidate list
- **Output**: `(best_url, best_score)` or `(None, score)` if below threshold
- **Process**:
  1. Score each candidate using `fuzzy.score_candidate()`
  2. Select highest score
  3. Return URL only if score ≥ `min_score` (default 70.0)

#### `save_song_file(output_dir: Path, title: str, artist: str, genius_url: str, logger=None)`
- **Purpose**: Save song metadata to .txt file
- **Input**: Output directory, title, artist, URL
- **Output**: Creates file, returns nothing
- **File Format**:
  ```
  Title: {title}
  Artist(s): {artist}
  Genius URL: {genius_url}
  ```
- **File Naming**: Uses `io_helpers.safe_filename(title, artist)`

#### `main() -> int`
- **Purpose**: CLI entry point, orchestrates entire workflow
- **Process**:
  1. Parse command-line arguments
  2. Initialize logger
  3. Read Excel file via `io_helpers.read_excel()`
  4. Validate columns exist
  5. Check robots.txt via `compliance.robots_allows()`
  6. Initialize Playwright browser via `browser.new_context()`
  7. For each row:
     - Clean title/artists via `fuzzy.clean_title()` and `fuzzy.clean_artists()`
     - Build search query
     - Search Genius via `search_genius()`
     - Find best match via `find_best_match()`
     - Save if match found via `save_song_file()`
     - Pause between requests
  8. Close browser, print summary
- **Returns**: Exit code (0 = success, 1 = error)

**Command-Line Arguments**:
- `--input`: Excel file path (default: "Song Lyrics Download Template.xlsx")
- `--sheet`: Sheet index/name (default: 0)
- `--title-col`: Column name for title (default: "track_name")
- `--artist-col`: Column name for artist (default: "artist_names")
- `--output-dir`: Output directory (default: "genius_urls_txt")
- `--timeout-ms`: Playwright timeout (default: 30000)
- `--pause-seconds`: Delay between songs (default: 1.0)
- `--max-rows`: Limit rows for testing (default: None = all)
- `--headful`: Show browser window (default: False)
- `--log-file`: Custom log file path (default: auto-generated)
- `--log-level`: DEBUG/INFO/WARNING/ERROR (default: INFO)

---

### 2. `src/utils/io_helpers.py`

**Purpose**: File I/O operations, Excel reading, filename sanitization.

#### `read_excel(path: str, sheet: int = 0) -> pd.DataFrame`
- Reads Excel file using pandas
- Returns DataFrame with song data
- Handles sheet selection by index or name

#### `clean_text(s: str) -> str`
- Removes extra whitespace
- Normalizes string (handles None/empty)

#### `safe_filename(title: str, artist: str, max_length: int = 200) -> str`
- Creates filesystem-safe filename
- Format: `"{artist} - {title}"`
- Removes invalid chars: `<>:"/\|?*`
- Truncates if > max_length
- Returns filename without extension

---

### 3. `src/utils/fuzzy.py`

**Purpose**: Text normalization, cleaning, and fuzzy matching for song/artist matching.

#### `norm(s: str) -> str`
- Normalizes string for comparison:
  - Removes accents (unidecode)
  - Lowercases
  - Removes special chars (keeps alphanumeric + spaces)
  - Normalizes whitespace

#### `clean_title(title: str) -> str`
- Removes common suffixes/prefixes:
  - `(From "Movie Name")`
  - `[Live]`, `[Official]`
  - `(Official Video)`, `(Official Audio)`
  - `- Official Video`
- Returns cleaned title

#### `clean_artists(artists: str) -> List[str]`
- Splits artist string by separators: `;`, `,`, `&`, `feat.`, `ft.`, `featuring`
- Returns list of cleaned artist names
- Handles empty input (returns empty list)

#### `score_candidate(target_title: str, target_artists: List[str], candidate_text: str, title_weight: float = 0.65, artist_weight: float = 0.35) -> float`
- **Purpose**: Score how well a candidate matches target
- **Scoring Algorithm**:
  1. Normalize both target and candidate
  2. Title score: `fuzz.partial_ratio(normalized_title, normalized_candidate)`
  3. Artist score: Best match among all artists using `fuzz.partial_ratio()`
  4. Weighted combination: `(0.65 × title_score) + (0.35 × artist_score)`
- **Returns**: Score 0-100
- **Threshold**: 70.0 is minimum for acceptance

---

### 4. `src/utils/browser.py`

**Purpose**: Playwright browser context setup.

#### `new_context(playwright: Playwright, user_agent: Optional[str] = None, headless: bool = True) -> BrowserContext`
- Creates Chromium browser instance
- Sets user agent (default: Chrome on macOS)
- Sets viewport (1920x1080)
- Returns browser context ready for use

---

### 5. `src/utils/compliance.py`

**Purpose**: Compliance checking (robots.txt, whitelist, blocklist).

#### `robots_allows(url: str, user_agent: str = "Mozilla/5.0") -> bool`
- Checks robots.txt for URL access permission
- Returns True if allowed, False if disallowed or error

#### `is_blocked(domain: str) -> bool`
- Checks if domain is in BLOCKLIST
- Blocked domains: genius.com, azlyrics.com, lyrics.com, etc.

#### `is_whitelisted(domain: str) -> bool`
- Checks if domain is in DOMAIN_WHITELIST (for licensed scraping)
- Currently empty (not used in main flow)

**Constants**:
- `DOMAIN_WHITELIST`: Set[str] - Empty by default
- `BLOCKLIST`: Set[str] - Contains blocked domains

---

### 6. `src/utils/logger.py`

**Purpose**: Centralized logging configuration.

#### `setup_logger(name: str = "lyrics_automation", log_file: Optional[str] = None, level: int = logging.INFO, console: bool = True) -> logging.Logger`
- Creates logger with file and console handlers
- **File Handler**: Detailed format with timestamp, level, name, message
- **Console Handler**: Simpler format (level, message)
- **Default Log File**: `logs/lyrics_automation_YYYYMMDD_HHMMSS.log`
- Returns configured logger instance

#### `get_logger(name: str = "lyrics_automation") -> logging.Logger`
- Gets existing logger or creates new one
- Convenience function for accessing logger

---

## 🔄 Execution Flow (Step-by-Step)

1. **Initialization**:
   - Parse CLI arguments
   - Setup logger (file + console)
   - Read Excel file → DataFrame

2. **Validation**:
   - Check Excel file exists
   - Validate required columns (`track_name`, `artist_names`)
   - Check robots.txt for Genius.com

3. **Browser Setup**:
   - Initialize Playwright
   - Create browser context (headless by default)
   - Set timeout

4. **Processing Loop** (for each row):
   - Extract `title_raw`, `artist_raw` from DataFrame
   - Clean: `title = clean_title(title_raw)`, `artists = clean_artists(artist_raw)`
   - Build query: `"Title" Artist1 Artist2`
   - Search: `candidates = search_genius(page, query)`
   - Score: For each candidate, `score = score_candidate(title, artists, candidate_text)`
   - Select: `best_url, best_score = find_best_match(title, artists, candidates)`
   - Save: If `best_score ≥ 70`, `save_song_file(output_dir, title, artist, best_url)`
   - Pause: Sleep for `--pause-seconds`

5. **Cleanup**:
   - Close browser context
   - Log summary statistics
   - Exit

---

## 📊 Data Structures

### Input (Excel File)
- **Columns**: `track_name`, `artist_names`, `album_name`
- **Format**: `.xlsx` (pandas with openpyxl)
- **Example Row**:
  ```
  track_name: "Raanjhan (From "Do Patti")"
  artist_names: "Arijit Singh"
  album_name: "Raanjhan (From "Do Patti")"
  ```

### Output (.txt Files)
- **Location**: `genius_urls_txt/` directory
- **Filename Format**: `{Artist} - {Title}.txt`
- **Content Format**:
  ```
  Title: {cleaned_title}
  Artist(s): {original_artist_string}
  Genius URL: {genius_song_url}
  ```

### Internal Data Flow
- **DataFrame**: pandas DataFrame with song data
- **Candidates**: `List[Tuple[str, str]]` - List of (text, url) tuples
- **Scores**: `float` (0-100) - Fuzzy match scores

---

## 🛠️ Dependencies

### Core Dependencies (requirements.txt)
- `pandas>=2.0.0` - Excel reading, data manipulation
- `openpyxl>=3.1.0` - Excel file support for pandas
- `playwright>=1.40.0` - Browser automation
- `rapidfuzz>=3.0.0` - Fuzzy string matching
- `unidecode>=1.3.0` - Accent removal for normalization
- `tenacity>=8.2.0` - Retry logic (not currently used, but available)
- `beautifulsoup4>=4.12.0` - HTML parsing (not currently used, but available)
- `lxml>=4.9.0` - XML/HTML parser (not currently used, but available)

### Python Standard Library
- `argparse` - CLI argument parsing
- `logging` - Logging system
- `pathlib` - Path manipulation
- `re` - Regular expressions
- `time` - Sleep/delays
- `urllib.robotparser` - robots.txt parsing
- `urllib.parse` - URL parsing

---

## 🔍 Key Algorithms

### Fuzzy Matching Algorithm
1. **Normalization**: Convert to lowercase, remove accents, remove special chars
2. **Title Matching**: `fuzz.partial_ratio(normalized_title, normalized_candidate)` (0-100)
3. **Artist Matching**: Best match among all artists using `fuzz.partial_ratio()` (0-100)
4. **Weighted Score**: `(0.65 × title_score) + (0.35 × artist_score)` (0-100)
5. **Threshold**: Only accept if score ≥ 70.0

### Search Result Extraction
1. Navigate to Genius search URL
2. Wait for dynamic content (2 seconds)
3. Try multiple CSS selectors in priority order
4. Filter links to only `/songs/` URLs
5. Deduplicate by URL
6. Extract text and URL pairs
7. Return up to 8 candidates

---

## 🚨 Error Handling

### Exception Types Handled
- `FileNotFoundError`: Excel file missing → Exit with error message
- `PlaywrightTimeoutError`: Page load timeout → Log warning, skip song
- `KeyError`: Missing columns → Exit with error message
- `Exception`: Generic errors → Log with stack trace, continue processing

### Error Recovery
- Search failures: Log error, mark as "NOT FOUND", continue to next song
- File save failures: Log error with stack trace, continue processing
- Browser errors: Log error, close browser gracefully

---

## 📝 Logging Details

### Log Levels
- **DEBUG**: Search queries, candidate evaluation, detailed flow
- **INFO**: Song processing, successful saves, summary
- **WARNING**: Songs not found, low scores, robots.txt warnings
- **ERROR**: Exceptions, timeouts, file errors (with stack traces)

### Log Format
- **File**: `YYYY-MM-DD HH:MM:SS | LEVEL | logger_name | message`
- **Console**: `LEVEL | message`

### Log File Location
- Default: `logs/lyrics_automation_YYYYMMDD_HHMMSS.log`
- Custom: Via `--log-file` argument

---

## 🔧 Extension Points

### Adding New Search Sources
1. Create new search function similar to `search_genius()`
2. Add to `main()` processing loop
3. Update compliance checks if needed

### Modifying Matching Algorithm
- Edit `fuzzy.score_candidate()` to change weights or algorithm
- Adjust `min_score` threshold in `find_best_match()`

### Custom Output Format
- Modify `save_song_file()` to change file format
- Change `io_helpers.safe_filename()` for different naming

### Adding New Cleaners
- Add functions to `fuzzy.py` for title/artist cleaning
- Call in `main()` before searching

---

## 🧪 Testing Strategy

### Unit Testing (Not Implemented, but Recommended)
- Test `fuzzy.clean_title()` with various inputs
- Test `fuzzy.score_candidate()` with known matches
- Test `io_helpers.safe_filename()` with edge cases
- Test `fuzzy.clean_artists()` with various separators

### Integration Testing
- Use `--max-rows 1` or `--max-rows 3` for quick tests
- Use `scripts/smoke.sh` for automated testing
- Check log files for errors

### Manual Testing
- Run with `--headful` to see browser behavior
- Run with `--log-level DEBUG` for detailed logs
- Test with known songs to verify matching

---

## 🔐 Security & Compliance

### Compliance Measures
1. **No Lyrics Scraping**: Only URLs are saved, no lyric text
2. **robots.txt Checking**: Validates before accessing
3. **Rate Limiting**: Pause between requests (default 1.0s)
4. **Blocklist**: Prevents scraping from blocked domains
5. **Whitelist**: Only licensed domains allowed (currently unused)

### Data Privacy
- No user data collected
- No external API calls (except Genius.com search)
- All data stays local (Excel → .txt files)

---

## 📈 Performance Considerations

### Optimization Opportunities
- Batch processing (currently sequential)
- Parallel browser contexts (with rate limiting)
- Caching search results (avoid duplicate searches)
- Incremental processing (resume from last processed row)

### Current Performance
- ~1-2 seconds per song (search + processing)
- Depends on network speed and Genius.com response time
- 163 songs ≈ 3-5 minutes total

---

## 🐛 Known Limitations

1. **Genius.com Structure Changes**: CSS selectors may break if Genius updates their HTML
2. **No Retry Logic**: Failed searches are not retried (can be added)
3. **Sequential Processing**: Songs processed one at a time (not parallelized)
4. **No Resume Capability**: Must restart from beginning if interrupted
5. **Fixed Threshold**: Score threshold (70.0) is hardcoded

---

## 📚 Additional Resources

- **User Documentation**: See `README.md`
- **Original Specification**: See `Full_Playwright_Genius_Lyrics_Project_Prompt.md`
- **Quick Start**: Run `./start` script
- **Test Script**: Run `./scripts/smoke.sh`

---

## 🤝 For LLM Assistants

When modifying this codebase:

1. **Understand the Flow**: Read this document first to understand architecture
2. **Check Dependencies**: Verify imports and module relationships
3. **Maintain Compliance**: Never add lyrics scraping - only URLs
4. **Test Incrementally**: Use `--max-rows 1` for testing
5. **Check Logs**: Review log files for debugging
6. **Update Documentation**: Update this file if architecture changes

**Key Files to Modify**:
- `src/genius_url_finder.py` - Main logic
- `src/utils/fuzzy.py` - Matching algorithm
- `src/utils/io_helpers.py` - I/O operations
- `src/utils/compliance.py` - Compliance rules

**Files to Avoid Modifying** (unless necessary):
- `src/utils/logger.py` - Stable logging system
- `src/utils/browser.py` - Standard browser setup

---

**Last Updated**: 2025-01-15  
**Version**: 1.0  
**Maintainer**: See project README

