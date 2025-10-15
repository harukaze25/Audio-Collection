# V6 Pipeline - Critical Fixes Implementation Guide

This document provides **copy-paste ready code** to fix the 10 most critical issues identified in the runtime analysis.

---

## Fix 1: Pre-Flight Dependency Validation

**Problem:** Pipeline crashes when yt-dlp or ffmpeg missing (Scenario 2, 4)

**Location:** Add to `CELL_4_DISCOVERY.py` after imports

```python
class DependencyChecker:
    """Validates required dependencies before pipeline starts."""

    @staticmethod
    def check_all():
        """Run all dependency checks. Raises RuntimeError if any fail."""
        DependencyChecker.check_python_packages()
        DependencyChecker.check_external_commands()
        DependencyChecker.check_disk_space()
        DependencyChecker.check_api_keys()

    @staticmethod
    def check_python_packages():
        """Check required Python packages."""
        required = {
            'requests': 'requests',
            'bs4': 'beautifulsoup4',
            'feedparser': 'feedparser',
            'tqdm': 'tqdm',
        }

        missing = []
        for module, package in required.items():
            try:
                __import__(module)
            except ImportError:
                missing.append(package)

        if missing:
            raise RuntimeError(
                f"Missing required packages: {', '.join(missing)}\n"
                f"Install with: pip install {' '.join(missing)}"
            )

    @staticmethod
    def check_external_commands():
        """Check external command-line tools."""
        required_commands = {
            'yt-dlp': 'pip install yt-dlp',
            'ffmpeg': 'brew install ffmpeg (macOS) or apt install ffmpeg (Linux)',
        }

        missing = {}
        for cmd, install_hint in required_commands.items():
            try:
                result = subprocess.run(
                    [cmd, '--version'],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode != 0:
                    missing[cmd] = install_hint
            except (FileNotFoundError, subprocess.TimeoutExpired):
                missing[cmd] = install_hint

        if missing:
            msg = ["Missing required command-line tools:"]
            for cmd, hint in missing.items():
                msg.append(f"  - {cmd}: {hint}")
            raise RuntimeError('\n'.join(msg))

    @staticmethod
    def check_disk_space(required_gb=50):
        """Check available disk space."""
        import shutil
        from pathlib import Path

        config = Config()
        try:
            stat = shutil.disk_usage(config.OUTPUT_DIR.parent)
            available_gb = stat.free / (1024**3)

            if available_gb < required_gb:
                raise RuntimeError(
                    f"Insufficient disk space: {available_gb:.1f}GB available\n"
                    f"Required: At least {required_gb}GB for 77 locales\n"
                    f"Action: Free up {required_gb - available_gb:.1f}GB or reduce locale count"
                )

            print(f"✓ Disk space check: {available_gb:.1f}GB available")

        except Exception as e:
            print(f"⚠ Warning: Could not check disk space: {e}")

    @staticmethod
    def check_api_keys():
        """Validate API keys if LLM enabled."""
        config = Config()

        if config.USE_LLM:
            if not config.QWEN_API_KEY or config.QWEN_API_KEY == "your-key-here":
                raise RuntimeError(
                    "LLM enabled but QWEN_API_KEY not set.\n"
                    "Action: Set environment variable QWEN_API_KEY or disable LLM (USE_LLM=0)"
                )

            # Test API connection
            print("⏳ Testing Qwen API connection...")
            try:
                from llm_helpers_qwen import test_qwen_connection
                if not test_qwen_connection(config.QWEN_API_KEY):
                    raise RuntimeError(
                        "Qwen API connection failed. Check your API key.\n"
                        "Action: Verify QWEN_API_KEY or disable LLM (USE_LLM=0)"
                    )
                print("✓ Qwen API connection successful")
            except ImportError:
                print("⚠ Warning: Cannot test API (llm_helpers_qwen not found)")
        else:
            print("ℹ LLM features disabled (USE_LLM=0)")
```

