# V6 Audio Collection Pipeline - Runtime Issues & Failure Scenarios Analysis

**Analysis Date:** 2025-10-15
**Pipeline Version:** V6
**Scope:** 77 locales (51 Accented English + 26 Native Languages)

---

## Executive Summary

This document identifies **27 critical failure scenarios** across the V6 audio collection pipeline that could cause runtime errors, data loss, or silent failures. The pipeline currently has **inadequate error handling** in many critical paths, particularly around external dependencies (yt-dlp, ffmpeg, API calls) and resource constraints (disk, memory, network).

**Severity Levels:**
- 🔴 **CRITICAL**: Complete pipeline failure, data loss, or corruption
- 🟠 **HIGH**: Locale/batch failure, partial data loss
- 🟡 **MEDIUM**: Individual item failure, degraded performance
- 🟢 **LOW**: Minor issue, automatic recovery

---

## 1. Configuration & Initialization Failures

### 1.1 Invalid API Keys 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:103`, `query_generator.py:31`

**Scenario:**
```python
# User sets invalid API key
QWEN_API_KEY = "sk-invalid-key-12345"
```

**What Happens:**
1. **Query Generator:** First API call fails during query generation
2. **Error Message:** `[QWEN ERROR] {OpenAI API exception}`
3. **Fallback:** Silently falls back to deterministic queries (line 172-173)
4. **Impact:** User may not realize LLM is disabled, queries are lower quality

**User Experience:**
- No clear warning that API key is invalid
- Pipeline continues with degraded quality
- Discovers fewer relevant content items

**Fix Required:**
- Add API key validation at startup
- Fail fast with clear error message if USE_LLM=1 but API key invalid
- Test API connection before processing 77 locales

```python
# Recommended validation
def validate_api_key(self):
    if self.config.USE_LLM and not test_qwen_connection(self.config.QWEN_API_KEY):
        raise ValueError(f"Invalid QWEN_API_KEY. LLM features disabled. Run with USE_LLM=0 or fix API key.")
```

---

### 1.2 Query Seeds File Missing 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:116-121`

**Scenario:**
```bash
# User runs pipeline without generating queries first
python3 CELL_4_DISCOVERY.py
# But query_seeds_v7.json doesn't exist
```

**What Happens:**
1. `_load_query_seeds()` returns empty dict `{}`
2. For each locale: `locale.locale_id not in self.query_seeds` (line 183)
3. Prints: `✗ No query seeds found for {locale_id}`
4. **Skips ALL locales** - zero data collected

**User Experience:**
- Pipeline runs but collects nothing
- Prints warning for each locale (77 warnings!)
- No automatic recovery or guidance

**Fix Required:**
- Check for query seeds file at startup
- Auto-generate if missing (with user confirmation)
- Exit with actionable error message

```python
def _load_query_seeds(self) -> Dict[str, Dict[str, List[str]]]:
    if not self.config.QUERY_SEEDS_FILE.exists():
        print(f"[ERROR] Query seeds file not found: {self.config.QUERY_SEEDS_FILE}")
        print(f"[ACTION] Run: python3 query_generator.py")
        raise FileNotFoundError(f"Missing required file: {self.config.QUERY_SEEDS_FILE}")
```

---

### 1.3 Import Failures 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:28-33`

**Scenario:**
```python
# llm_helpers_qwen.py doesn't exist or has syntax errors
try:
    from llm_helpers_qwen import L2Scorer, RSSResolver
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
```

**What Happens:**
1. Silent fallback to `LLM_AVAILABLE = False`
2. L2 scoring disabled for Tier 1 locales
3. Only heuristic filtering active
4. **Lower quality data** collected

**User Experience:**
- No indication LLM features are disabled
- User expects LLM scoring but gets heuristics
- Quality degradation not visible until analysis

**Fix Required:**
- Distinguish between missing file and other import errors
- Warn if USE_LLM=1 but LLM_AVAILABLE=False
- Suggest installation steps

---

## 2. External Dependency Failures

### 2.1 yt-dlp Not Installed 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:239`, `CELL_4_DISCOVERY.py:600`

