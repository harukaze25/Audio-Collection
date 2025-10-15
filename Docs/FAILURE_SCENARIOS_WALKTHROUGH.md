# V6 Pipeline - Failure Scenarios User Experience Walkthrough

This document shows **exactly** what users will see and experience when things go wrong.

---

## Scenario 1: Invalid API Key

### What User Does
```bash
export QWEN_API_KEY="sk-wrong-key-12345"
python3 query_generator.py
```

### What User Sees
```
================================================================================
GENERATING QUERIES FOR 77 LOCALES
================================================================================

📝 Generating Tier 1 queries (51 locales)...
  [1/51] United States (English)... [QWEN ERROR] Error code: 401 - {'error': {'message': 'Incorrect API key provided', 'type': 'invalid_request_error'}}
[LLM WARNING] Incomplete response for US_EN, using fallback
✓ 38 queries
  [2/51] United Kingdom (English)... [QWEN ERROR] Error code: 401 - {'error': {'message': 'Incorrect API key provided', 'type': 'invalid_request_error'}}
[LLM WARNING] Incomplete response for UK_EN, using fallback
✓ 38 queries
  ...continues for all 77 locales...
```

### What User Doesn't Realize
- All queries are deterministic (lower quality)
- Wasted 10+ minutes waiting for "fallback" for every locale
- No clear indication to fix API key
- Pipeline appears successful but with degraded quality

### Impact
- 30-40% fewer relevant results discovered
- Collection completes but with poor quality data
- User doesn't know until data analysis

---

## Scenario 2: Missing yt-dlp

### What User Does
```bash
# Fresh system, yt-dlp not installed
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
================================================================================
V6 AUDIO COLLECTION - DISCOVERY PIPELINE
================================================================================
Locales to process: 77
LLM enabled: True
================================================================================

================================================================================
[1/77] PROCESSING: United States (English) (US_EN)
================================================================================

📊 Locale Info:
  Tier: 1 (Accented English)
  Language: English
  Target: 100 hours
  Current clips: 0/40
  Queries: 20 YT, 10 Archive, 8 Podcast

🔍 YouTube Discovery...
  [1/20] Query: United States podcast interview conversation...
Traceback (most recent call last):
  File "/Users/greenmachine2.0/DAI REQUEST/v6_script/CELL_4_DISCOVERY.py", line 246, in _discover_youtube
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
  File "/usr/lib/python3.11/subprocess.py", line 548, in run
    with Popen(*popenargs, **kwargs) as process:
  File "/usr/lib/python3.11/subprocess.py", line 1024, in __init__
    self._execute_child(args, executable, preexec_fn, close_fds,
  File "/usr/lib/python3.11/subprocess.py", line 1901, in _execute_child
    raise child_exception_type(errno_num, err_msg, err_filename)
FileNotFoundError: [Errno 2] No such file or directory: 'yt-dlp'
```

### User Experience
- **Immediate crash** on first YouTube query
- No helpful error message about installation
- Must Google the error to understand problem
- No progress saved (crashed before completing any locale)

### Time Wasted
- 5-10 minutes debugging traceback
- Googling "FileNotFoundError yt-dlp"
- Finding correct installation method
- Restarting from scratch

---

## Scenario 3: Missing Query Seeds File

### What User Does
```bash
# Skips query generation step
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
================================================================================
V6 AUDIO COLLECTION - DISCOVERY PIPELINE
================================================================================
Locales to process: 77
LLM enabled: True
================================================================================

================================================================================
[1/77] PROCESSING: United States (English) (US_EN)
================================================================================

📊 Locale Info:
  Tier: 1 (Accented English)
  Language: English
  Target: 100 hours
  Current clips: 0/40
  Queries: 0 YT, 0 Archive, 0 Podcast

  ✗ No query seeds found for US_EN

================================================================================
[2/77] PROCESSING: United Kingdom (English) (UK_EN)
================================================================================

📊 Locale Info:
  Tier: 1 (Accented English)
  Language: English
  Target: 100 hours
  Current clips: 0/40
  Queries: 0 YT, 0 Archive, 0 Podcast

  ✗ No query seeds found for UK_EN

... repeats 77 times ...

================================================================================
✅ DISCOVERY PIPELINE COMPLETE
================================================================================

📊 Saving reports...
  ✓ All reports saved
```

### What User Experiences
- Pipeline appears to run successfully
- Prints "COMPLETE" message
- Creates empty report files
- **Zero data collected**
- User doesn't realize until checking output

