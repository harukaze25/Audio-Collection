"""
CELL 1: Install Dependencies
V6 Audio Collection Pipeline - 77 Locales (51 Accented English + 26 Native Languages)
"""

import subprocess
import sys

def install_packages():
    """Install all required packages for V6 pipeline."""

    print("=" * 80)
    print("CELL 1: INSTALLING DEPENDENCIES FOR V6 AUDIO PIPELINE")
    print("=" * 80)
    print()

    packages = [
        "yt-dlp>=2024.1.0",              # YouTube download + metadata
        "openai>=1.0.0",                 # Qwen LLM API client
        "feedparser>=6.0.10",            # RSS feed parsing
        "requests>=2.31.0",              # HTTP requests
        "beautifulsoup4>=4.12.0",        # HTML parsing
        "lxml>=4.9.0",                   # Fast XML parser
        "tqdm>=4.66.0",                  # Progress bars
        "pandas>=1.5.0",                 # Data processing
        "gspread>=5.12.0",               # Google Sheets (optional)
        "google-auth>=2.23.0",           # Google auth (optional)
    ]

    print("📦 Installing Python packages...")
    print()

    for i, package in enumerate(packages, 1):
        print(f"[{i}/{len(packages)}] Installing {package}...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "-q", package],
                stdout=subprocess.DEVNULL
            )
            print(f"  ✓ {package} installed")
        except subprocess.CalledProcessError as e:
            print(f"  ✗ Failed to install {package}: {e}")
            print(f"  → Try manually: pip install {package}")

    print()
    print("=" * 80)
    print("✅ DEPENDENCY INSTALLATION COMPLETE")
    print("=" * 80)
    print()
    print("⚠️  IMPORTANT: Ensure ffmpeg is installed on your system!")
    print("   - Colab: Already installed")
    print("   - macOS: brew install ffmpeg")
    print("   - Linux: apt-get install ffmpeg")
    print()
    print("Next step: Run CELL_2_MOUNT_DRIVE.py (if using Colab)")
    print("=" * 80)

if __name__ == "__main__":
    install_packages()