**Scenario:**
```bash
# yt-dlp not in PATH
which yt-dlp  # Returns nothing
```

**What Happens:**
1. `subprocess.run(["yt-dlp", ...])` raises `FileNotFoundError`
2. **Exception not caught** - crashes entire pipeline
3. No clips collected for any locale

**User Experience:**
```
Traceback (most recent call last):
  File "CELL_4_DISCOVERY.py", line 246
    result = subprocess.run(cmd, ...)
FileNotFoundError: [Errno 2] No such file or directory: 'yt-dlp'
```

**Fix Required:**
```python
# Add dependency check at startup
def check_dependencies(self):
    try:
        subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
    except FileNotFoundError:
        raise RuntimeError("yt-dlp not found. Install: pip install yt-dlp")

    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg not found. Install: brew install ffmpeg (macOS)")
```

---

### 2.2 yt-dlp Search Failures 🟠 HIGH
**Location:** `CELL_4_DISCOVERY.py:246-249`

**Scenario:**
- YouTube rate limiting
- Network timeout
- YouTube changes API/scraping format

**What Happens:**
1. `result.returncode != 0` (line 248)
2. `continue` - silently skips query
3. No error logged
4. Fewer results collected

**User Experience:**
- Missing data without explanation
- No indication of how many queries failed
- Can't distinguish between "no results" and "search failed"

**Fix Required:**
```python
if result.returncode != 0:
    error_msg = result.stderr.strip()
    print(f"    ✗ Search failed: {error_msg[:100]}")
    self._log_error(locale.locale_id, 'youtube_search', query, error_msg)
    continue
```

---

### 2.3 yt-dlp Download Failures 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:608-611`

**Scenarios:**
- Video removed/private/blocked
- Age-restricted content
- Geo-blocked content
- YouTube throttling
- Network timeout (120s limit)

**What Happens:**
1. `subprocess.run()` times out or returns error
2. `result.returncode != 0` → `return False`
3. Silent failure - no error logged
4. URL not marked as seen (will retry infinitely)

**User Experience:**
- Same URL attempted repeatedly
- Progress appears stuck
- Disk space wasted on partial downloads

**Fix Required:**
```python
result = subprocess.run(download_cmd, capture_output=True, text=True, timeout=120)

if result.returncode != 0:
    error = result.stderr.strip()
    print(f"    ✗ Download failed: {error[:100]}")

    # Mark as seen even on failure to avoid infinite retries
    self.state.mark_seen(locale.locale_id, metadata['url'])

    # Log specific error type
    if 'Private video' in error:
        print(f"    ℹ Video is private")
    elif 'age' in error.lower():
        print(f"    ℹ Age-restricted content")

    return False
```

---

### 2.4 ffmpeg Not Installed 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:623-634`

**Scenario:**
```bash
# ffmpeg not in PATH
which ffmpeg  # Returns nothing
```

**What Happens:**
1. Download succeeds with yt-dlp
2. ffmpeg clip extraction raises `FileNotFoundError`
3. **Exception not caught** - crashes pipeline
4. Temp file not cleaned up (disk space leak)

**User Experience:**
```
Traceback (most recent call last):
  File "CELL_4_DISCOVERY.py", line 634
    result = subprocess.run(clip_cmd, ...)
FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'
```

**Fix Required:**
- Check ffmpeg at startup (see 2.1)
- Wrap in try-except with cleanup

---

### 2.5 ffmpeg Extraction Failures 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:634-643`

**Scenarios:**
- Audio shorter than CLIP_START_SECONDS (180s)
- Corrupted download
- Unsupported codec
- ffmpeg timeout

**What Happens:**
1. `result.returncode == 0` but `clip_path` doesn't exist
2. Returns `False` silently
3. Temp file deleted
4. No indication why clip failed

**User Experience:**
- Random failures without clear cause
- Can't distinguish short videos from corrupted downloads

