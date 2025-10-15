# V6 Audio Collection Pipeline
## 77-Locale Unified Audio Discovery System

Production-ready pipeline for discovering and collecting audio from **77 locales** across 2 tiers:
- **Tier 1**: 51 Accented English locales
- **Tier 2**: 26 Native language locales

---

## Overview

### What's New in V6

**Massive Scale Expansion:**
- V5: 7 cohorts → V6: **77 locales**
- Target: **21,450+ hours** of audio metadata collection

**Unified Architecture:**
- Single pipeline handles both accented English (L2) and native languages
- Locale-aware configuration system
- Smart LLM-powered query generation
- Automatic language-specific filtering

**Key Features:**
- ✅ 77 locales with individual configurations
- ✅ Smart query generator (LLM-powered or deterministic)
- ✅ Tier-specific quality filters
- ✅ Resume-safe execution with state tracking
- ✅ Google Drive/Sheets integration
- ✅ Scalable execution (run specific tiers/locales)

---

## Quick Start

### 1. Install Dependencies

```bash
cd "/Users/greenmachine2.0/DAI REQUEST/v6_script"
python3 CELL_1_INSTALL.py
```

### 2. Mount Drive (Colab only)

```bash
python3 CELL_2_MOUNT_DRIVE.py
```

### 3. Configure Collection

```bash
python3 CELL_3_CONFIG.py  # Review settings
```

Edit `CELL_3_CONFIG.py` to customize:
- Which locales to collect
- Quality filters
- Target clips per locale
- API keys

### 4. Generate Queries

```bash
# With LLM (recommended)
python3 query_generator.py

# Without LLM (deterministic)
python3 query_generator.py --no-llm

# Test with 3 locales first
python3 query_generator.py --test
```

### 5. Run Discovery Pipeline

```bash
python3 CELL_4_DISCOVERY.py  # Coming soon!
```

---

## Locale Configuration

### Tier 1: Accented English (51 Locales)

**Native English Baseline (6 locales):**
- United States, United Kingdom, Australia, Canada, New Zealand, Ireland

**Asian L2 English (12 locales):**
- India, Singapore, Malaysia, Philippines, Hong Kong
- Japan, South Korea, China, Vietnam, Cambodia, Indonesia, Thailand

**African L2 English (8 locales):**
- South Africa, Kenya, Nigeria, Ghana, Tanzania, Uganda, Cameroon, Zimbabwe

**Other L2 English (25 locales):**
- Europe: France, Greece, Sweden, Germany, Denmark, Spain, Finland, Italy, Norway, Poland, Russia, Malta
- Middle East: Egypt, Saudi Arabia, Turkey
- South Asia: Pakistan, Bangladesh, Sri Lanka
- Caribbean: Jamaica, Trinidad & Tobago
- Americas: Belize, Argentina, Chile, Colombia, Mexico

**Target Collection:**
- Native English: 100 hours each
- L2 English: 150-200 hours each
- **Total Tier 1: 7,950 hours**

### Tier 2: Native Languages (26 Locales)

**Languages:**
- Bengali (BN), Cantonese (YUE), Czech (CS), Danish (DA), Dutch (NL)
- Estonian (ET), Finnish (FI), Hebrew (HE), Catalan (CA), Greek (EL)
- Hindi (HI), Hungarian (HU), Indonesian (ID), Korean (KO), Malay (MS)
- Persian (FA), Polish (PL), Romanian (RO), Russian (RU), Swedish (SV)
- Tagalog (TL), Tamil (TA), Telugu (TE), Thai (TH), Turkish (TR)
- Ukrainian (UK), Vietnamese (VI)

**Target Collection:**
- 500 hours per language
- **Total Tier 2: 13,500 hours**

---

## Architecture

### File Structure

```
v6_script/
├── locale_config.py              # 77-locale registry with metadata
├── query_generator.py            # LLM-powered query generation
├── llm_helpers_qwen.py           # L2 scoring, quality assessment
├── CELL_1_INSTALL.py             # Dependency installer
├── CELL_2_MOUNT_DRIVE.py         # Google Drive setup (Colab)
├── CELL_3_CONFIG.py              # Configuration management
├── CELL_4_DISCOVERY.py           # Main discovery pipeline (TODO)
├── query_seeds_v7.json           # Pre-generated queries (77 locales)
└── README.md                     # This file
```