**Usage in main():**
```python
def main():
    """Main execution."""
    print("=" * 80)
    print("V6 AUDIO COLLECTION - PRE-FLIGHT CHECKS")
    print("=" * 80)

    try:
        DependencyChecker.check_all()
        print("✓ All pre-flight checks passed\n")
    except RuntimeError as e:
        print(f"\n❌ Pre-flight check failed:\n{e}\n")
        return 1

    config = Config()
    pipeline = DiscoveryPipeline(config)
    pipeline.run()

if __name__ == "__main__":
    exit(main() or 0)
```

---

## Fix 2: Atomic State Saves with Backup

**Problem:** State file corrupted on crash/interrupt (Scenario 9)

**Location:** Replace `StateManager._save()` method

```python
class StateManager:
    """Manages seen URLs and locale progress."""

    def __init__(self, state_file: Path):
        self.state_file = state_file
        self.backup_file = state_file.with_suffix('.bak')
        self.state: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        """Load state from file with backup recovery."""

        # Try primary state file
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    print(f"✓ Loaded state from {self.state_file.name}")
                    return state
            except json.JSONDecodeError as e:
                print(f"⚠ Primary state file corrupted: {e}")

        # Try backup file
        if self.backup_file.exists():
            try:
                with open(self.backup_file, 'r') as f:
                    state = json.load(f)
                    print(f"✓ Restored state from backup")
                    # Restore backup as primary
                    import shutil
                    shutil.copy(self.backup_file, self.state_file)
                    return state
            except json.JSONDecodeError:
                print(f"⚠ Backup state file also corrupted")

        # Start fresh
        print(f"ℹ Starting with fresh state")
        return {"seen_urls": {}, "locale_progress": {}}

    def _save(self):
        """Atomic save with backup."""
        import tempfile

        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)

            # Create backup of current state (if exists)
            if self.state_file.exists():
                import shutil
                shutil.copy(self.state_file, self.backup_file)

            # Write to temp file first (atomic operation)
            temp_fd, temp_path = tempfile.mkstemp(
                dir=self.state_file.parent,
                prefix='.state_tmp_',
                suffix='.json'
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

        except PermissionError as e:
            print(f"⚠ Warning: Cannot save state file: {e}")
            print(f"   State will not persist. Check permissions on: {self.state_file.parent}")
            # Don't crash - allow pipeline to continue

        except Exception as e:
            print(f"⚠ Warning: State save failed: {e}")
```

---

## Fix 3: Download Error Handling with Cleanup

**Problem:** Temp files leak on error, URLs retry infinitely (Scenario 6, 7)

**Location:** Replace `_download_and_clip()` method