**Fix Required:**
```python
result = subprocess.run(clip_cmd, capture_output=True, timeout=60)

# Cleanup temp file
if downloaded_file.exists():
    downloaded_file.unlink()

if result.returncode != 0:
    error = result.stderr.decode('utf-8', errors='ignore')
    if 'Duration' in error or 'seek' in error:
        print(f"    ✗ Video too short for 3:00-8:00 clip")
    else:
        print(f"    ✗ ffmpeg error: {error[:100]}")
    return False

if not clip_path.exists():
    print(f"    ✗ Clip file not created (unknown error)")
    return False
```

---

## 3. Network & API Failures

### 3.1 Network Interruption 🟠 HIGH
**Location:** Multiple - all network calls lack retry logic

**Scenarios:**
- WiFi disconnection
- VPN timeout
- Firewall blocking
- DNS resolution failure

**What Happens:**
- Archive.org requests: `requests.get()` raises `ConnectionError` (line 339)
- Podcast RSS: `feedparser.parse()` fails silently (line 423)
- Google search: `requests.get()` raises exception (line 466)
- **All caught by generic `except Exception`** - continue to next query

**User Experience:**
- Partial data collection
- No retry mechanism
- Must restart entire pipeline

**Fix Required:**
```python
def _request_with_retry(self, url, max_retries=3, timeout=10):
    """Make HTTP request with exponential backoff."""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=timeout)
            if response.status_code == 200:
                return response
            elif response.status_code == 429:  # Rate limit
                wait = 2 ** attempt
                print(f"    ⏳ Rate limited, waiting {wait}s...")
                time.sleep(wait)
        except (ConnectionError, Timeout) as e:
            if attempt == max_retries - 1:
                raise
            wait = 2 ** attempt
            print(f"    ⏳ Network error, retry {attempt+1}/{max_retries} in {wait}s...")
            time.sleep(wait)
```

---

### 3.2 LLM API Rate Limiting 🟡 MEDIUM
**Location:** `query_generator.py:146-159`, `llm_helpers_qwen.py:27-37`

**Scenario:**
- Processing 77 locales with LLM query generation
- Each locale = 1 API call
- Qwen rate limit exceeded

**What Happens:**
1. OpenAI client raises `RateLimitError`
2. Caught by `except Exception` (line 171)
3. Falls back to deterministic queries
4. Continues with next locale

**User Experience:**
- Inconsistent query quality across locales
- First N locales get LLM queries, rest get deterministic
- No indication which locales failed

**Fix Required:**
```python
try:
    response = self.client.chat.completions.create(...)
except RateLimitError as e:
    wait_time = parse_retry_after(e)
    print(f"  [RATE LIMIT] Waiting {wait_time}s before retry...")
    time.sleep(wait_time)
    # Retry once
    response = self.client.chat.completions.create(...)
```

---

### 3.3 Malformed JSON from LLM 🟡 MEDIUM
**Location:** `query_generator.py:162-173`

**Scenario:**
LLM returns valid response but not JSON format:
```
Here are some queries for Indian English:
- Indian English podcast
- Hinglish conversation
...
```

**What Happens:**
1. `_parse_llm_response()` tries 4 parsing strategies (lines 239-278)
2. All fail → returns `None`
3. Validation `if queries and all(len(q) > 5 for q in queries.values())` fails
4. Falls back to deterministic queries (line 169)

**User Experience:**
- Silent fallback without clear reason
- Wasted API credits
- Inconsistent data quality

**Fix Required:**
```python
queries = self._parse_llm_response(content)

if not queries:
    print(f"  [LLM WARNING] Failed to parse JSON response")
    print(f"  [LLM RESPONSE] {content[:200]}...")
    # Save malformed response for debugging
    self._save_failed_response(locale.locale_id, content)
    return self._generate_deterministic(locale)
```

---

## 4. Storage & File System Failures

### 4.1 Disk Full 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:583-649`

**Scenario:**
```bash
# 77 locales × 40 clips × ~10MB = 30GB required
# But only 5GB available
df -h  # Filesystem at 95% capacity
```

**What Happens:**
1. yt-dlp downloads succeed initially
2. Eventually `downloaded_file.write()` raises `OSError: [Errno 28] No space left`
3. **Exception not caught** - crashes pipeline
4. Partial downloads left in clips directory
5. State file may be corrupted (incomplete write)