### Time Wasted
- 2-3 minutes waiting for "complete" run
- 10+ minutes debugging why no clips exist
- Reading code to find query seeds requirement
- Running query generator and restarting

---

## Scenario 4: Disk Full During Collection

### What User Does
```bash
# Start with 15GB free space
# Estimate: 77 locales × 40 clips × 10MB = 30GB needed
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
================================================================================
[23/77] PROCESSING: Malaysia (English) (MY_EN)
================================================================================
...
🔍 YouTube Discovery...
  [5/20] Query: Malaysian English podcast...
    ✓ Clipped: MY_EN_youtube_Malaysian_podcast_interview_a3f2b8e1.wav
  [6/20] Query: Manglish conversation talk show...
Traceback (most recent call last):
  File "/Users/greenmachine2.0/DAI REQUEST/v6_script/CELL_4_DISCOVERY.py", line 608, in _download_and_clip
    result = subprocess.run(download_cmd, capture_output=True, text=True, timeout=120)
...
OSError: [Errno 28] No space left on device
```

### System State After Crash
```bash
# Disk completely full
$ df -h
Filesystem      Size   Used  Avail Capacity
/dev/disk1     500G   500G     0B   100%

# Temp files left behind
$ ls -lh clips/MY_EN/
total 2.1G
-rw-r--r--  temp_a3f2b8e1.tmp      523M
-rw-r--r--  temp_f8e2c3d4.tmp      891M
-rw-r--r--  temp_b4d9e7a2.tmp      712M
# 2GB+ of garbage temp files

# State file may be corrupted
$ cat cache/seen_urls.json
{"seen_urls": {"US_EN": ["https://..."], "UK_EN": [
# Truncated mid-write!
```

### Recovery Steps User Must Take
1. Find and delete temp files manually
2. Free up 30GB of space
3. Check if state file is corrupted
4. Restart pipeline (may re-download if state corrupt)

### Time Lost
- **All progress for locale 23** (MY_EN) lost
- 30+ minutes of previous download time
- 15+ minutes debugging and cleanup
- Potential re-download of previous locales if state corrupted

---

## Scenario 5: Network Interruption During Run

### What User Does
```bash
# Start pipeline on coffee shop WiFi
python3 CELL_4_DISCOVERY.py

# WiFi drops after 30 minutes
```

### What User Sees
```
================================================================================
[15/77] PROCESSING: Japan (English) (JP_EN)
================================================================================

🔍 YouTube Discovery...
  [3/20] Query: Japanese English podcast interview...
    ✗ Error: [WinError 10054] An existing connection was forcibly closed
  [4/20] Query: Japanese accent vlog conversation...
    ✗ Error: HTTPSConnectionPool(host='www.youtube.com', port=443): Max retries exceeded
  [5/20] Query: Japan podcast English learning...
    ✗ Error: [Errno 8] nodename nor servname provided, or not known

🔍 Archive.org Discovery...
  [1/10] Query: Japanese English audio interview...
    ✗ Error: HTTPSConnectionPool(host='archive.org', port=443): Max retries exceeded
  [2/10] Query: Japan English conversation audio...
    ✗ Error: Connection reset by peer

🔍 Podcast Discovery...
  [1/8] Query: Japanese English podcast...
    ✗ Error: [Errno 8] nodename nor servname provided, or not known

📊 Locale Summary:
  Discovered: 2 items
  Clipped: 0 new clips
  Total clips: 0/40

================================================================================
[16/77] PROCESSING: South Korea (English) (KR_EN)
================================================================================
... continues with errors for all remaining locales ...
```

### What Happens
- No retry logic - every request fails immediately
- Pipeline continues through all 62 remaining locales
- Wastes 10+ minutes trying each locale
- Partial data from first 14 locales only
- No graceful pause or error detection

### User Must
- Manually stop pipeline (Ctrl+C)
- Reconnect to network
- Figure out how to resume from locale 15
- Edit config to restart at specific locale (not documented)

---

## Scenario 6: yt-dlp Download Times Out

### What User Does
```bash
# User in region with slow YouTube CDN
# Downloads take 5+ minutes each
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
🔍 YouTube Discovery...
  [1/20] Query: Indian English podcast interview...
    ✓ Clipped: IN_EN_youtube_Indian_podcast_a1b2c3d4.wav
  [2/20] Query: Hinglish conversation vlog...
    [waits 2 minutes...]
    ✗ Clip failed: Command 'yt-dlp ...' timed out after 120 seconds
  [3/20] Query: India English discussion...
    [waits 2 minutes...]
    ✗ Clip failed: Command 'yt-dlp ...' timed out after 120 seconds
  [4/20] Query: Indian accent podcast...
    [waits 2 minutes...]
    ✗ Clip failed: Command 'yt-dlp ...' timed out after 120 seconds
```

