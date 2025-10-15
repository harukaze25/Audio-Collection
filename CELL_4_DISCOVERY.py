#!/usr/bin/env python3
"""
CELL 4: Discovery and Execution Pipeline
V6 Audio Collection - 77 Locales (51 Accented English + 26 Native Languages)
"""

import os
import json
import subprocess
import time
import hashlib
import csv
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import quote_plus
import re

import requests
from bs4 import BeautifulSoup
import feedparser
from tqdm import tqdm

# Import V6 components
from locale_config import LOCALE_REGISTRY, LocaleConfig
from CELL_3_CONFIG import Config

# Import LLM helpers (optional)
try:
    from llm_helpers_qwen import L2Scorer, RSSResolver
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    print("[WARNING] llm_helpers_qwen.py not found. LLM features disabled.")


# ============================================================================
# STATE MANAGEMENT
# ============================================================================

class StateManager:
    """Manages seen URLs and locale progress."""

    def __init__(self, state_file: Path):
        self.state_file = state_file
        self.state: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        """Load state from file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                    # Convert lists to sets for O(1) lookup
                    if "seen_urls" in data:
                        data["seen_urls"] = {
                            k: set(v) for k, v in data["seen_urls"].items()
                        }
                    return data
            except Exception as e:
                print(f"[WARNING] Failed to load state: {e}")
                # Try to load backup
                backup_file = self.state_file.parent / f"{self.state_file.name}.backup"
                if backup_file.exists():
                    try:
                        with open(backup_file, 'r') as f:
                            data = json.load(f)
                            if "seen_urls" in data:
                                data["seen_urls"] = {k: set(v) for k, v in data["seen_urls"].items()}
                            print(f"[INFO] Loaded from backup: {backup_file}")
                            return data
                    except:
                        pass
        return {"seen_urls": {}, "locale_progress": {}}

    def _save(self):
        """Save state to file with atomic write and backup."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        # Convert sets to lists for JSON serialization
        save_state = {
            "seen_urls": {k: list(v) for k, v in self.state["seen_urls"].items()},
            "locale_progress": self.state["locale_progress"]
        }

        # Atomic write: write to temp file first
        temp_file = self.state_file.parent / f"{self.state_file.name}.tmp"
        try:
            with open(temp_file, 'w') as f:
                json.dump(save_state, f, indent=2)

            # Create backup of existing file
            if self.state_file.exists():
                backup_file = self.state_file.parent / f"{self.state_file.name}.backup"
                import shutil
                shutil.copy2(self.state_file, backup_file)

            # Atomic rename
            temp_file.rename(self.state_file)
        except Exception as e:
            print(f"[ERROR] Failed to save state: {e}")
            if temp_file.exists():
                temp_file.unlink()

    def is_seen(self, locale_id: str, url: str) -> bool:
        """Check if URL has been seen for this locale (O(1) lookup)."""
        if locale_id not in self.state["seen_urls"]:
            self.state["seen_urls"][locale_id] = set()
        return url in self.state["seen_urls"][locale_id]

    def mark_seen(self, locale_id: str, url: str):
        """Mark URL as seen for this locale (O(1) operation)."""
        if locale_id not in self.state["seen_urls"]:
            self.state["seen_urls"][locale_id] = set()
        self.state["seen_urls"][locale_id].add(url)
        self._save()

    def get_clips_count(self, locale_id: str) -> int:
        """Get number of successful clips for locale."""
        return self.state["locale_progress"].get(locale_id, {}).get("clips_count", 0)

    def increment_clips(self, locale_id: str):
        """Increment clips count for locale."""
        if locale_id not in self.state["locale_progress"]:
            self.state["locale_progress"][locale_id] = {"clips_count": 0}
        self.state["locale_progress"][locale_id]["clips_count"] += 1
        self._save()


# ============================================================================
# DISCOVERY PIPELINE
# ============================================================================