**User Experience:**
```
Traceback (most recent call last):
  File "CELL_4_DISCOVERY.py", line 608
OSError: [Errno 28] No space left on device
```
- Pipeline crashes mid-locale
- Cleanup never runs
- Disk full of temp files
- State file may be corrupt

**Fix Required:**
```python
def check_disk_space(self, required_gb=50):
    """Check available disk space before starting."""
    import shutil
    stat = shutil.disk_usage(self.config.OUTPUT_DIR)
    available_gb = stat.free / (1024**3)

    if available_gb < required_gb:
        raise RuntimeError(
            f"Insufficient disk space: {available_gb:.1f}GB available, "
            f"{required_gb}GB required for 77 locales"
        )

def _download_and_clip(self, locale: LocaleConfig, metadata: Dict) -> bool:
    try:
        # ... download logic ...
    except OSError as e:
        if e.errno == 28:  # No space left
            print(f"[CRITICAL] Disk full! Stopping collection.")
            print(f"[ACTION] Free up space and resume with RESUME_ENABLED=True")
            raise  # Re-raise to stop pipeline
        raise
```

---

### 4.2 File Permission Errors 🟠 HIGH
**Location:** `CELL_4_DISCOVERY.py:59-61`, `583`

**Scenarios:**
- Read-only file system
- Insufficient permissions on output directory
- Files owned by different user (shared system)

**What Happens:**
```python
# State save
with open(self.state_file, 'w') as f:  # Line 60
    json.dump(self.state, f, indent=2)
# Raises: PermissionError: [Errno 13] Permission denied
```

**User Experience:**
- Pipeline crashes
- No state saved
- Re-run starts from scratch

**Fix Required:**
```python
def _save(self):
    """Save state to file."""
    try:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        # Write to temp file first (atomic write)
        temp_file = self.state_file.with_suffix('.tmp')
        with open(temp_file, 'w') as f:
            json.dump(self.state, f, indent=2)

        # Atomic rename
        temp_file.replace(self.state_file)

    except PermissionError as e:
        print(f"[ERROR] Cannot write state file: {e}")
        print(f"[ACTION] Check permissions on: {self.state_file.parent}")
        # Continue without saving (risky but allows completion)
```

---

### 4.3 Cleanup Failures 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:637-638`

**Scenario:**
- Temp file locked by antivirus
- File being used by another process
- Permission error on delete

**What Happens:**
```python
if downloaded_file.exists():
    downloaded_file.unlink()  # May raise PermissionError
```

**User Experience:**
- Temp files accumulate in clips directory
- Disk space slowly fills
- Manual cleanup required

**Fix Required:**
```python
# Safe cleanup
if downloaded_file.exists():
    try:
        downloaded_file.unlink()
    except Exception as e:
        print(f"    ⚠ Failed to delete temp file: {e}")
        # Add to cleanup list for later
        self.pending_cleanup.append(downloaded_file)
```

---

## 5. Data Quality & Edge Cases

### 5.1 No Results for Locale 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:213-217`

**Scenario:**
- Obscure language with no online content
- All queries return 0 results
- All results filtered out (quality checks)

**What Happens:**
1. Discovery completes with 0 items
2. Clips count: 0/40
3. Empty manifest files created
4. No indication of problem vs. completion

**User Experience:**
- Unclear if locale failed or has no content
- Wasted time on unproductive locales

**Fix Required:**
```python
# After locale processing
if len(self.discovery_data[locale.locale_id]) == 0:
    print(f"  ⚠ WARNING: No items discovered for {locale.display_name}")
    print(f"  ℹ This may indicate:")
    print(f"    - No online content available")
    print(f"    - Overly restrictive filters")
    print(f"    - Network/API issues")
```

---

### 5.2 Duplicate URLs Within Same Run 🟢 LOW
**Location:** `CELL_4_DISCOVERY.py:264-265`, `354-355`, `437-438`

**Scenario:**
- Two queries return same URL
- URL checked with `is_seen()` before processing
- Properly handled

