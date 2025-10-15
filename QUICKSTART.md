# V6 Audio Collection - Quick Start Guide

Get started with the V6 audio collection pipeline in 5 minutes!

---

## Prerequisites

- Python 3.8+
- ffmpeg installed
- Internet connection

---

## Step 1: Install Dependencies (2 minutes)

```bash
cd "/Users/greenmachine2.0/DAI REQUEST/v6_script"
python3 CELL_1_INSTALL.py
```

**Expected output:**
```
✅ DEPENDENCY INSTALLATION COMPLETE
```

---

## Step 2: Test Configuration (1 minute)

```bash
python3 CELL_3_CONFIG.py
```

**Expected output:**
```
V6 AUDIO COLLECTION - CONFIGURATION SUMMARY
Total Locales: 78
  - Tier 1 (Accented English): 51
  - Tier 2 (Native Languages): 27
```

**Optional: Customize settings**

Edit `CELL_3_CONFIG.py` to change:
- Which locales to collect
- Quality filters
- Target clips per locale

---

## Step 3: Generate Query Seeds (5-10 minutes)

### Option A: Test with 3 locales (fast)

```bash
python3 query_generator.py --test
```

**Output:** `query_seeds_test.json` with queries for:
- India (English)
- Japan (English)
- Hindi (Native)

### Option B: Generate for ALL 77 locales (recommended, 30-40 minutes)

```bash
export QWEN_API_KEY="sk-956e36ba254f4818bd7f7b6d8eaece60"
python3 query_generator.py
```

**Output:** `query_seeds_v7.json` with ~2,900 queries across 77 locales

### Option C: Deterministic (no LLM, 2 minutes)

```bash
python3 query_generator.py --no-llm
```

Less diverse queries, but faster.

---

## Step 4: Run Tests (1 minute)

```bash
python3 test_pipeline.py
```

**Expected output:**
```
TEST SUMMARY
✓ PASS - Configuration
✓ PASS - Locale Registry
✓ PASS - Query Seeds
✓ PASS - Dependencies

Results: 4/4 tests passed
🎉 All tests passed!
```

---

## Step 5: Run Discovery Pipeline

### Option A: Mini Test (5 minutes, 1 locale)

```bash
python3 test_pipeline.py --mini
```

Collects ~2 clips from India (English) to verify everything works.

### Option B: Specific Locales

Edit `CELL_4_DISCOVERY.py` main function:

```python
def main():
    config = Config()
    pipeline = DiscoveryPipeline(config)

    # Run specific locales
    pipeline.run(locale_ids=["IN_EN", "JP_EN", "HI_NATIVE"])
```

Then run:

```bash
python3 CELL_4_DISCOVERY.py
```

### Option C: Full Collection (ALL 77 locales, 12-15 hours)

Edit `CELL_3_CONFIG.py`:

```python
LOCALES_TO_COLLECT = []  # Empty = ALL locales
```

Then run:

```bash
python3 CELL_4_DISCOVERY.py
```

---

## Step 6: Check Outputs

### Clips

```bash
ls out/clips/IN_EN/
```

**Example:**
```
IN_EN_youtube_Indian_English_conversat_a1b2c3d4.wav
IN_EN_youtube_Hinglish_podcast_India_r_e5f6g7h8.wav
```

### Manifests

```bash
cat out/manifests/manifest_IN_EN.csv
```

**Columns:**
- locale_id, locale_name, tier
- source (youtube/archive/podcast)
- url, title, duration
- clip_path, quality_score

### Discovery Report

```bash
cat out/manifests/discovery_IN_EN.csv
```

Shows ALL discovered items (not just clipped).

---

## Configuration Options

### Collect Only Tier 1 (Accented English)

```python
# In CELL_3_CONFIG.py
LOCALES_TO_COLLECT = "TIER1"
```

### Collect Only Tier 2 (Native Languages)

```python
LOCALES_TO_COLLECT = "TIER2"
```

### Collect Specific Locales

```python
LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "HI_NATIVE", "RU_NATIVE"]
```

### Adjust Quality Filters

```python
# Tier 1 (Accented English)
MAX_VIEWS_TIER1 = 10000          # Lower = more niche
MAX_SUBSCRIBERS_TIER1 = 20000
MIN_L2_SCORE_TIER1 = 6.0         # Higher = stricter

# Tier 2 (Native Languages)
MAX_VIEWS_TIER2 = 50000
MAX_SUBSCRIBERS_TIER2 = 100000
MIN_QUALITY_SCORE_TIER2 = 6.0
```

### Change Target Clips

```python
TARGET_CLIPS_PER_LOCALE = 100  # Default: 40
```