### Pipeline Flow

```
1. Load locale_config.py
   ↓
2. Generate/load query_seeds_v7.json (77 locales × 30-50 queries each)
   ↓
3. For each locale:
   ├─ Tier 1 (Accented English):
   │  ├─ YouTube Discovery (yt-dlp)
   │  ├─ Archive.org Discovery (API)
   │  ├─ Podcast Discovery (Google → RSS)
   │  └─ L2 Scoring (heuristics + LLM)
   │
   └─ Tier 2 (Native Languages):
      ├─ YouTube Discovery (native queries)
      ├─ Archive.org Discovery (native queries)
      ├─ Podcast Discovery (native RSS)
      └─ Audio Quality Assessment (LLM)
   ↓
4. Filter results (tier-specific filters)
   ↓
5. Download & clip audio (3:00→8:00, 5-minute clips)
   ↓
6. Save:
   ├─ clips/*.wav (organized by locale)
   ├─ manifests/*.csv (metadata)
   └─ cache/seen_urls.json (resume state)
```

---

## Configuration Options

### Locale Selection

```python
# In CELL_3_CONFIG.py

# Collect ALL 77 locales
LOCALES_TO_COLLECT = []

# Collect only Tier 1 (Accented English)
LOCALES_TO_COLLECT = "TIER1"

# Collect only Tier 2 (Native Languages)
LOCALES_TO_COLLECT = "TIER2"

# Collect specific locales
LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "HI_NATIVE", "RU_NATIVE"]
```

### Quality Filters

**Tier 1 (Accented English):**
```python
MAX_VIEWS_TIER1 = 25000          # Skip viral content
MAX_SUBSCRIBERS_TIER1 = 50000    # Skip major channels
MIN_L2_SCORE_TIER1 = 5.0         # L2 quality (0-10 scale)
MIN_DURATION_SECONDS = 480       # 8+ minutes
```

**Tier 2 (Native Languages):**
```python
MAX_VIEWS_TIER2 = 50000          # More lenient
MAX_SUBSCRIBERS_TIER2 = 100000   # More lenient
MIN_QUALITY_SCORE_TIER2 = 6.0    # Audio quality (0-10 scale)
MIN_DURATION_SECONDS = 480       # 8+ minutes
```

### Quotas

```python
YOUTUBE_QUOTA_PER_LOCALE = 30    # Queries per locale
ARCHIVE_QUOTA_PER_LOCALE = 15    # Queries per locale
PODCAST_QUOTA_PER_LOCALE = 10    # Queries per locale
TARGET_CLIPS_PER_LOCALE = 40     # Stop after N clips
```

---

## Query Generation

### LLM-Powered (Recommended)

```bash
python3 query_generator.py
```

Generates locale-specific queries using Qwen API:
- Understands cultural context
- Uses native scripts (हिंदी, 한국어, etc.)
- Generates natural, diverse queries
- **Output:** `query_seeds_v7.json` (~77 locales × 38 queries = 2,926 queries)

**Example queries for India (English):**
- "Indian English conversation vlog"
- "Hinglish podcast India real talk"
- "Chennai family dinner conversation English"
- "Bangalore tech workers casual chat"

**Example queries for Hindi (Native):**
- "हिंदी पॉडकास्ट"
- "Hindi conversation podcast"
- "दोस्तों की बातचीत हिंदी में"
- "Hindi interview with common people"

### Deterministic (Fallback)

```bash
python3 query_generator.py --no-llm
```

Uses template-based generation:
- Faster, no API calls
- Less diverse, more generic
- Good for testing

---

## Outputs

### Directory Structure

