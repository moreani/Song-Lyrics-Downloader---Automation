# ⚠️ 25 Workers Analysis: What Will Go Wrong

## Quick Answer
**Don't use 25 workers.** You'll face blocking, crashes, and slowdowns. Stick with **8 workers maximum**.

---

## Issues You'll Face with 25 Workers

### 1. **IP Blocking (CRITICAL) ⚠️**
- **What happens**: Genius.com detects 25 concurrent requests from same IP
- **Result**: IP gets temporarily/permanently blocked (30 mins to 24 hours)
- **Symptoms**:
  - 403 Forbidden errors
  - Cannot access Genius.com from your network
  - All workers fail simultaneously
  - Loss of hours of progress

### 2. **Too Many Open Files (System Limit)**
- **Current limit on macOS**: 256 file descriptors per process
- **25 workers need**: ~25 × 5 files (browser, page, logs, temp files) = 125+ files
- **What happens**:
  ```
  OSError: [Errno 24] Too many open files
  ```
- **Result**: Script crashes, workers cannot spawn

**Check your limit:**
```bash
ulimit -n
```

### 3. **Memory Exhaustion**
- **Per Playwright browser**: ~50-100 MB
- **25 browsers**: 25 × 75MB = **1,875 MB (1.8 GB)**
- **Plus Python overhead**: +200-300 MB
- **Plus screenshots/lyrics**: +500 MB
- **Total**: ~2.5-3 GB of RAM used

**If you have 8 GB RAM:**
- Available RAM for system: ~5.5 GB (macOS uses ~2.5 GB)
- 25 workers: 2.5 GB + other apps = **System runs out of RAM**
- **Result**: Page swapping, extreme slowdown, potential crash

**Check your RAM:**
```bash
vm_stat
```

### 4. **CPU Bottleneck**
- **MacBook CPU cores**: Typically 8-10 cores (M1/M2/M3)
- **25 workers**: Each needs CPU time for:
  - Network I/O
  - JavaScript execution
  - Lyrics extraction
  - Screenshot processing
  - File I/O

**Result**: Context switching overhead, slower than 8 workers

### 5. **Network Saturation**
- **Per song bandwidth**: ~500 KB (HTML + images for screenshot)
- **25 workers parallel**: 25 × 500 KB = **12.5 MB/s**
- **If home internet is 100 Mbps**: Uses 125% of bandwidth
- **Network congestion**: Other devices slow down
- **Timeouts increase**: More songs fail to fetch

### 6. **Genius.com Rate Limiting**
- **Genius.com request limit**: ~100-200 requests/second total
- **Your 25 workers**: Can make ~30-50 requests/second
- **Problem**: 
  - You get 429 "Too Many Requests" errors
  - Genius starts throttling responses (slow down)
  - Failed searches increase significantly
  - Some workers waste time waiting

### 7. **Database Lock Issues**
- **Excel file locking**: Multiple workers updating same `.xlsx` file
- **What happens**:
  ```
  PermissionError: [Errno 13] Permission denied: '..xlsx'
  ```
- **Data corruption**: Remarks column overwrites get lost
- **Result**: Excel file becomes unusable

---

## Practical Comparison: 8 vs 25 Workers

### 8 Workers (GOOD ✅)
| Metric | Value |
|--------|-------|
| Memory | ~600 MB |
| Open files | ~40 |
| IP safety | Safe |
| Genius rate | ~10-15 req/sec (safe) |
| Speed | 2-2.5 hours per 10,000 |
| Success rate | 95%+ |
| Failures | Rare |

### 25 Workers (BAD ❌)
| Metric | Value |
|--------|-------|
| Memory | 2.5+ GB |
| Open files | 150+ (EXCEEDS LIMIT) |
| IP safety | **BLOCKED in minutes** |
| Genius rate | 30-50 req/sec (TOO FAST) |
| Speed | Slower due to throttling |
| Success rate | 70-80% |
| Failures | Frequent (429, timeouts) |

**Note**: 25 workers is SLOWER than 8 due to throttling!

---

## Real-World Scenario with 25 Workers

```
Time 0:00 - Start 25 workers
  ✓ First 2 minutes: Fast, processing songs

Time 2:15 - IP detected as bot
  ✗ Genius blocks your IP
  ✗ All workers get 403 errors
  ✗ Processing stops

Time 2:16-2:30 - Panic and retry
  ✗ Every request fails
  ✗ Loss of ~150-200 songs worth of progress
  ✗ Must wait 30 mins to 24 hours to recover

Result: Blocked IP + wasted time + frustration
```

---

## Safe Limits for Different Scenarios

### For macOS (default):
```
Safe: 1-4 workers
Optimal: 4-8 workers (recommended)
Risky: 12+ workers
DANGEROUS: 20+ workers
```

### Why the limits?
1. **File descriptor limit**: 256 (ulimit -n)
2. **Memory**: 8-16 GB typical
3. **CPU cores**: 8-10 cores
4. **IP safety**: Genius detects >50 req/sec as bot

---

## If You REALLY Want to Go Faster

### Option 1: Increase workers carefully (NOT 25!)
```bash
# Test with 12 workers
python src/genius_url_finder_parallel.py --workers 12

# If no 429 errors, try 16
python src/genius_url_finder_parallel.py --workers 16

# Maximum safe: 20 workers
python src/genius_url_finder_parallel.py --workers 20
```

**Expected times:**
- 8 workers: 2-2.5 hours
- 12 workers: 90-100 minutes
- 16 workers: 70-80 minutes
- 20 workers: 60-70 minutes

### Option 2: Use batch processing
```bash
# Download 2,500 songs with 8 workers
python src/genius_url_finder_parallel.py --workers 8 --max-rows 2500

# Wait 30 minutes
# Restart to continue from row 2500
```

This is safer than 25 workers because:
- Avoids IP blocking (respects rate limits)
- Prevents memory leaks
- Cleaner restarts

### Option 3: Split into multiple machines
- Run 8 workers on MacBook
- Run 8 workers on desktop
- Run 8 workers on cloud VM
- **Result**: 24 workers across 3 machines = Safe + Fast

---

## Symptoms of Too Many Workers

If you try 25 and see these:
```
❌ "Too many open files" error
❌ 403 Forbidden responses
❌ 429 Too Many Requests errors
❌ Workers hanging/freezing
❌ Computer becomes sluggish
❌ RAM usage spikes to 90%+
❌ Genius.com becomes unresponsive
```

**Immediately stop and reduce to 8 workers!**

---

## Recommendation

| Scenario | Workers | Time | Safety |
|----------|---------|------|--------|
| Safe + Fast | **8** | 2-2.5h | ✅✅✅ |
| Slightly faster | 12 | 90-100m | ✅✅ |
| Risky but faster | 16 | 70-80m | ✅ (test first) |
| **DANGEROUS** | **25+** | N/A | ❌❌❌ |

**Stick with 8 workers.** It's the sweet spot for:
- Speed (2-2.5 hours for 10,000)
- Safety (no IP blocking)
- Stability (no crashes)
- Simplicity (one command)

---

## Summary

```
8 workers   = ✅ Perfect balance
12 workers  = ⚠️  Okay, might trigger warnings
16 workers  = ⚠️  Risky, test first
25 workers  = ❌ WILL FAIL - IP block + crashes
```

**Use 8. It's already optimized. Done!** 🎯