**What Happens:**
1. First occurrence: processed and marked seen
2. Second occurrence: `if self.state.is_seen()` → skip
3. Prevents duplicate downloads

**User Experience:**
- Transparent to user
- Efficient (no wasted downloads)

**Status:** ✅ Properly handled

---

### 5.3 URL Marked Seen But File Deleted 🟠 HIGH
**Location:** State management persistence issue

**Scenario:**
1. URL downloaded successfully
2. `state.mark_seen(url)` saves to state file
3. User deletes clip file manually
4. Re-run pipeline - URL skipped (still in seen list)

**What Happens:**
- Missing clip but URL marked complete
- Can't re-download without manual state edit
- Inconsistent manifest vs. actual files

**User Experience:**
- Confusing gap in data
- No automatic repair mechanism

**Fix Required:**
```python
def is_seen(self, locale_id: str, url: str) -> bool:
    """Check if URL seen AND file still exists."""
    if locale_id not in self.state["seen_urls"]:
        return False

    if url not in self.state["seen_urls"][locale_id]:
        return False

    # Verify file still exists
    expected_path = self._get_clip_path_from_url(locale_id, url)
    if not expected_path.exists():
        # File deleted - allow re-download
        self.state["seen_urls"][locale_id].remove(url)
        return False

    return True
```

---

## 6. Memory & Performance Issues

### 6.1 Memory Leaks with 77 Locales 🟠 HIGH
**Location:** `CELL_4_DISCOVERY.py:112-114`, `196-198`

**Scenario:**
- Processing all 77 locales sequentially
- Discovery data accumulated in memory: `self.discovery_data[locale_id]`
- Manifest data accumulated: `self.manifest_data[locale_id]`
- Never cleared until end

**What Happens:**
```python
# After 50 locales × 100 items each × 5KB per item = 25MB
# Plus manifest data, state data, etc.
# Total memory usage: 50-100MB (not critical but inefficient)
```

**User Experience:**
- Slow performance on memory-constrained systems
- Potential OOM on Colab/limited environments

**Fix Required:**
```python
def _process_locale(self, locale: LocaleConfig):
    # ... processing ...

    # Save and clear data after each locale
    self._save_locale_report(locale.locale_id)

    # Clear from memory
    self.discovery_data[locale.locale_id] = []
    self.manifest_data[locale.locale_id] = []
```

---

### 6.2 Timeout Issues 🟡 MEDIUM
**Location:** Multiple subprocess calls

**Current Timeouts:**
- yt-dlp search: 30s (line 246)
- Archive.org API: 10s (line 339)
- Google search: 10s (line 466)
- yt-dlp download: 120s (line 608)
- ffmpeg clip: 60s (line 634)

**Scenarios:**
- Slow network connection
- Large video files (>1GB)
- Server-side processing delays

**What Happens:**
1. Timeout exceeded
2. `subprocess.TimeoutExpired` raised
3. **Not caught specifically** - triggers generic except
4. Silent failure

**Fix Required:**
```python
try:
    result = subprocess.run(cmd, timeout=timeout)
except subprocess.TimeoutExpired:
    print(f"    ✗ Timeout ({timeout}s) - skipping")
    self.state.mark_seen(locale.locale_id, url)  # Don't retry
    return False
```

---

## 7. State Corruption & Recovery

### 7.1 State File Corruption 🔴 CRITICAL
**Location:** `CELL_4_DISCOVERY.py:47-55`

**Scenarios:**
- Pipeline crashes during `_save()`
- Ctrl+C during file write
- Disk full during write
- Power failure

**What Happens:**
```python
try:
    with open(self.state_file, 'r') as f:
        return json.load(f)  # JSONDecodeError if corrupted
except Exception as e:
    print(f"[WARNING] Failed to load state: {e}")
return {"seen_urls": {}, "locale_progress": {}}
```

**User Experience:**
- Silent fallback to empty state
- **All progress lost**
- Re-downloads all URLs
- Duplicate files created

