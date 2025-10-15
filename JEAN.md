# Jean's Guide to Running V6 Audio Collection

Hi Jean! 👋 This guide will walk you through running the V6 audio collection pipeline in Google Colab. Everything is ready to go - you just need to follow these steps.

---

## 📋 What This Script Does

This pipeline collects **audio clips** from 77 different locales (countries/languages) for accent and language research:
- **Tier 1**: 51 locales with accented English (India, Japan, Philippines, etc.)
- **Tier 2**: 26 native languages (Hindi, Japanese, Spanish, etc.)

**Target**: Collect 40 audio clips per locale (5 minutes each, 16kHz mono WAV)

**Total**: ~3,080 clips across all 77 locales

---

## 🚀 Quick Start (5 Steps)

### **Step 1: Upload Files to Google Colab**

You'll need to upload these **9 Python files** to Colab:

```
CELL_1_INSTALL.py
CELL_2_MOUNT_DRIVE.py
CELL_3_CONFIG.py
CELL_4_DISCOVERY.py
locale_config.py
query_generator.py
llm_helpers_qwen.py
```

**How to upload:**
1. Open Google Colab: https://colab.research.google.com
2. Click the **folder icon** 📁 on the left sidebar
3. Click the **upload button** and select all 7 files above
4. Wait for uploads to complete

---

### **Step 2: Install Dependencies**

In Colab, create a new code cell and run:

```python
!python3 CELL_1_INSTALL.py
```

**What this does:** Installs yt-dlp, openai, feedparser, and other required packages

**Time:** ~2 minutes

**Expected output:**
```
✅ DEPENDENCY INSTALLATION COMPLETE
```

---

### **Step 3: Mount Google Drive**

Create another code cell and run:

```python
!python3 CELL_2_MOUNT_DRIVE.py
```

**What this does:**
- Mounts your Google Drive
- Creates folder: `MyDrive/v6_audio_collection/`
- Sets up subdirectories for clips, manifests, logs, etc.