### Experience
- **50% of downloads time out** (2 min each)
- Pipeline takes 3-4x longer than expected
- URLs not marked as seen (will retry on next run - infinite loop!)
- User wastes hours watching timeout messages

### If User Restarts
```bash
# Next day with better connection
python3 CELL_4_DISCOVERY.py
```
- **Same URLs attempted again** (not marked seen)
- Same timeouts if connection still slow
- No way to skip problematic URLs
- Stuck in infinite retry loop

---

## Scenario 7: ffmpeg Missing

### What User Does
```bash
# Install yt-dlp but forget ffmpeg
pip install yt-dlp
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
🔍 YouTube Discovery...
  [1/20] Query: United States podcast interview...
Traceback (most recent call last):
  File "/Users/greenmachine2.0/DAI REQUEST/v6_script/CELL_4_DISCOVERY.py", line 634, in _download_and_clip
    result = subprocess.run(clip_cmd, capture_output=True, timeout=60)
...
FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'
```

### What Happened Behind Scenes
1. yt-dlp successfully downloaded 200MB video file
2. Saved to: `clips/US_EN/temp_a1b2c3d4.tmp.wav`
3. ffmpeg extraction failed
4. Exception raised **before cleanup runs**
5. 200MB temp file **left on disk**
6. Pipeline crashes

### After 10 Failed Attempts
```bash
$ ls -lh clips/US_EN/
total 2.3G
-rw-r--r--  temp_a1b2c3d4.tmp.wav  234M
-rw-r--r--  temp_f8e2c3d4.tmp.wav  198M
-rw-r--r--  temp_b4d9e7a2.tmp.wav  312M
-rw-r--r--  temp_c7f3a8b1.tmp.wav  287M
... 10 temp files totaling 2.3GB of wasted space
```

### User Must
1. Install ffmpeg
2. Manually delete all temp files
3. Restart pipeline from scratch

---

## Scenario 8: Malformed LLM Response

### What User Does
```bash
# Qwen API returns text instead of JSON
python3 query_generator.py
```

### What User Sees
```
📝 Generating Tier 1 queries (51 locales)...
  [1/51] United States (English)... ✓ 38 queries
  [2/51] United Kingdom (English)... ✓ 38 queries
  [3/51] Australia (English)... ✓ 38 queries
  [4/51] Canada (English)... [LLM WARNING] Incomplete response for CA_EN, using fallback
✓ 38 queries
  [5/51] New Zealand (English)... ✓ 38 queries
  [6/51] Ireland (English)... [LLM WARNING] Incomplete response for IE_EN, using fallback
✓ 38 queries
```

### What User Doesn't Know
- Which locales got LLM queries vs. fallback
- Why some failed (API glitch? Rate limit? Bad response?)
- Whether fallback queries are sufficient
- What the malformed response looked like

### Actual LLM Response (Not Shown)
```
For Canadian English, I recommend these search queries:

YouTube:
- Canadian podcast interview
- Canadian English conversation
- Vancouver vlog

Archive.org:
- Canadian radio archive
- CBC audio content
...
```
(Valid content but not JSON format)

### Impact
- Silently degraded quality for 2-3 locales
- Can't reproduce or debug issue
- Wasted API credits
- No logged evidence

---

## Scenario 9: Partial State Corruption

### What User Does
```bash
# Pipeline running
python3 CELL_4_DISCOVERY.py

# User accidentally hits Ctrl+C during state save
^C
```

### State File Result
```json
{
  "seen_urls": {
    "US_EN": ["https://youtube.com/watch?v=abc123", "https://youtube.com/watch?v=def456"],
    "UK_EN": ["https://youtube.com/watch?v=ghi789"],
    "AU_EN": ["https://youtube.com/watch?v=jkl
```
(Truncated mid-write - invalid JSON)

### Next Run
```bash
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
[WARNING] Failed to load state: Expecting ',' delimiter: line 4 column 45 (char 213)

================================================================================
[1/77] PROCESSING: United States (English) (US_EN)
================================================================================
  Current clips: 0/40
```