```python
def _download_and_clip(self, locale: LocaleConfig, metadata: Dict) -> bool:
    """Download audio and extract clip with robust error handling."""

    downloaded_file = None
    try:
        # Create output directory
        locale_clips_dir = self.config.CLIPS_DIR / locale.locale_id
        locale_clips_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename
        url_hash = hashlib.md5(metadata['url'].encode()).hexdigest()[:8]
        safe_title = re.sub(r'[^\w\s-]', '', metadata['title'])[:30]
        safe_title = re.sub(r'[-\s]+', '_', safe_title)

        clip_filename = f"{locale.locale_id}_{metadata['source']}_{safe_title}_{url_hash}.wav"
        clip_path = locale_clips_dir / clip_filename

        # Skip if already exists
        if clip_path.exists():
            print(f"    ℹ Clip already exists, skipping")
            return True

        # Download with yt-dlp
        temp_path = locale_clips_dir / f"temp_{url_hash}.tmp"

        download_cmd = [
            "yt-dlp",
            "-x",  # Extract audio
            "--audio-format", "wav",
            "--no-playlist",  # Don't download playlists
            "-o", str(temp_path),
            metadata['url']
        ]

        try:
            result = subprocess.run(
                download_cmd,
                capture_output=True,
                text=True,
                timeout=120
            )
        except subprocess.TimeoutExpired:
            print(f"    ✗ Download timeout (120s) - URL marked as seen")
            # Mark as seen to avoid infinite retries
            self.state.mark_seen(locale.locale_id, metadata['url'])
            return False

        if result.returncode != 0:
            error = result.stderr.strip()

            # Mark as seen for specific errors (don't retry)
            if any(x in error for x in ['Private video', 'age', 'not available', 'blocked']):
                print(f"    ✗ Download failed: {error[:100]}")
                print(f"    ℹ Marking as seen (won't retry)")
                self.state.mark_seen(locale.locale_id, metadata['url'])

            return False

        # Find downloaded file (yt-dlp adds extension)
        downloaded_file = None
        for f in locale_clips_dir.glob(f"temp_{url_hash}*"):
            if not f.name.endswith('.part'):  # Ignore partial downloads
                downloaded_file = f
                break

        if not downloaded_file or not downloaded_file.exists():
            print(f"    ✗ Download succeeded but file not found")
            return False

        # Extract clip (3:00 → 8:00)
        clip_duration = self.config.CLIP_END_SECONDS - self.config.CLIP_START_SECONDS

        clip_cmd = [
            "ffmpeg",
            "-i", str(downloaded_file),
            "-ss", str(self.config.CLIP_START_SECONDS),
            "-t", str(clip_duration),
            "-ar", str(self.config.AUDIO_SAMPLE_RATE),
            "-ac", str(self.config.AUDIO_CHANNELS),
            "-y",  # Overwrite
            "-loglevel", "error",  # Only show errors
            str(clip_path)
        ]

        try:
            result = subprocess.run(
                clip_cmd,
                capture_output=True,
                stderr=subprocess.PIPE,
                timeout=60
            )
        except subprocess.TimeoutExpired:
            print(f"    ✗ ffmpeg timeout (60s)")
            return False
        finally:
            # ALWAYS cleanup temp file
            if downloaded_file and downloaded_file.exists():
                try:
                    downloaded_file.unlink()
                except Exception as e:
                    print(f"    ⚠ Could not delete temp file: {e}")

        # Check ffmpeg success
        if result.returncode != 0:
            error = result.stderr.decode('utf-8', errors='ignore')

            if 'Invalid argument' in error or 'seek' in error.lower():
                print(f"    ✗ Video too short for clip extraction")
            elif 'Duration' in error:
                print(f"    ✗ Video duration insufficient")
            else:
                print(f"    ✗ ffmpeg error: {error[:100]}")

            return False

        # Verify clip was created
        if not clip_path.exists():
            print(f"    ✗ Clip file not created (unknown error)")
            return False

        # Check clip file size (should be > 1MB for 5min audio)
        clip_size_mb = clip_path.stat().st_size / (1024**2)
        if clip_size_mb < 0.5:
            print(f"    ✗ Clip file suspiciously small ({clip_size_mb:.1f}MB)")
            clip_path.unlink()  # Delete bad clip
            return False

        print(f"    ✓ Clipped: {clip_filename} ({clip_size_mb:.1f}MB)")
        return True

    except OSError as e:
        if e.errno == 28:  # No space left on device
            print(f"\n{'=' * 80}")
            print(f"❌ CRITICAL ERROR: Disk full!")
            print(f"{'=' * 80}")
            print(f"Action required:")
            print(f"  1. Free up disk space")
            print(f"  2. Clean up temp files in: {locale_clips_dir}")
            print(f"  3. Resume with: RESUME_ENABLED=True")
            print(f"{'=' * 80}\n")
            raise  # Stop pipeline completely

        print(f"    ✗ Clip failed: {e}")
        return False

    except Exception as e:
        print(f"    ✗ Clip failed: {e}")
        return False

    finally:
        # Final cleanup attempt
        if downloaded_file and downloaded_file.exists():
            try:
                downloaded_file.unlink()
            except:
                pass  # Best effort
```

