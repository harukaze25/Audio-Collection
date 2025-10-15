"""
CELL 3: Configuration
V6 Audio Collection Pipeline - Configure your collection parameters
"""

import os
from pathlib import Path

class Config:
    """Configuration for V6 audio collection pipeline."""

    # ==========================================================================
    # API KEYS
    # ==========================================================================
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "sk-956e36ba254f4818bd7f7b6d8eaece60")
    USE_LLM = int(os.getenv("USE_LLM", "1"))  # 1=enabled, 0=disabled

    # ==========================================================================
    # PATHS
    # ==========================================================================
    WORKING_DIR = Path(os.getenv("OUTPUT_BASE", Path.cwd()))
    OUTPUT_DIR = WORKING_DIR / "clips"
    CLIPS_DIR = WORKING_DIR / "clips"  # Alias for consistency
    MANIFEST_DIR = WORKING_DIR / "manifests"
    MANIFESTS_DIR = WORKING_DIR / "manifests"  # Alias for consistency
    CACHE_DIR = WORKING_DIR / "cache"
    LOG_DIR = WORKING_DIR / "logs"
    METADATA_DIR = WORKING_DIR / "metadata"

    # Query seeds file (will be generated if not exists)
    QUERY_SEEDS_FILE = Path(__file__).parent / "query_seeds_v7.json"

    # State tracking
    SEEN_FILE = CACHE_DIR / "seen_urls.json"

    # ==========================================================================
    # COLLECTION PARAMETERS
    # ==========================================================================

    # Which locales to collect (leave empty for ALL)
    # Examples:
    #   LOCALES_TO_COLLECT = []  # Collect ALL 77 locales
    #   LOCALES_TO_COLLECT = ["IN_EN", "JP_EN", "HI_NATIVE"]  # Specific locales
    #   LOCALES_TO_COLLECT = "TIER1"  # All Tier 1 (Accented English)
    #   LOCALES_TO_COLLECT = "TIER2"  # All Tier 2 (Native Languages)
    LOCALES_TO_COLLECT = []  # Default: ALL

    # Per-locale quotas (queries per source)
    YOUTUBE_QUOTA_PER_LOCALE = 30   # Max YouTube queries per locale
    ARCHIVE_QUOTA_PER_LOCALE = 15   # Max Archive.org queries per locale
    PODCAST_QUOTA_PER_LOCALE = 10   # Max podcast queries per locale

    # Target clips per locale (stops after reaching this count)
    TARGET_CLIPS_PER_LOCALE = 40

    # ==========================================================================
    # QUALITY FILTERS
    # ==========================================================================

    # Universal filters (apply to all content)
    MIN_DURATION_SECONDS = 480       # 8 minutes minimum
    MAX_DURATION_SECONDS = 7200      # 2 hours maximum

    # Tier 1 filters (Accented English)
    MAX_VIEWS_TIER1 = 25000          # Skip high-view content
    MAX_SUBSCRIBERS_TIER1 = 50000    # Skip popular channels
    MIN_L2_SCORE_TIER1 = 5.0         # L2 quality score (0-10)

    # Tier 2 filters (Native Languages)
    MAX_VIEWS_TIER2 = 50000          # More lenient for native content
    MAX_SUBSCRIBERS_TIER2 = 100000   # More lenient for native content
    MIN_QUALITY_SCORE_TIER2 = 6.0    # Audio quality score (0-10)

    # ==========================================================================
    # AUDIO PROCESSING
    # ==========================================================================

    CLIP_START_SECONDS = 180         # Start clip at 3:00
    CLIP_END_SECONDS = 480           # End clip at 8:00 (5-minute clips)
    AUDIO_SAMPLE_RATE = 16000        # 16kHz
    AUDIO_CHANNELS = 1               # Mono

    # ==========================================================================
    # RATE LIMITING (delays between requests)
    # ==========================================================================

    YOUTUBE_DELAY = 2.0              # Seconds between YouTube queries
    ARCHIVE_DELAY = 1.5              # Seconds between Archive queries
    PODCAST_DELAY = 2.0              # Seconds between podcast queries
    GOOGLE_DELAY = 2.0               # Seconds between Google searches

    # ==========================================================================
    # LLM SETTINGS (Qwen API)
    # ==========================================================================

    QWEN_BASE_URL = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    QWEN_MODEL = "qwen-plus"
    QWEN_TEMPERATURE = 0.7
    QWEN_MAX_TOKENS = 1000

    # ==========================================================================
    # ADVANCED SETTINGS
    # ==========================================================================

    # Resume from previous run
    RESUME_ENABLED = True

    # Save interim results every N clips
    SAVE_INTERVAL = 10

    # Verbose logging
    VERBOSE = True

    # Max retries for failed downloads
    MAX_RETRIES = 3

    def __init__(self):
        """Initialize config and create directories."""
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.METADATA_DIR.mkdir(parents=True, exist_ok=True)

    def summary(self) -> str:
        """Print configuration summary."""
        output = []
        output.append("=" * 80)
        output.append("V6 AUDIO COLLECTION - CONFIGURATION SUMMARY")
        output.append("=" * 80)
        output.append("")

        output.append("🌍 LOCALES")
        output.append("-" * 80)
        if not self.LOCALES_TO_COLLECT:
            output.append("  Target: ALL 77 locales (51 Accented English + 26 Native Languages)")
        elif self.LOCALES_TO_COLLECT == "TIER1":
            output.append("  Target: TIER 1 - 51 Accented English locales")
        elif self.LOCALES_TO_COLLECT == "TIER2":
            output.append("  Target: TIER 2 - 26 Native Language locales")
        else:
            output.append(f"  Target: {len(self.LOCALES_TO_COLLECT)} specific locales")
            output.append(f"  Locales: {', '.join(self.LOCALES_TO_COLLECT[:5])}")
            if len(self.LOCALES_TO_COLLECT) > 5:
                output.append(f"           ... and {len(self.LOCALES_TO_COLLECT) - 5} more")

        output.append("")
        output.append("🎯 QUOTAS & TARGETS")
        output.append("-" * 80)
        output.append(f"  YouTube queries per locale: {self.YOUTUBE_QUOTA_PER_LOCALE}")
        output.append(f"  Archive queries per locale: {self.ARCHIVE_QUOTA_PER_LOCALE}")
        output.append(f"  Podcast queries per locale: {self.PODCAST_QUOTA_PER_LOCALE}")
        output.append(f"  Target clips per locale: {self.TARGET_CLIPS_PER_LOCALE}")

        output.append("")
        output.append("🎚️  QUALITY FILTERS")
        output.append("-" * 80)
        output.append(f"  Duration: {self.MIN_DURATION_SECONDS}s - {self.MAX_DURATION_SECONDS}s")
        output.append(f"  Tier 1 (Accented English):")
        output.append(f"    - Max views: {self.MAX_VIEWS_TIER1:,}")
        output.append(f"    - Max subscribers: {self.MAX_SUBSCRIBERS_TIER1:,}")
        output.append(f"    - Min L2 score: {self.MIN_L2_SCORE_TIER1}")
        output.append(f"  Tier 2 (Native Languages):")
        output.append(f"    - Max views: {self.MAX_VIEWS_TIER2:,}")
        output.append(f"    - Max subscribers: {self.MAX_SUBSCRIBERS_TIER2:,}")
        output.append(f"    - Min quality score: {self.MIN_QUALITY_SCORE_TIER2}")

        output.append("")
        output.append("🎵 AUDIO PROCESSING")
        output.append("-" * 80)
        output.append(f"  Clip duration: {self.CLIP_START_SECONDS}s → {self.CLIP_END_SECONDS}s ({self.CLIP_END_SECONDS - self.CLIP_START_SECONDS}s clips)")
        output.append(f"  Sample rate: {self.AUDIO_SAMPLE_RATE} Hz")
        output.append(f"  Channels: {self.AUDIO_CHANNELS} (mono)")

        output.append("")
        output.append("🤖 LLM SETTINGS")
        output.append("-" * 80)
        output.append(f"  Enabled: {'Yes' if self.USE_LLM else 'No'}")
        output.append(f"  Model: {self.QWEN_MODEL}")
        output.append(f"  API Key: {self.QWEN_API_KEY[:20]}..." if self.QWEN_API_KEY else "  API Key: Not set")

        output.append("")
        output.append("📁 PATHS")
        output.append("-" * 80)
        output.append(f"  Output: {self.OUTPUT_DIR}")
        output.append(f"  Manifests: {self.MANIFEST_DIR}")
        output.append(f"  Cache: {self.CACHE_DIR}")
        output.append(f"  Logs: {self.LOG_DIR}")

        output.append("")
        output.append("=" * 80)

        return "\n".join(output)


def main():
    """Display configuration."""
    config = Config()
    print(config.summary())
    print()
    print("✅ Configuration loaded successfully!")
    print()
    print("Next step: Run CELL_4_DISCOVERY.py to start collecting audio")
    print("=" * 80)


if __name__ == "__main__":
    main()