**Time:** ~30 seconds (you'll need to authorize Google Drive access)

**Expected output:**
```
✅ DRIVE SETUP COMPLETE
📍 Output base directory: /content/drive/MyDrive/v6_audio_collection
```

---

### **Step 4: Generate Query Seeds**

Create another code cell and run:

```python
import os
os.environ['QWEN_API_KEY'] = 'sk-956e36ba254f4818bd7f7b6d8eaece60'

!python3 query_generator.py
```

**What this does:**
- Uses AI (Qwen) to generate smart search queries for each locale
- Creates ~2,900 queries total (77 locales × 38 queries each)
- Saves to: `query_seeds_v7.json`

**Time:** ~30-40 minutes (uses LLM to generate locale-specific queries)

**Expected output:**
```
📝 Generating Tier 1 queries (51 locales)...
  [1/51] United States (English)... ✓ 38 queries
  [2/51] United Kingdom (English)... ✓ 38 queries
  ...
📝 Generating Tier 2 queries (27 locales)...
  [1/27] Bengali... ✓ 38 queries
  ...
✅ Queries saved to: query_seeds_v7.json
📊 Total locales: 77
📊 Total queries: 2,926
```

**⚠️ IMPORTANT:** This step takes 30-40 minutes. Don't close the browser!

---

### **Step 5: Run the Full Collection**

Final step! Create another code cell and run:

```python
!python3 CELL_4_DISCOVERY.py
```

**What this does:**
- Discovers audio from YouTube, Archive.org, and podcasts
- Filters by quality, duration, and accent
- Downloads and clips 5-minute samples
- Saves everything to Google Drive

**Time:** ~8-12 hours for all 77 locales

**Expected output:**
```
================================================================================
V6 AUDIO COLLECTION - DISCOVERY PIPELINE
================================================================================
Locales to process: 77
LLM enabled: True
================================================================================

[1/77] PROCESSING: United States (English) (US_EN)
================================================================================

📊 Locale Info:
  Tier: 1 (Accented English)
  Language: English
  Target: 100 hours
  Current clips: 0/40
  Queries: 30 YT, 15 Archive, 10 Podcast

🔍 YouTube Discovery...
  [1/30] Query: American English podcast conversation...
    ✓ Discovered 5 items
    ✓ L2 score: 7.2
    ✓ Clipped: US_EN_youtube_American_English_abc12345.wav
  [2/30] Query: American interview talk show...
    ✓ Discovered 5 items
    ✓ Clipped: US_EN_youtube_American_interview_def67890.wav
  ...

📊 Locale Summary:
  Discovered: 45 items
  Clipped: 40 new clips
  Total clips: 40/40

[2/77] PROCESSING: United Kingdom (English) (UK_EN)
...
```

**Progress tracking:**
- You'll see each locale being processed (1/77, 2/77, etc.)
- For each locale: YouTube → Archive.org → Podcast discovery
- Real-time clip counts

---

## 📂 Where to Find Your Results

All outputs are saved to your Google Drive:

```
MyDrive/v6_audio_collection/
├── clips/                          # Audio clips organized by locale
│   ├── US_EN/                      # United States (English)
│   │   ├── US_EN_youtube_*.wav
│   │   └── ...
│   ├── IN_EN/                      # India (English)
│   ├── JP_EN/                      # Japan (English)
│   ├── HI_NATIVE/                  # Hindi (Native)
│   └── ... (77 folders total)
│
├── manifests/                      # CSV reports
│   ├── manifest_all_locales.csv    # All clips in one file
│   ├── manifest_US_EN.csv          # Per-locale manifests
│   ├── manifest_IN_EN.csv
│   └── ...
│
├── cache/
│   └── seen_urls.json              # Progress tracking (for resume)
│
└── logs/
    └── (log files if any errors)
```

---

## 📊 Understanding the Output

### **Manifest Files**

The `manifest_all_locales.csv` contains metadata for all clips:

| locale_id | locale_name | tier | source | url | title | duration | clip_path |
|-----------|-------------|------|--------|-----|-------|----------|-----------|
| US_EN | United States (English) | 1 | youtube | https://... | American Podcast Ep1 | 720 | clips/US_EN/US_EN_youtube_*.wav |

**Columns:**
- `locale_id`: Unique identifier (e.g., US_EN, IN_EN, HI_NATIVE)
- `locale_name`: Human-readable name
- `tier`: 1 (Accented English) or 2 (Native Language)
- `source`: youtube, archive, or podcast
- `url`: Original source URL
- `title`: Video/podcast title
- `duration`: Original duration in seconds
- `clip_path`: Path to the 5-minute audio clip

---

## ⏱️ Time Estimates

| Step | Time | Can Multitask? |
|------|------|----------------|
| Upload files | 2 min | No |
| Install dependencies | 2 min | No |
| Mount Drive | 30 sec | No |
| Generate queries | 30-40 min | ⚠️ Keep browser open |
| Run collection | 8-12 hours | ✅ Yes! Can leave overnight |

**Total:** ~9-13 hours

**⭐ TIP:** Start Steps 1-4 in the morning, then run Step 5 before leaving for the day. Check results the next morning!

---

## 🔧 Configuration (Optional)

If you want to customize the collection, edit `CELL_3_CONFIG.py` **before** running Step 5:

### **Collect Specific Locales Only**

```python
# In CELL_3_CONFIG.py, line 46:

# Option 1: Collect just a few locales for testing
LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "HI_NATIVE"]

# Option 2: Collect only Tier 1 (Accented English)
LOCALES_TO_COLLECT = "TIER1"

# Option 3: Collect only Tier 2 (Native Languages)
LOCALES_TO_COLLECT = "TIER2"

# Option 4: Collect ALL 77 locales (default)
LOCALES_TO_COLLECT = []
```

### **Change Clips Per Locale**

```python
# Line 54:
TARGET_CLIPS_PER_LOCALE = 100  # Default is 40
```

### **Adjust Quality Filters**

```python
# Lines 61-72:
MIN_DURATION_SECONDS = 480       # 8 minutes minimum
MAX_VIEWS_TIER1 = 25000          # Skip viral videos
MIN_L2_SCORE_TIER1 = 5.0         # Quality score (0-10)
```

---

## ❓ Troubleshooting

### **Issue: "Query seeds file not found"**

**Fix:** Make sure you ran Step 4 (Generate Query Seeds) first.

If you skipped it, run:
```python
!python3 query_generator.py
```

---

### **Issue: "yt-dlp not found"**

**Fix:** Run Step 2 (Install Dependencies) again:
```python
!python3 CELL_1_INSTALL.py
```

---

### **Issue: "Google Drive not mounted"**

**Fix:** Run Step 3 again and authorize when prompted:
```python
!python3 CELL_2_MOUNT_DRIVE.py
```

---

### **Issue: Pipeline seems stuck**

**Check:** Look for progress messages. Each locale takes 5-10 minutes.

If truly stuck (no output for 30+ minutes):
1. Press **Stop** button in Colab
2. Run Step 5 again - it will **resume** where it left off!

The pipeline automatically tracks progress in `cache/seen_urls.json`, so you won't lose work.

---

### **Issue: "Colab disconnected"**

**No problem!** Just reconnect and run Step 5 again:
```python
!python3 CELL_4_DISCOVERY.py
```

It will **resume** from where it stopped.

---

### **Issue: Running out of Google Drive space**

**Each clip:** ~15 MB
**Total for 77 locales × 40 clips:** ~45 GB

**Solutions:**
1. Reduce `TARGET_CLIPS_PER_LOCALE` to 20 (saves 50% space)
2. Collect fewer locales at a time
3. Upgrade Google Drive storage

---

## 📞 Need Help?

If you run into issues:

1. **Check the output messages** - they usually explain what went wrong
2. **Look in the logs folder** on Google Drive: `v6_audio_collection/logs/`
3. **Share the error message** - copy/paste the last 20 lines of output

---

## ✅ Success Checklist

Before you're done, verify:

- [ ] Google Drive folder `v6_audio_collection/` exists
- [ ] `clips/` folder has 77 subfolders (one per locale)
- [ ] `manifests/manifest_all_locales.csv` exists and has ~3,080 rows
- [ ] Clips are WAV files, ~15MB each, 5 minutes long
- [ ] Each locale folder has ~40 clips (or your TARGET_CLIPS_PER_LOCALE)

---

## 🎯 Quick Reference

**Run everything in order:**
```python
# 1. Install
!python3 CELL_1_INSTALL.py

# 2. Mount Drive
!python3 CELL_2_MOUNT_DRIVE.py

# 3. Set API key and generate queries
import os
os.environ['QWEN_API_KEY'] = 'sk-956e36ba254f4818bd7f7b6d8eaece60'
!python3 query_generator.py

# 4. Run collection (can take 8-12 hours)
!python3 CELL_4_DISCOVERY.py
```

**Files in Google Drive:**
- Audio clips: `MyDrive/v6_audio_collection/clips/`
- Manifest CSV: `MyDrive/v6_audio_collection/manifests/manifest_all_locales.csv`

**Total collection time:** 9-13 hours
**Expected clips:** ~3,080 clips (77 locales × 40 clips)
**Storage needed:** ~45 GB

---

## 💡 Pro Tips

1. **Run overnight:** Start Step 5 before bed, check results in the morning
2. **Monitor progress:** Check the Google Drive `clips/` folder to see clips appearing in real-time
3. **Pause anytime:** Press Stop in Colab - it will resume when you restart
4. **Test first:** Try with just 3 locales before running all 77:
   ```python
   # In CELL_3_CONFIG.py:
   LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "HI_NATIVE"]
   ```

---

**That's it! You're ready to collect audio from 77 locales. Good luck! 🚀**

**Questions?** Message me with the error output and I'll help troubleshoot.

---

**Created for Jean | V6 Audio Collection Pipeline | October 2025**