---

## Fix 4: Network Retry with Exponential Backoff

**Problem:** No retry on network errors, rate limits (Scenario 5, 10)

**Location:** Add new method to `DiscoveryPipeline` class

```python
class DiscoveryPipeline:
    """Main discovery and collection pipeline for V6."""

    def _request_with_retry(
        self,
        url: str,
        max_retries: int = 3,
        timeout: int = 10,
        **kwargs
    ) -> Optional[requests.Response]:
        """Make HTTP request with exponential backoff retry."""

        for attempt in range(max_retries):
            try:
                response = requests.get(url, timeout=timeout, **kwargs)

                if response.status_code == 200:
                    return response

                elif response.status_code == 429:  # Rate limited
                    wait_time = min(2 ** attempt * 5, 60)  # Max 60s wait
                    retry_after = response.headers.get('Retry-After')

                    if retry_after:
                        try:
                            wait_time = int(retry_after)
                        except ValueError:
                            pass

                    print(f"    ⏳ Rate limited, waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue

                elif response.status_code >= 500:  # Server error
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt
                        print(f"    ⏳ Server error, retry in {wait_time}s...")
                        time.sleep(wait_time)
                        continue

                # Other error - don't retry
                return response

            except (requests.ConnectionError, requests.Timeout) as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"    ⏳ Network error, retry {attempt+1}/{max_retries} in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print(f"    ✗ Network error after {max_retries} attempts: {e}")
                    return None

            except Exception as e:
                print(f"    ✗ Request failed: {e}")
                return None

        return None
```

**Usage in Archive discovery:**
```python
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

            # Use retry logic
            response = self._request_with_retry(search_url, params=params, timeout=10)

            if not response or response.status_code != 200:
                print(f"    ✗ Search failed (status: {response.status_code if response else 'timeout'})")
                continue

            data = response.json()
            items = data.get('response', {}).get('docs', [])

            if not items:
                print(f"    ℹ No results found")
                continue

            # ... rest of processing ...
            time.sleep(self.config.ARCHIVE_DELAY)

        except Exception as e:
            print(f"    ✗ Error: {e}")
            continue
```

---

## Fix 5: Better Error Reporting and Logging

**Problem:** Silent failures, no debugging info (Multiple scenarios)

**Location:** Add to `DiscoveryPipeline.__init__()`