### What Happened
- State load failed, returned empty dict
- **All progress forgotten**
- Re-downloads URLs already seen
- Creates duplicate files with different hashes

### File System Result
```bash
$ ls clips/US_EN/
US_EN_youtube_podcast_interview_a1b2c3d4.wav  # Original
US_EN_youtube_podcast_interview_f9e8d7c6.wav  # Duplicate (different hash!)
US_EN_youtube_canadian_accent_b3c4d5e6.wav   # Original
US_EN_youtube_canadian_accent_a8b9c0d1.wav   # Duplicate
```

### User Must
1. Realize duplicates exist (may not notice)
2. Manually deduplicate files
3. Figure out how to recover original state
4. Potentially waste hours re-downloading

---

## Scenario 10: Archive.org Rate Limiting

### What User Does
```bash
# Process all 77 locales with Archive.org queries
python3 CELL_4_DISCOVERY.py
```

### What User Sees (After ~30 Locales)
```
================================================================================
[31/77] PROCESSING: Polish (PL_NATIVE)
================================================================================

🔍 Archive.org Discovery...
  [1/10] Query: Polish podcast rozmowa wywiad...
    ✗ Error: 429 Client Error: Too Many Requests
  [2/10] Query: polska audycja radio...
    ✗ Error: 429 Client Error: Too Many Requests
  [3/10] Query: polski język podcast...
    ✗ Error: 429 Client Error: Too Many Requests
  ... continues for remaining 46 locales ...
```

### What Happened
- Archive.org rate limit: 100 requests/hour
- 30 locales × 10 queries = 300 requests in 15 minutes
- Rate limit triggered
- **All remaining Archive queries fail** for 45+ minutes
- No retry with backoff
- No pause detection

### User Must
1. Wait 45+ minutes for rate limit reset
2. Restart pipeline (but which locales to redo?)
3. Manually calculate rate limit compliance
4. Consider reducing `ARCHIVE_QUOTA_PER_LOCALE`

---

## Scenario 11: Video Too Short for Clip

### What User Does
```bash
# Pipeline finds 3-minute video (180 seconds)
# Config: CLIP_START_SECONDS = 180
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
🔍 YouTube Discovery...
  [7/20] Query: Japanese English learning tips...
    ✗ Clip failed: Caught exception in _download_and_clip
```

### What Actually Happened
```
ffmpeg -i temp_file.wav -ss 180 -t 300 ...
# Seeks to 3:00 in a 3:00 video
# Returns error: "End of file"
# Error message buried in stderr
```

### User Confusion
- Error message not helpful
- Can't tell if download failed or clip extraction failed
- Video metadata said 180s duration (exactly minimum)
- Off-by-one edge case

### Better Error Would Be
```
    ✗ Clip failed: Video duration (180s) too short for clip range 180s-480s
    ℹ Video must be at least 481 seconds (8:01)
```

---

## Scenario 12: Memory Exhaustion (77 Locales)

### What User Does
```bash
# Run on 4GB RAM system (Colab free tier)
python3 CELL_4_DISCOVERY.py
# All 77 locales, no batching
```

### What User Sees (After 50 Locales)
```
================================================================================
[51/77] PROCESSING: Swedish (SV_NATIVE)
================================================================================

🔍 YouTube Discovery...
  [1/20] Query: svensk podcast intervju...
Killed
```

### What Happened
```bash
# Memory usage grows:
# 50 locales × 100 discovered items × 5KB = 25MB (discovery_data)
# 50 locales × 40 clips × 2KB = 4MB (manifest_data)
# 50 locales × 50 seen URLs × 200 bytes = 500KB (state)
# + Python overhead, libraries, etc. = 2GB+
# OOM killer triggers
```

### System State
- Pipeline killed by OS
- No graceful shutdown
- State file **not saved** (last save was N queries ago)
- Temp files not cleaned up
- Progress lost

### User Must
1. Realize OOM was the cause (may not be obvious)
2. Reduce locale batch size manually
3. Process in chunks of 10-20 locales
4. Or upgrade to larger instance ($$$)

---

## Scenario 13: File Permission Error (Shared System)

### What User Does
```bash
# Running on shared university server
# Output dir owned by different user
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
================================================================================
[1/77] PROCESSING: United States (English) (US_EN)
================================================================================

🔍 YouTube Discovery...
  [1/20] Query: United States podcast interview...
Traceback (most recent call last):
  File "/Users/greenmachine2.0/DAI REQUEST/v6_script/CELL_4_DISCOVERY.py", line 591, in _download_and_clip
    clip_path = locale_clips_dir / clip_filename
  File "/usr/lib/python3.11/pathlib.py", line 1214, in mkdir
    self._accessor.mkdir(self, mode)
PermissionError: [Errno 13] Permission denied: '/shared/output/clips/US_EN'
```