class DiscoveryPipeline:
    """Main discovery and collection pipeline for V6."""

    def __init__(self, config: Config):
        self.config = config
        self.state = StateManager(config.SEEN_FILE)
        self.registry = LOCALE_REGISTRY

        # Initialize LLM helpers if available
        if LLM_AVAILABLE and self.config.USE_LLM:
            self.l2_scorer = L2Scorer(api_key=config.QWEN_API_KEY)
            self.rss_resolver = RSSResolver(api_key=config.QWEN_API_KEY)
        else:
            self.l2_scorer = None
            self.rss_resolver = None

        # Load query seeds
        self.query_seeds = self._load_query_seeds()

        # Discovery reports per locale
        self.discovery_data: Dict[str, List[Dict]] = {}
        self.manifest_data: Dict[str, List[Dict]] = {}

    def _load_query_seeds(self) -> Dict[str, Dict[str, List[str]]]:
        """Load query seeds from file."""
        if not self.config.QUERY_SEEDS_FILE.exists():
            print(f"[ERROR] Query seeds file not found: {self.config.QUERY_SEEDS_FILE}")
            print("  → Run: python3 query_generator.py")
            return {}

        with open(self.config.QUERY_SEEDS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _make_request_with_retry(self, url: str, max_retries: int = 3, **kwargs) -> Optional[requests.Response]:
        """Make HTTP request with exponential backoff retry."""
        for attempt in range(max_retries):
            try:
                response = requests.get(url, **kwargs)
                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # Rate limit
                    wait_time = (2 ** attempt) * 2  # Longer wait for rate limits
                    print(f"    [RATE LIMIT] Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    print(f"    [WARNING] HTTP {response.status_code}, attempt {attempt + 1}/{max_retries}")
            except requests.RequestException as e:
                print(f"    [WARNING] Request failed: {e}, attempt {attempt + 1}/{max_retries}")
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                    time.sleep(wait_time)
        return None

    def run(self, locale_ids: Optional[List[str]] = None):
        """Run discovery pipeline for specified locales."""

        # Determine which locales to process
        if locale_ids is None:
            if not self.config.LOCALES_TO_COLLECT:
                # All locales
                locales = self.registry.get_all_locales()
            elif self.config.LOCALES_TO_COLLECT == "TIER1":
                locales = self.registry.get_tier1_locales()
            elif self.config.LOCALES_TO_COLLECT == "TIER2":
                locales = self.registry.get_tier2_locales()
            else:
                # Specific locale IDs
                locales = [self.registry.get_locale(lid) for lid in self.config.LOCALES_TO_COLLECT]
                locales = [loc for loc in locales if loc is not None]
        else:
            locales = [self.registry.get_locale(lid) for lid in locale_ids]
            locales = [loc for loc in locales if loc is not None]

        if not locales:
            print("[ERROR] No locales to process!")
            return

        print("=" * 80)
        print(f"V6 AUDIO COLLECTION - DISCOVERY PIPELINE")
        print("=" * 80)
        print(f"Locales to process: {len(locales)}")
        print(f"LLM enabled: {self.config.USE_LLM and LLM_AVAILABLE}")
        print("=" * 80)
        print()

        # Process each locale
        for i, locale in enumerate(locales, 1):
            print(f"\n{'=' * 80}")
            print(f"[{i}/{len(locales)}] PROCESSING: {locale.display_name} ({locale.locale_id})")
            print(f"{'=' * 80}")

            self._process_locale(locale)

        # Save final reports
        self._save_all_reports()

        print("\n" + "=" * 80)
        print("✅ DISCOVERY PIPELINE COMPLETE")
        print("=" * 80)

    def _process_locale(self, locale: LocaleConfig):
        """Process a single locale."""

        # Check if we've already reached target
        current_clips = self.state.get_clips_count(locale.locale_id)
        if current_clips >= self.config.TARGET_CLIPS_PER_LOCALE:
            print(f"  ✓ Target already reached: {current_clips}/{self.config.TARGET_CLIPS_PER_LOCALE} clips")
            return

        # Get queries for this locale
        if locale.locale_id not in self.query_seeds:
            print(f"  ✗ No query seeds found for {locale.locale_id}")
            return

        queries = self.query_seeds[locale.locale_id]

        print(f"\n📊 Locale Info:")
        print(f"  Tier: {locale.tier} ({'Accented English' if locale.tier == 1 else 'Native Language'})")
        print(f"  Language: {locale.search_language}")
        print(f"  Target: {locale.target_hours} hours")
        print(f"  Current clips: {current_clips}/{self.config.TARGET_CLIPS_PER_LOCALE}")
        print(f"  Queries: {len(queries.get('youtube', []))} YT, {len(queries.get('archive', []))} Archive, {len(queries.get('podcast', []))} Podcast")

        # Initialize discovery data for this locale
        self.discovery_data[locale.locale_id] = []
        self.manifest_data[locale.locale_id] = []

        # YouTube discovery
        print(f"\n🔍 YouTube Discovery...")
        self._discover_youtube(locale, queries.get('youtube', []))

        # Archive.org discovery
        print(f"\n🔍 Archive.org Discovery...")
        self._discover_archive(locale, queries.get('archive', []))

        # Podcast discovery
        print(f"\n🔍 Podcast Discovery...")
        self._discover_podcast(locale, queries.get('podcast', []))

        # Summary
        clips_collected = self.state.get_clips_count(locale.locale_id) - current_clips
        print(f"\n📊 Locale Summary:")
        print(f"  Discovered: {len(self.discovery_data[locale.locale_id])} items")
        print(f"  Clipped: {clips_collected} new clips")
        print(f"  Total clips: {self.state.get_clips_count(locale.locale_id)}/{self.config.TARGET_CLIPS_PER_LOCALE}")

    # ========================================================================
    # YOUTUBE DISCOVERY
    # ========================================================================

    def _discover_youtube(self, locale: LocaleConfig, queries: List[str]):
        """Discover audio from YouTube."""

        quota = min(len(queries), self.config.YOUTUBE_QUOTA_PER_LOCALE)
        queries_to_run = queries[:quota]

        for i, query in enumerate(queries_to_run, 1):
            # Check if target reached
            if self.state.get_clips_count(locale.locale_id) >= self.config.TARGET_CLIPS_PER_LOCALE:
                print(f"  ✓ Target reached, stopping YouTube discovery")
                break

            print(f"  [{i}/{len(queries_to_run)}] Query: {query[:60]}...")

            try:
                # Use yt-dlp to search with full JSON metadata
                cmd = [
                    "yt-dlp",
                    "--dump-json",
                    "--skip-download",
                    f"ytsearch{5}:{query}"  # Get top 5 results
                ]

                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

                if result.returncode != 0:
                    continue

                # Parse JSON results (one per line)
                for line in result.stdout.strip().split('\n'):
                    if not line:
                        continue

                    try:
                        video_data = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    video_id = video_data.get('id', '')
                    if not video_id:
                        continue

                    url = f"https://www.youtube.com/watch?v={video_id}"

                    # Skip if seen
                    if self.state.is_seen(locale.locale_id, url):
                        continue

                    # Build metadata from JSON
                    metadata = {
                        'url': url,
                        'title': video_data.get('title', 'Unknown'),
                        'duration': video_data.get('duration', 0),  # Now we get actual duration!
                        'views': video_data.get('view_count', 0),
                        'subscribers': video_data.get('channel_subscriber_count', 0),
                        'source': 'youtube',
                        'query': query,
                        'description': video_data.get('description', '')[:500]  # First 500 chars
                    }

                    # Filter and process
                    if self._filter_youtube(locale, metadata):
                        self._process_and_clip(locale, metadata)

                time.sleep(self.config.YOUTUBE_DELAY)

            except Exception as e:
                print(f"    ✗ Error: {e}")
                continue

    def _filter_youtube(self, locale: LocaleConfig, metadata: Dict) -> bool:
        """Filter YouTube results based on locale tier."""

        # Universal filters
        if metadata['duration'] < self.config.MIN_DURATION_SECONDS:
            return False
        if metadata['duration'] > 7200:  # 2 hours max
            return False

        # Tier-specific filters
        if locale.tier == 1:  # Accented English
            if metadata['views'] > self.config.MAX_VIEWS_TIER1:
                return False
            if metadata['subscribers'] > self.config.MAX_SUBSCRIBERS_TIER1:
                return False
        else:  # Native languages
            if metadata['views'] > self.config.MAX_VIEWS_TIER2:
                return False
            if metadata['subscribers'] > self.config.MAX_SUBSCRIBERS_TIER2:
                return False

        return True

    # ========================================================================
    # ARCHIVE.ORG DISCOVERY
    # ========================================================================

    def _discover_archive(self, locale: LocaleConfig, queries: List[str]):
        """Discover audio from Archive.org."""

        quota = min(len(queries), self.config.ARCHIVE_QUOTA_PER_LOCALE)
        queries_to_run = queries[:quota]

        for i, query in enumerate(queries_to_run, 1):
            # Check if target reached
            if self.state.get_clips_count(locale.locale_id) >= self.config.TARGET_CLIPS_PER_LOCALE:
                print(f"  ✓ Target reached, stopping Archive discovery")
                break

            print(f"  [{i}/{len(queries_to_run)}] Query: {query[:60]}...")

            try:
                # Archive.org advanced search
                search_url = "https://archive.org/advancedsearch.php"
                params = {
                    'q': f"{query} AND mediatype:audio",
                    'fl[]': ['identifier', 'title', 'duration', 'format'],
                    'rows': 10,
                    'output': 'json'
                }

                response = self._make_request_with_retry(search_url, params=params, timeout=10)
                if not response:
                    continue

                data = response.json()
                items = data.get('response', {}).get('docs', [])

                for item in items:
                    identifier = item.get('identifier')
                    if not identifier:
                        continue

                    url = f"https://archive.org/details/{identifier}"

                    # Skip if seen
                    if self.state.is_seen(locale.locale_id, url):
                        continue

                    # Build metadata
                    metadata = {
                        'url': url,
                        'title': item.get('title', 'Unknown'),
                        'duration': self._parse_duration(item.get('duration', '0')),
                        'format': item.get('format', []),
                        'source': 'archive',
                        'query': query
                    }

                    # Filter and process
                    if self._filter_archive(locale, metadata):
                        self._process_and_clip(locale, metadata)

                time.sleep(self.config.ARCHIVE_DELAY)

            except Exception as e:
                print(f"    ✗ Error: {e}")
                continue

    def _filter_archive(self, locale: LocaleConfig, metadata: Dict) -> bool:
        """Filter Archive.org results."""

        if metadata['duration'] < self.config.MIN_DURATION_SECONDS:
            return False
        if metadata['duration'] > 7200:
            return False

        return True

    def _parse_duration(self, duration_str: str) -> int:
        """Parse duration string to seconds."""
        try:
            if isinstance(duration_str, (int, float)):
                return int(duration_str)

            # Try direct int conversion
            return int(float(duration_str))
        except:
            return 0

    # ========================================================================
    # PODCAST DISCOVERY
    # ========================================================================

    def _discover_podcast(self, locale: LocaleConfig, queries: List[str]):
        """Discover audio from podcast RSS feeds."""

        quota = min(len(queries), self.config.PODCAST_QUOTA_PER_LOCALE)
        queries_to_run = queries[:quota]

        for i, query in enumerate(queries_to_run, 1):
            # Check if target reached
            if self.state.get_clips_count(locale.locale_id) >= self.config.TARGET_CLIPS_PER_LOCALE:
                print(f"  ✓ Target reached, stopping Podcast discovery")
                break

            print(f"  [{i}/{len(queries_to_run)}] Query: {query[:60]}...")

            try:
                # Search for podcast RSS feeds via Google
                rss_url = self._find_podcast_rss(query)
                if not rss_url:
                    continue

                # Parse RSS feed
                feed = feedparser.parse(rss_url)

                for entry in feed.entries[:5]:  # Top 5 episodes
                    # Get audio URL
                    audio_url = None
                    for link in entry.get('links', []):
                        if link.get('type', '').startswith('audio'):
                            audio_url = link.get('href')
                            break

                    if not audio_url:
                        continue

                    # Skip if seen
                    if self.state.is_seen(locale.locale_id, audio_url):
                        continue

                    # Build metadata
                    metadata = {
                        'url': audio_url,
                        'title': entry.get('title', 'Unknown'),
                        'duration': self._estimate_podcast_duration(entry),
                        'source': 'podcast',
                        'query': query,
                        'podcast_name': feed.feed.get('title', 'Unknown')
                    }

                    # Filter and process
                    if self._filter_podcast(locale, metadata):
                        self._process_and_clip(locale, metadata)

                time.sleep(self.config.PODCAST_DELAY)

            except Exception as e:
                print(f"    ✗ Error: {e}")
                continue

    def _find_podcast_rss(self, query: str) -> Optional[str]:
        """Find podcast RSS feed URL via Google search."""
        try:
            search_url = f"https://www.google.com/search?q={quote_plus(query + ' rss feed podcast')}"
            headers = {'User-Agent': 'Mozilla/5.0'}

            response = self._make_request_with_retry(search_url, headers=headers, timeout=10)
            if not response:
                return None

            soup = BeautifulSoup(response.text, 'html.parser')

            # Look for RSS patterns in links
            for link in soup.find_all('a', href=True):
                href = link['href']
                if 'rss' in href.lower() or 'feed' in href.lower():
                    # Extract actual URL
                    if href.startswith('/url?q='):
                        href = href.split('/url?q=')[1].split('&')[0]
                    return href

            return None

        except Exception:
            return None

    def _filter_podcast(self, locale: LocaleConfig, metadata: Dict) -> bool:
        """Filter podcast results."""

        if metadata['duration'] < self.config.MIN_DURATION_SECONDS:
            return False

        return True

    def _estimate_podcast_duration(self, entry: Any) -> int:
        """Estimate podcast episode duration."""
        # Try itunes:duration
        if hasattr(entry, 'itunes_duration'):
            try:
                duration_str = entry.itunes_duration
                # Parse HH:MM:SS or MM:SS or seconds
                parts = duration_str.split(':')
                if len(parts) == 3:
                    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                elif len(parts) == 2:
                    return int(parts[0]) * 60 + int(parts[1])
                else:
                    return int(duration_str)
            except:
                pass

        # Default estimate: 30 minutes
        return 1800

    # ========================================================================
    # PROCESSING AND CLIPPING
    # ========================================================================

    def _process_and_clip(self, locale: LocaleConfig, metadata: Dict):
        """Process item and create audio clip."""

        # Add to discovery report
        discovery_item = {
            'locale_id': locale.locale_id,
            'locale_name': locale.display_name,
            'tier': locale.tier,
            **metadata
        }
        self.discovery_data[locale.locale_id].append(discovery_item)

        # Check L2 score for Tier 1
        if locale.tier == 1 and locale.use_l2_scoring:
            if self.l2_scorer:
                # Ensure metadata has description field
                if 'description' not in metadata:
                    metadata['description'] = ''
                # Ensure metadata has duration_seconds field
                if 'duration_seconds' not in metadata:
                    metadata['duration_seconds'] = metadata.get('duration', 0)

                l2_score = self.l2_scorer.score(locale.display_name, metadata)
                if l2_score < self.config.MIN_L2_SCORE_TIER1:
                    return
            else:
                # Use heuristic
                if not self._heuristic_l2_check(metadata.get('title', '')):
                    return

        # Download and clip
        success = self._download_and_clip(locale, metadata)

        if success:
            # Mark as seen
            self.state.mark_seen(locale.locale_id, metadata['url'])

            # Increment counter
            self.state.increment_clips(locale.locale_id)

            # Add to manifest
            manifest_item = {
                'locale_id': locale.locale_id,
                'locale_name': locale.display_name,
                'tier': locale.tier,
                **metadata,
                'clip_path': self._get_clip_path(locale, metadata)
            }
            self.manifest_data[locale.locale_id].append(manifest_item)

    def _heuristic_l2_check(self, title: str) -> bool:
        """Basic heuristic check for L2 content."""
        title_lower = title.lower()

        # Red flags
        red_flags = ['music', 'song', 'asmr', 'audiobook', 'meditation', 'sleep']
        if any(flag in title_lower for flag in red_flags):
            return False

        # Green flags
        green_flags = ['interview', 'podcast', 'conversation', 'talk', 'discussion', 'vlog']
        if any(flag in title_lower for flag in green_flags):
            return True

        return True  # Default accept

    def _download_and_clip(self, locale: LocaleConfig, metadata: Dict) -> bool:
        """Download audio and extract clip with proper cleanup."""

        downloaded_file = None
        temp_files = []

        try:
            # Create output directory
            locale_clips_dir = self.config.CLIPS_DIR / locale.locale_id
            locale_clips_dir.mkdir(parents=True, exist_ok=True)

            # Generate filename
            url_hash = hashlib.md5(metadata['url'].encode()).hexdigest()[:8]
            safe_title = re.sub(r'[^\w\s-]', '', metadata.get('title', 'Unknown'))[:30]
            safe_title = re.sub(r'[-\s]+', '_', safe_title)

            clip_filename = f"{locale.locale_id}_{metadata['source']}_{safe_title}_{url_hash}.wav"
            clip_path = locale_clips_dir / clip_filename

            # Skip if already exists and non-zero size
            if clip_path.exists() and clip_path.stat().st_size > 0:
                return True

            # Download with yt-dlp
            temp_path = locale_clips_dir / f"temp_{url_hash}.tmp"

            download_cmd = [
                "yt-dlp",
                "-x",  # Extract audio
                "--audio-format", "wav",
                "-o", str(temp_path),
                metadata['url']
            ]

            result = subprocess.run(download_cmd, capture_output=True, text=True, timeout=120)

            if result.returncode != 0:
                return False

            # Find downloaded file
            for f in locale_clips_dir.glob(f"temp_{url_hash}*"):
                downloaded_file = f
                temp_files.append(f)
                break

            if not downloaded_file or not downloaded_file.exists():
                return False

            # Extract clip (3:00 → 8:00)
            clip_cmd = [
                "ffmpeg",
                "-i", str(downloaded_file),
                "-ss", str(self.config.CLIP_START_SECONDS),
                "-t", str(self.config.CLIP_END_SECONDS - self.config.CLIP_START_SECONDS),
                "-ar", str(self.config.AUDIO_SAMPLE_RATE),
                "-ac", str(self.config.AUDIO_CHANNELS),
                "-y",
                str(clip_path)
            ]

            result = subprocess.run(clip_cmd, capture_output=True, timeout=60)

            # Verify clip was created successfully
            if result.returncode == 0 and clip_path.exists() and clip_path.stat().st_size > 0:
                print(f"    ✓ Clipped: {clip_filename}")
                return True
            else:
                # Remove failed/empty clip
                if clip_path.exists():
                    clip_path.unlink()
                return False

        except Exception as e:
            print(f"    ✗ Clip failed: {e}")
            return False
        finally:
            # ALWAYS cleanup temp files, even on exception
            for temp_file in temp_files:
                try:
                    if temp_file and temp_file.exists():
                        temp_file.unlink()
                except Exception as cleanup_error:
                    print(f"    [WARNING] Failed to cleanup {temp_file}: {cleanup_error}")

    def _get_clip_path(self, locale: LocaleConfig, metadata: Dict) -> str:
        """Get relative clip path."""
        url_hash = hashlib.md5(metadata['url'].encode()).hexdigest()[:8]
        safe_title = re.sub(r'[^\w\s-]', '', metadata['title'])[:30]
        safe_title = re.sub(r'[-\s]+', '_', safe_title)

        clip_filename = f"{locale.locale_id}_{metadata['source']}_{safe_title}_{url_hash}.wav"
        return f"clips/{locale.locale_id}/{clip_filename}"

    # ========================================================================
    # REPORTING
    # ========================================================================

    def _save_all_reports(self):
        """Save discovery reports and manifests for all locales."""

        print("\n📊 Saving reports...")

        # Save per-locale reports
        for locale_id in self.discovery_data.keys():
            self._save_locale_report(locale_id)

        # Save combined report
        self._save_combined_report()

        print("  ✓ All reports saved")

    def _save_locale_report(self, locale_id: str):
        """Save report for a single locale."""

        # Discovery report
        discovery_file = self.config.MANIFESTS_DIR / f"discovery_{locale_id}.csv"
        if self.discovery_data[locale_id]:
            with open(discovery_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.discovery_data[locale_id][0].keys())
                writer.writeheader()
                writer.writerows(self.discovery_data[locale_id])

        # Manifest
        manifest_file = self.config.MANIFESTS_DIR / f"manifest_{locale_id}.csv"
        if self.manifest_data[locale_id]:
            with open(manifest_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.manifest_data[locale_id][0].keys())
                writer.writeheader()
                writer.writerows(self.manifest_data[locale_id])

    def _save_combined_report(self):
        """Save combined report across all locales."""

        # Combined discovery
        all_discovery = []
        for items in self.discovery_data.values():
            all_discovery.extend(items)

        if all_discovery:
            discovery_file = self.config.MANIFESTS_DIR / "discovery_all_locales.csv"
            with open(discovery_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=all_discovery[0].keys())
                writer.writeheader()
                writer.writerows(all_discovery)

        # Combined manifest
        all_manifest = []
        for items in self.manifest_data.values():
            all_manifest.extend(items)

        if all_manifest:
            manifest_file = self.config.MANIFESTS_DIR / "manifest_all_locales.csv"
            with open(manifest_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=all_manifest[0].keys())
                writer.writeheader()
                writer.writerows(all_manifest)


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution."""

    config = Config()
    pipeline = DiscoveryPipeline(config)

    # Run pipeline
    # You can customize which locales to run by passing locale_ids:
    # pipeline.run(locale_ids=["IN_EN", "JP_EN", "HI_NATIVE"])

    # Or use config settings:
    pipeline.run()


if __name__ == "__main__":
    main()