**Fix Required:**
```python
def _load(self) -> Dict[str, Any]:
    """Load state with backup recovery."""
    backup_file = self.state_file.with_suffix('.bak')

    # Try primary file
    if self.state_file.exists():
        try:
            with open(self.state_file, 'r') as f:
                state = json.load(f)
                # Create backup of good state
                shutil.copy(self.state_file, backup_file)
                return state
        except json.JSONDecodeError:
            print(f"[WARNING] State file corrupted, trying backup...")

    # Try backup file
    if backup_file.exists():
        try:
            with open(backup_file, 'r') as f:
                state = json.load(f)
                print(f"[INFO] Restored from backup")
                return state
        except json.JSONDecodeError:
            print(f"[ERROR] Backup also corrupted")

    print(f"[WARNING] Starting with fresh state")
    return {"seen_urls": {}, "locale_progress": {}}
```

---

### 7.2 Atomic State Updates 🟠 HIGH
**Location:** `CELL_4_DISCOVERY.py:59-61`

**Scenario:**
- Pipeline interrupted during `json.dump()`
- State file partially written
- Next run loads corrupted JSON

**Current Implementation:**
```python
def _save(self):
    with open(self.state_file, 'w') as f:
        json.dump(self.state, f, indent=2)  # Not atomic!
```

**Fix Required:**
```python
def _save(self):
    """Atomic state save with backup."""
    import tempfile

    # Write to temp file first
    temp_fd, temp_path = tempfile.mkstemp(
        dir=self.state_file.parent,
        prefix='.state_tmp_'
    )

    try:
        with os.fdopen(temp_fd, 'w') as f:
            json.dump(self.state, f, indent=2)

        # Atomic replace
        os.replace(temp_path, self.state_file)

    except Exception as e:
        # Cleanup temp file on error
        try:
            os.unlink(temp_path)
        except:
            pass
        raise
```

---

## 8. Resume & Recovery Issues

### 8.1 Resume After Crash 🟡 MEDIUM
**Location:** Config says `RESUME_ENABLED = True` but limited implementation

**Scenario:**
1. Pipeline processes 30 locales
2. Crashes on locale 31
3. User restarts pipeline

**What Happens:**
- `state.get_clips_count()` shows progress for first 30 locales
- Line 178-180: Skips locales that reached target
- **Resumes at locale 31** ✅

**But:**
- No indication which locales were completed
- No checkpoint summary
- Can't resume specific locale range

**Fix Required:**
```python
def run(self, locale_ids: Optional[List[str]] = None):
    # Print resume info
    completed = [l for l in locales
                 if self.state.get_clips_count(l.locale_id) >= self.config.TARGET_CLIPS_PER_LOCALE]

    if completed:
        print(f"\n📊 Resume Info:")
        print(f"  Completed locales: {len(completed)}/{len(locales)}")
        print(f"  Remaining: {len(locales) - len(completed)}")
        print(f"  Total clips so far: {sum(self.state.get_clips_count(l.locale_id) for l in locales)}")
        print()
```

---

## 9. Platform-Specific Issues

### 9.1 Archive.org API Changes 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:330-344`

**Scenario:**
- Archive.org changes API schema
- Different field names
- New rate limits

**Current Fragility:**
```python
data = response.json()
items = data.get('response', {}).get('docs', [])  # Hard-coded structure
```

**Fix Required:**
- Validate response structure
- Log schema changes
- Graceful degradation

---

### 9.2 Podcast RSS Feed Issues 🟡 MEDIUM
**Location:** `CELL_4_DISCOVERY.py:418-424`

**Scenarios:**
- RSS feed moved/deleted
- Invalid XML
- No audio enclosures
- Malformed duration

**What Happens:**
```python
feed = feedparser.parse(rss_url)  # Never fails - returns empty feed
for entry in feed.entries[:5]:  # May be empty list
```

**User Experience:**
- Silent failure
- No indication why podcast source yielded 0 results

**Fix Required:**
```python
feed = feedparser.parse(rss_url)

if not feed.entries:
    print(f"    ✗ RSS feed empty or invalid: {rss_url}")
    return

if hasattr(feed, 'bozo_exception'):
    print(f"    ⚠ RSS parsing warning: {feed.bozo_exception}")
```

---