### What Happened
- Another user created `clips/` directory
- Current user can't write to it
- Crashes on first clip attempt

### User Must
1. Contact sysadmin to fix permissions
2. Or change OUTPUT_DIR to personal directory
3. Restart from scratch

---

## Scenario 14: No Content for Obscure Locale

### What User Does
```bash
# Try to collect Estonian native content
# Very limited online presence
python3 CELL_4_DISCOVERY.py
```

### What User Sees
```
================================================================================
[12/77] PROCESSING: Estonian (ET_NATIVE)
================================================================================

📊 Locale Info:
  Tier: 2 (Native Language)
  Language: Estonian
  Target: 500 hours
  Current clips: 0/40
  Queries: 20 YT, 10 Archive, 8 Podcast

🔍 YouTube Discovery...
  [1/20] Query: eesti podcast intervjuu...
  [2/20] Query: estonian audio conversation...
  [3/20] Query: eesti keele vestlus...
  ... all queries return 0 results ...

🔍 Archive.org Discovery...
  [1/10] Query: Estonian audio eesti...
  [2/10] Query: eesti radio archive...
  ... all queries return 0 results ...

🔍 Podcast Discovery...
  [1/8] Query: Estonian podcast eesti...
  [2/8] Query: eesti podcast...
  ... all queries return 0 results ...

📊 Locale Summary:
  Discovered: 0 items
  Clipped: 0 new clips
  Total clips: 0/40

================================================================================
[13/77] PROCESSING: Finnish (FI_NATIVE)
================================================================================
```

### User Confusion
- Is this normal (no content) or a bug?
- Should queries be improved?
- Is the platform blocked in Estonia?
- Should this locale be removed from list?

### No Indication Of
- Whether 0 results is expected
- Alternative sources to try
- Query quality issues
- Whether to continue investing effort

---

## Scenario 15: Duplicate URL Across Different Queries

### What User Does
```bash
# Two different queries return same video
# Query 1: "Indian English podcast"
# Query 2: "Hinglish conversation"
# Both return: youtube.com/watch?v=abc123
```

### What User Sees
```
🔍 YouTube Discovery...
  [1/20] Query: Indian English podcast...
    ✓ Clipped: IN_EN_youtube_Indian_podcast_abc123.wav
  [2/20] Query: Hinglish conversation vlog...
    (skipped - already seen)
  [3/20] Query: India English discussion...
```

### What Happened (Correct Behavior)
1. First query discovers and downloads URL
2. `state.mark_seen(locale_id, url)` saves it
3. Second query finds same URL
4. `state.is_seen(locale_id, url)` returns True
5. Skips download ✅

### User Experience
- Silent skip (no message)
- Can't tell if query returned 0 results or duplicates
- May think query is broken

### Better Output
```
  [2/20] Query: Hinglish conversation vlog...
    ℹ 3 results found (2 duplicates, 1 new)
    ✓ Clipped: IN_EN_youtube_Hinglish_vlog_def456.wav
```

---

## Summary of User Pain Points

### Top 5 Most Frustrating Failures

1. **Missing yt-dlp/ffmpeg** - Instant crash with no helpful error
2. **Disk full** - Crashes mid-run, leaves garbage, may corrupt state
3. **Invalid API key** - Silent degradation, wastes time, poor quality
4. **State corruption** - Loses all progress, re-downloads everything
5. **Network interruption** - No retry, wastes time failing all locales

### Common Themes

- **Poor error messages** - Generic exceptions, no actionable guidance
- **Silent failures** - Fallbacks without user notification
- **No recovery** - Must restart from scratch or manually fix
- **Resource leaks** - Temp files, memory accumulation
- **Wasted time** - Continues processing when should stop

### What Users Need

1. **Pre-flight checks** - Validate dependencies, disk space, API keys
2. **Clear errors** - Specific messages with recovery steps
3. **Graceful degradation** - Warn when using fallbacks
4. **Progress preservation** - Atomic state saves, corruption recovery
5. **Smart retries** - Network errors, rate limits, timeouts
6. **Cleanup guarantees** - Temp files removed even on crash
7. **Resumability** - Continue from any point without re-work

---

**End of Walkthrough**