```python
import logging
from datetime import datetime

class DiscoveryPipeline:
    """Main discovery and collection pipeline for V6."""

    def __init__(self, config: Config):
        self.config = config
        self.state = StateManager(config.SEEN_FILE)
        self.registry = LOCALE_REGISTRY

        # Setup logging
        self._setup_logging()

        # Error tracking
        self.errors = {
            'download_timeout': [],
            'download_failed': [],
            'clip_failed': [],
            'network_error': [],
            'api_error': [],
        }

        # Statistics
        self.stats = {
            'queries_attempted': 0,
            'queries_succeeded': 0,
            'downloads_attempted': 0,
            'downloads_succeeded': 0,
            'clips_created': 0,
        }

        # ... rest of init ...

    def _setup_logging(self):
        """Setup file and console logging."""
        self.config.LOG_DIR.mkdir(parents=True, exist_ok=True)

        # Create log file with timestamp
        log_file = self.config.LOG_DIR / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()  # Also print to console
            ]
        )

        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Pipeline started - Log file: {log_file}")

    def _log_error(self, error_type: str, locale_id: str, context: str, details: str):
        """Log error with context."""
        error_entry = {
            'timestamp': datetime.now().isoformat(),
            'locale_id': locale_id,
            'context': context,
            'details': details
        }

        if error_type in self.errors:
            self.errors[error_type].append(error_entry)

        self.logger.error(f"{error_type} | {locale_id} | {context} | {details[:200]}")

    def _print_statistics(self):
        """Print pipeline statistics."""
        print("\n" + "=" * 80)
        print("PIPELINE STATISTICS")
        print("=" * 80)

        print(f"\n📊 Overall:")
        print(f"  Queries: {self.stats['queries_succeeded']}/{self.stats['queries_attempted']} successful")
        print(f"  Downloads: {self.stats['downloads_succeeded']}/{self.stats['downloads_attempted']} successful")
        print(f"  Clips created: {self.stats['clips_created']}")

        # Error summary
        total_errors = sum(len(errors) for errors in self.errors.values())
        if total_errors > 0:
            print(f"\n⚠ Errors: {total_errors} total")
            for error_type, error_list in self.errors.items():
                if error_list:
                    print(f"  {error_type}: {len(error_list)}")

        # Disk usage
        try:
            import shutil
            stat = shutil.disk_usage(self.config.CLIPS_DIR)
            used_gb = (stat.total - stat.free) / (1024**3)
            print(f"\n💾 Disk Usage:")
            print(f"  Clips directory size: ~{used_gb:.2f}GB")
        except:
            pass

        print("=" * 80)

    def run(self, locale_ids: Optional[List[str]] = None):
        """Run discovery pipeline for specified locales."""

        # ... existing run logic ...

        # At the end:
        self._save_all_reports()
        self._print_statistics()

        # Save error log
        if any(self.errors.values()):
            error_log = self.config.LOG_DIR / "errors_summary.json"
            with open(error_log, 'w') as f:
                json.dump(self.errors, f, indent=2)
            print(f"\n⚠ Errors logged to: {error_log}")

        print("\n" + "=" * 80)
        print("✅ DISCOVERY PIPELINE COMPLETE")
        print("=" * 80)
```

**Usage in download method:**
```python
# In _download_and_clip() when download fails:
if result.returncode != 0:
    error = result.stderr.strip()
    self._log_error('download_failed', locale.locale_id, metadata['url'], error)
    self.stats['downloads_attempted'] += 1
    # ... rest of error handling

# When successful:
self.stats['downloads_succeeded'] += 1
self.stats['clips_created'] += 1
```

---

## Fix 6: Query Seeds File Validation

**Problem:** Missing query seeds file causes silent failure (Scenario 3)

**Location:** Replace `_load_query_seeds()` method

```python
def _load_query_seeds(self) -> Dict[str, Dict[str, List[str]]]:
    """Load query seeds with validation."""

    if not self.config.QUERY_SEEDS_FILE.exists():
        print("\n" + "=" * 80)
        print("❌ ERROR: Query seeds file not found")
        print("=" * 80)
        print(f"Expected: {self.config.QUERY_SEEDS_FILE}")
        print()
        print("Action required:")
        print("  1. Generate queries: python3 query_generator.py")
        print("  2. Or use test queries: python3 query_generator.py --test")
        print()
        print("Example:")
        print("  python3 query_generator.py --output query_seeds_v7.json")
        print("=" * 80)
        raise FileNotFoundError(f"Missing required file: {self.config.QUERY_SEEDS_FILE}")

    try:
        with open(self.config.QUERY_SEEDS_FILE, 'r', encoding='utf-8') as f:
            queries = json.load(f)

        # Validate structure
        if not isinstance(queries, dict):
            raise ValueError("Query seeds must be a dictionary")

        # Validate at least some locales have queries
        valid_locales = 0
        for locale_id, locale_queries in queries.items():
            if isinstance(locale_queries, dict) and any(locale_queries.values()):
                valid_locales += 1

        if valid_locales == 0:
            raise ValueError("No valid queries found in file")

        print(f"✓ Loaded queries for {valid_locales} locales from {self.config.QUERY_SEEDS_FILE.name}")
        return queries

    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON in query seeds file: {e}")
        raise

    except Exception as e:
        print(f"❌ ERROR: Failed to load query seeds: {e}")
        raise
```