### Disable LLM (Use Heuristics Only)

```python
USE_LLM = 0
```

---

## Common Issues

### "Query seeds not found"

**Fix:**
```bash
python3 query_generator.py --test
```

### "yt-dlp not found"

**Fix:**
```bash
pip3 install yt-dlp
```

### "ffmpeg not found"

**Fix (macOS):**
```bash
brew install ffmpeg
```

**Fix (Linux):**
```bash
sudo apt-get install ffmpeg
```

### "Rate limit exceeded"

**Fix:** Increase delays in `CELL_3_CONFIG.py`:
```python
YOUTUBE_DELAY = 5.0
ARCHIVE_DELAY = 3.0
```

### LLM API errors

**Fix:** Check API key:
```bash
echo $QWEN_API_KEY
```

Or disable LLM:
```python
USE_LLM = 0
```

---

## Performance Tips

### Parallel Execution

Run multiple locales in separate terminals:

**Terminal 1:**
```python
# CELL_4_DISCOVERY.py
pipeline.run(locale_ids=["IN_EN", "JP_EN", "KR_EN"])
```

**Terminal 2:**
```python
# CELL_4_DISCOVERY.py
pipeline.run(locale_ids=["HI_NATIVE", "RU_NATIVE"])
```

### Resume Interrupted Run

The pipeline automatically resumes from where it left off:

```bash
python3 CELL_4_DISCOVERY.py  # Will skip already-clipped items
```

### Check Progress

```bash
# Clips per locale
ls out/clips/*/  | wc -l

# Total clips
find out/clips/ -name "*.wav" | wc -l
```

---

## What's Next?

### Generate More Queries

```bash
# Regenerate with different parameters
python3 query_generator.py --output query_seeds_v7_extended.json
```

### Add Custom Locales

Edit `locale_config.py` to add new locales:

```python
self.locales["CUSTOM_ID"] = LocaleConfig(
    locale_id="CUSTOM_ID",
    tier=1,
    display_name="Custom Locale",
    ...
)
```

### Export to Google Sheets

(Coming soon - will integrate with V5's Sheets export)

### Analyze Results

```bash
# Count clips by locale
find out/clips/ -type d -depth 1 -exec sh -c 'echo "$(basename {}): $(find {} -name "*.wav" | wc -l)"' \;

# Check manifest
python3 -c "
import pandas as pd
df = pd.read_csv('out/manifests/manifest_all_locales.csv')
print(df.groupby('locale_id').size())
"
```

---

## Full Example: Collect 10 Locales

```bash
# 1. Install
python3 CELL_1_INSTALL.py

# 2. Generate queries
export QWEN_API_KEY="sk-956e36ba254f4818bd7f7b6d8eaece60"
python3 query_generator.py

# 3. Configure
# Edit CELL_3_CONFIG.py:
#   LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "KR_EN", "PH_EN", "SG_EN",
#                         "HI_NATIVE", "JA_NATIVE", "KO_NATIVE", "TL_NATIVE", "VI_NATIVE"]
#   TARGET_CLIPS_PER_LOCALE = 50

# 4. Run
python3 CELL_4_DISCOVERY.py

# 5. Check results
find out/clips/ -name "*.wav" | wc -l
cat out/manifests/manifest_all_locales.csv
```

**Expected time:** 2-3 hours for 10 locales @ 50 clips each = 500 clips

**Expected storage:** 500 clips × 15MB = ~7.5GB

---

## Google Colab Usage

### 1. Upload Files to Colab

```python
from google.colab import files

# Upload all .py files from v6_script/
```

### 2. Mount Google Drive

```python
!python3 CELL_2_MOUNT_DRIVE.py
```

### 3. Run Pipeline

```python
!python3 CELL_4_DISCOVERY.py
```

### 4. Download Results

```python
from google.colab import files

# Download manifest
files.download('out/manifests/manifest_all_locales.csv')

# Download clips
!zip -r clips.zip out/clips/
files.download('clips.zip')
```

---

## Support

- **Documentation:** See [README.md](README.md)
- **Locale reference:** See [locale_config.py](locale_config.py)
- **Test suite:** Run `python3 test_pipeline.py`

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `python3 CELL_1_INSTALL.py` | Install dependencies |
| `python3 CELL_3_CONFIG.py` | View configuration |
| `python3 query_generator.py --test` | Generate test queries |
| `python3 query_generator.py` | Generate full queries |
| `python3 test_pipeline.py` | Run test suite |
| `python3 test_pipeline.py --mini` | Mini discovery test |
| `python3 CELL_4_DISCOVERY.py` | Run full discovery |
| `python3 locale_config.py` | View all locales |

---

**Happy Collecting! 🎧**