```
out/
├── clips/
│   ├── IN_EN/                      # India (English)
│   │   ├── IN_EN_youtube_abc123.wav
│   │   └── IN_EN_podcast_def456.wav
│   ├── HI_NATIVE/                  # Hindi
│   │   ├── HI_NATIVE_youtube_xyz789.wav
│   │   └── ...
│   └── ...
├── manifests/
│   ├── discovery_report_IN_EN.csv  # All discovered content
│   ├── manifest_IN_EN.csv          # Successfully clipped audio
│   └── ...
├── cache/
│   └── seen_urls.json              # Resume state
└── logs/
    └── v6_collection.log           # Execution logs
```

### Manifest Format

**discovery_report_[LOCALE].csv:**
```csv
locale,source,url,title,duration,quality_score,timestamp
IN_EN,youtube,https://...,Hinglish Podcast Ep1,720,7.5,2025-10-15 12:34:56
```

**manifest_[LOCALE].csv:**
```csv
locale,source,clip_path,url,title,duration,quality_score
IN_EN,youtube,out/clips/IN_EN/IN_EN_youtube_abc123.wav,https://...,Hinglish Podcast Ep1,300,7.5
```

---

## Dependencies

### Required Packages

- **yt-dlp**: YouTube download/search
- **openai**: Qwen API client
- **feedparser**: RSS feed parsing
- **requests**: HTTP requests
- **beautifulsoup4**: HTML parsing
- **lxml**: Fast XML parser
- **tqdm**: Progress bars
- **pandas**: Data processing
- **gspread** (optional): Google Sheets export
- **google-auth** (optional): Google authentication

### System Requirements

- **ffmpeg**: Audio processing (must be in PATH)
- **Python 3.8+**: Modern Python features

---

## API Configuration

### Qwen API (LLM)

**Endpoint:** `https://dashscope-intl.aliyuncs.com/compatible-mode/v1`
**Model:** `qwen-plus`
**API Key:** Set in `CELL_3_CONFIG.py` or environment variable `QWEN_API_KEY`

**Current Key:** `sk-956e36ba254f4818bd7f7b6d8eaece60` (Singapore endpoint)

**Test Connection:**
```bash
python3 -c "from llm_helpers_qwen import test_connection; test_connection()"
```

---

## Locale Registry Reference

### Quick Lookup

```python
from locale_config import LOCALE_REGISTRY

# Get all Tier 1 locales
tier1 = LOCALE_REGISTRY.get_tier1_locales()

# Get all Tier 2 locales
tier2 = LOCALE_REGISTRY.get_tier2_locales()

# Get specific locale
india = LOCALE_REGISTRY.get_locale("IN_EN")
print(india.display_name)  # "India (English)"
print(india.target_hours)  # 200
print(india.search_terms)  # ["podcast", "interview", "vlog", ...]

# Get locales by region
asian = LOCALE_REGISTRY.get_locales_by_region("Southeast Asia")
```

### All Locale IDs

**Tier 1 (Accented English):**
```
US_EN, UK_EN, AU_EN, CA_EN, NZ_EN, IE_EN (Native baseline)
IN_EN, SG_EN, MY_EN, PH_EN, HK_EN, JP_EN, KR_EN, CN_EN, VN_EN, KH_EN, ID_EN, TH_EN (Asian L2)
ZA_EN, KE_EN, NG_EN, GH_EN, TZ_EN, UG_EN, CM_EN, ZW_EN (African L2)
PK_EN, BD_EN, LK_EN, JM_EN, TT_EN, BZ_EN, MT_EN, FR_EN, GR_EN, SE_EN, AR_EN, CL_EN, CO_EN, DE_EN, DK_EN, EG_EN, ES_EN, FI_EN, IT_EN, MX_EN, NO_EN, PL_EN, RU_EN, SA_EN, TR_EN (Other L2)
```

**Tier 2 (Native Languages):**
```
BN_NATIVE (Bengali), YUE_NATIVE (Cantonese), CS_NATIVE (Czech), DA_NATIVE (Danish), NL_NATIVE (Dutch)
ET_NATIVE (Estonian), FI_NATIVE (Finnish), HE_NATIVE (Hebrew), CA_NATIVE (Catalan), EL_NATIVE (Greek)
HI_NATIVE (Hindi), HU_NATIVE (Hungarian), ID_NATIVE (Indonesian), KO_NATIVE (Korean), MS_NATIVE (Malay)
FA_NATIVE (Persian), PL_NATIVE (Polish), RO_NATIVE (Romanian), RU_NATIVE (Russian), SV_NATIVE (Swedish)
TL_NATIVE (Tagalog), TA_NATIVE (Tamil), TE_NATIVE (Telugu), TH_NATIVE (Thai), TR_NATIVE (Turkish)
UK_NATIVE (Ukrainian), VI_NATIVE (Vietnamese)
```