---

## Fix 7: Graceful Shutdown on Ctrl+C

**Problem:** Ctrl+C leaves temp files, doesn't save state (Multiple scenarios)

**Location:** Add signal handling in `main()`

```python
import signal
import atexit

class DiscoveryPipeline:
    """Main discovery and collection pipeline for V6."""

    def __init__(self, config: Config):
        # ... existing init ...

        # Track temp files for cleanup
        self.pending_cleanup = []

        # Register cleanup handler
        atexit.register(self._emergency_cleanup)
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle Ctrl+C gracefully."""
        print("\n\n" + "=" * 80)
        print("⚠ SHUTDOWN SIGNAL RECEIVED")
        print("=" * 80)
        print("Cleaning up and saving state...")

        # Save current state
        try:
            self.state._save()
            print("✓ State saved")
        except Exception as e:
            print(f"✗ Could not save state: {e}")

        # Cleanup temp files
        self._emergency_cleanup()

        print("=" * 80)
        print("Pipeline stopped. Progress saved.")
        print("Resume with: python3 CELL_4_DISCOVERY.py")
        print("=" * 80)

        exit(130)  # Standard exit code for SIGINT

    def _emergency_cleanup(self):
        """Cleanup temp files on exit."""
        if not self.pending_cleanup:
            return

        print(f"Cleaning up {len(self.pending_cleanup)} temp files...")

        cleaned = 0
        for temp_file in self.pending_cleanup:
            try:
                if temp_file.exists():
                    temp_file.unlink()
                    cleaned += 1
            except Exception as e:
                print(f"  ⚠ Could not delete {temp_file.name}: {e}")

        if cleaned > 0:
            print(f"✓ Cleaned up {cleaned} temp files")

        self.pending_cleanup.clear()
```

---

## Fix 8: Memory Management for 77 Locales

**Problem:** Memory accumulation processing many locales (Scenario 12)

**Location:** Modify `_process_locale()` method

```python
def _process_locale(self, locale: LocaleConfig):
    """Process a single locale with memory management."""

    # ... existing processing logic ...

    # Save and clear data after each locale (free memory)
    if locale.locale_id in self.discovery_data:
        self._save_locale_report(locale.locale_id)

        # Clear from memory
        self.discovery_data[locale.locale_id] = []
        self.manifest_data[locale.locale_id] = []

        # Force garbage collection for large batches
        import gc
        gc.collect()

    # Summary
    clips_collected = self.state.get_clips_count(locale.locale_id) - current_clips
    print(f"\n📊 Locale Summary:")
    print(f"  Clipped: {clips_collected} new clips")
    print(f"  Total clips: {self.state.get_clips_count(locale.locale_id)}/{self.config.TARGET_CLIPS_PER_LOCALE}")
```

---

## Fix 9: Resume Progress Reporting

**Problem:** No visibility into resume state (Scenario 8)

**Location:** Add to `run()` method

```python
def run(self, locale_ids: Optional[List[str]] = None):
    """Run discovery pipeline for specified locales."""

    # ... determine locales ...

    # Check resume state
    completed_locales = []
    partial_locales = []

    for locale in locales:
        clips_count = self.state.get_clips_count(locale.locale_id)

        if clips_count >= self.config.TARGET_CLIPS_PER_LOCALE:
            completed_locales.append(locale)
        elif clips_count > 0:
            partial_locales.append((locale, clips_count))

    # Print resume info
    if completed_locales or partial_locales:
        print("\n" + "=" * 80)
        print("📊 RESUME INFORMATION")
        print("=" * 80)

        if completed_locales:
            print(f"\n✓ Completed locales: {len(completed_locales)}/{len(locales)}")
            for locale in completed_locales[:5]:
                print(f"  • {locale.display_name}")
            if len(completed_locales) > 5:
                print(f"  ... and {len(completed_locales) - 5} more")

        if partial_locales:
            print(f"\n⏳ In progress:")
            for locale, count in partial_locales[:10]:
                print(f"  • {locale.display_name}: {count}/{self.config.TARGET_CLIPS_PER_LOCALE} clips")

        remaining = len(locales) - len(completed_locales)
        total_clips = sum(self.state.get_clips_count(l.locale_id) for l in locales)

        print(f"\n📈 Overall Progress:")
        print(f"  Locales remaining: {remaining}/{len(locales)}")
        print(f"  Total clips collected: {total_clips}")

        print("=" * 80)
        print()

    # ... rest of run logic ...
```