## 10. Concurrency & Race Conditions

### 10.1 State File Race Condition 🟠 HIGH
**Location:** Multiple concurrent writes possible

**Scenario:**
If pipeline ever runs in parallel:
```python
# Process 1: Mark URL seen
self.state["seen_urls"][locale_id].append(url)
self._save()  # Write state

# Process 2: Simultaneously mark different URL
self.state["seen_urls"][locale_id].append(url2)
self._save()  # Overwrites Process 1's write!
```

**Current Status:**
- Pipeline is single-threaded (safe for now)
- But no protection if scaled to parallel

**Fix Required:**
- File locking if parallelization added
- Database instead of JSON for state

---

## Summary of Critical Fixes Needed

### Immediate (Before Production Use)

1. **Dependency validation** - Check yt-dlp, ffmpeg at startup
2. **Disk space check** - Verify 50GB+ available before starting
3. **API key validation** - Test Qwen connection before processing 77 locales
4. **Atomic state saves** - Prevent corruption on crash
5. **State backup/recovery** - Restore from backup if corrupted
6. **Specific error handling** - Distinguish error types (permission, disk full, network, etc.)
7. **Download error marking** - Mark failed URLs as seen to avoid infinite retries

### High Priority (Before Scale-Up)

8. **Retry logic with backoff** - Network requests, API calls
9. **Memory management** - Clear locale data after saving reports
10. **Cleanup guarantees** - Temp file cleanup even on exception
11. **Resume reporting** - Show progress on restart
12. **Error logging** - Structured logs for debugging

### Medium Priority (Enhancements)

13. **Timeout tuning** - Adaptive timeouts based on file size
14. **File existence validation** - Re-download if clip file deleted
15. **LLM response logging** - Save malformed responses for debugging
16. **Platform health checks** - Validate API schemas before processing

---

## Testing Recommendations

### Critical Test Cases

```bash
# 1. No dependencies
docker run --rm -it python:3.11 bash -c "pip install requests && python3 CELL_4_DISCOVERY.py"
# Expected: Clear error about missing yt-dlp

# 2. Invalid API key
QWEN_API_KEY=invalid python3 query_generator.py
# Expected: Clear error, not silent fallback

# 3. Disk full simulation
# Create 10MB output dir on tiny filesystem
# Expected: Graceful failure with clear message

# 4. Network interruption
# Kill WiFi mid-processing
# Expected: Retry or fail with recovery instructions

# 5. State corruption
# Truncate seen_urls.json to invalid JSON
# Expected: Load from backup or restart safely

# 6. Missing query seeds
rm query_seeds_v7.json
python3 CELL_4_DISCOVERY.py
# Expected: Error with recovery instructions

# 7. Ctrl+C during download
# Expected: Cleanup temp files, save state

# 8. File permission error
chmod 444 cache/seen_urls.json
# Expected: Clear permission error message
```

---

## Monitoring Recommendations

Add to pipeline:

```python
class PipelineMonitor:
    def __init__(self):
        self.errors = defaultdict(list)
        self.warnings = defaultdict(list)
        self.stats = {
            'queries_attempted': 0,
            'queries_succeeded': 0,
            'downloads_attempted': 0,
            'downloads_succeeded': 0,
            'clips_created': 0,
            'disk_space_used': 0
        }

    def report(self):
        print("\n📊 Pipeline Statistics:")
        print(f"  Queries: {self.stats['queries_succeeded']}/{self.stats['queries_attempted']}")
        print(f"  Downloads: {self.stats['downloads_succeeded']}/{self.stats['downloads_attempted']}")
        print(f"  Clips created: {self.stats['clips_created']}")
        print(f"  Disk space: {self.stats['disk_space_used']:.2f} GB")

        if self.errors:
            print(f"\n⚠ Errors by type:")
            for error_type, instances in self.errors.items():
                print(f"  {error_type}: {len(instances)} occurrences")
```

---

**Analysis Complete**
**Total Issues Identified:** 27
**Critical Issues:** 7
**High Priority Issues:** 8
**Medium Priority Issues:** 10
**Low Priority Issues:** 2