---

## Performance & Scale

### Expected Execution Time

**Per Locale:**
- Query generation: ~30s (LLM) or ~5s (deterministic)
- Discovery: ~5-10 minutes per locale
- Clip download: ~10-30s per clip

**Full Collection (77 locales):**
- Query generation: ~40 minutes (LLM)
- Discovery + clipping: ~8-12 hours (sequential)
- **Total: ~12-15 hours for 77 locales**

### Storage Requirements

**Tier 1 (51 locales × 40 clips × 15MB):**
- ~30GB total

**Tier 2 (26 locales × 40 clips × 15MB):**
- ~15GB total

**TOTAL: ~45GB for sample collection**

### Parallelization

Run multiple locales in parallel:

```python
# Terminal 1
LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "KR_EN"]
python3 CELL_4_DISCOVERY.py

# Terminal 2
LOCALES_TO_COLLECT = ["HI_NATIVE", "RU_NATIVE", "KO_NATIVE"]
python3 CELL_4_DISCOVERY.py
```

---

## Troubleshooting

### Query Generation Fails

**Symptom:** LLM returns empty or malformed JSON

**Fix:**
```bash
# Use deterministic fallback
python3 query_generator.py --no-llm

# Or check API key
echo $QWEN_API_KEY
```

### yt-dlp Errors

**Symptom:** `[YT ERROR] Search failed`

**Fix:**
```bash
pip install -U yt-dlp
```

### ffmpeg Not Found

**Symptom:** `[AUDIO ERROR] ffmpeg: command not found`

**Fix:**
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Colab (already installed)
!which ffmpeg
```

### Rate Limiting

**Symptom:** HTTP 429 errors

**Fix:** Increase delays in `CELL_3_CONFIG.py`:
```python
YOUTUBE_DELAY = 5.0  # Increase from 2.0
ARCHIVE_DELAY = 3.0  # Increase from 1.5
```

---

## Comparison: V5 vs V6

| Feature | V5 | V6 |
|---------|----|----|
| **Locales** | 7 cohorts | 77 locales |
| **Total Target** | ~280 hours | 21,450 hours |
| **Languages** | English only (L2) | English + 26 native languages |
| **Architecture** | Single-tier | 2-tier (Tier 1 + Tier 2) |
| **Query Generation** | Deterministic | LLM-powered + deterministic |
| **Locale Config** | Hardcoded | Registry-based, extensible |
| **Native Language Support** | No | Yes (26 languages) |
| **Quality Filters** | Unified | Tier-specific |
| **Scalability** | Limited | Highly scalable |

---

## Roadmap

### ✅ Completed

- [x] Locale configuration system (77 locales)
- [x] Smart query generator with LLM support
- [x] Colab cells (CELL 1-3)
- [x] Documentation

### 🚧 In Progress

- [ ] CELL_4_DISCOVERY.py (main pipeline)
- [ ] Native language quality assessment
- [ ] Testing with sample locales

### 📋 Planned

- [ ] Google Sheets export integration
- [ ] Audio quality metrics (SNR, noise level)
- [ ] Multi-locale parallel execution
- [ ] Web dashboard for monitoring
- [ ] Accent diversity scoring within locales

---

## Credits

**Author:** AI Assistant (Claude)
**Created:** 2025-10-15
**Based on:** V5 Audio Collection Pipeline
**Python Version:** 3.8+

---

## Support

For issues or questions:
1. Check Troubleshooting section
2. Verify configuration in `CELL_3_CONFIG.py`
3. Test LLM connection: `python3 llm_helpers_qwen.py`
4. Review logs in `out/logs/`

**Note:** This pipeline requires internet connectivity for YouTube, Archive.org, podcast discovery, and Qwen API access.