---

## Fix 10: Comprehensive Error Messages

**Location:** Replace subprocess calls with better error handling

```python
def _run_subprocess_safe(
    self,
    cmd: List[str],
    timeout: int,
    context: str
) -> Tuple[bool, str]:
    """Run subprocess with comprehensive error handling.

    Returns:
        (success: bool, error_message: str)
    """

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        if result.returncode == 0:
            return (True, "")

        # Parse common error patterns
        error = result.stderr.strip()

        if 'not found' in error or 'No such file' in error:
            return (False, f"Command not found: {cmd[0]}")

        if 'Permission denied' in error:
            return (False, f"Permission denied: {error[:100]}")

        if 'No space left' in error:
            return (False, "Disk full")

        if 'Private video' in error or 'not available' in error:
            return (False, "Video unavailable (private/deleted/geo-blocked)")

        if 'age' in error.lower():
            return (False, "Age-restricted content")

        return (False, error[:200])

    except subprocess.TimeoutExpired:
        return (False, f"Timeout after {timeout}s")

    except FileNotFoundError:
        return (False, f"Command not found: {cmd[0]}")

    except Exception as e:
        return (False, str(e))
```

**Usage:**
```python
# In _download_and_clip():
success, error = self._run_subprocess_safe(
    download_cmd,
    timeout=120,
    context=f"download {metadata['url']}"
)

if not success:
    print(f"    ✗ Download failed: {error}")

    # Don't retry certain errors
    if any(x in error for x in ['unavailable', 'age-restricted', 'not found']):
        self.state.mark_seen(locale.locale_id, metadata['url'])

    self._log_error('download_failed', locale.locale_id, metadata['url'], error)
    return False
```

---

## Integration Checklist

To integrate all fixes:

1. **Add DependencyChecker class** before DiscoveryPipeline
2. **Replace StateManager._load() and _save()** with atomic versions
3. **Replace _download_and_clip()** with robust version
4. **Add _request_with_retry()** method to DiscoveryPipeline
5. **Add logging setup** to __init__()
6. **Replace _load_query_seeds()** with validating version
7. **Add signal handlers** and cleanup in __init__()
8. **Modify _process_locale()** to clear memory
9. **Add resume info** to run() method
10. **Add _run_subprocess_safe()** helper method

**Test after integration:**
```bash
# 1. Test missing dependencies
docker run --rm python:3.11 bash -c "python3 CELL_4_DISCOVERY.py"

# 2. Test invalid API key
QWEN_API_KEY=invalid python3 CELL_4_DISCOVERY.py

# 3. Test Ctrl+C handling
python3 CELL_4_DISCOVERY.py
# Press Ctrl+C after 10 seconds
# Check state file is valid JSON
cat cache/seen_urls.json | python3 -m json.tool

# 4. Test resume
python3 CELL_4_DISCOVERY.py
# Ctrl+C after 1 locale
python3 CELL_4_DISCOVERY.py
# Should show resume info

# 5. Test disk space check
# (Requires VM with limited space)
```

---

**End of Implementation Guide**

These fixes address the 10 most critical failure scenarios and will significantly improve pipeline robustness.
