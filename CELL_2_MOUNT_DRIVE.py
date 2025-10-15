"""
CELL 2: Mount Google Drive (Colab Only)
V6 Audio Collection Pipeline
"""

import os
from pathlib import Path

def mount_drive():
    """Mount Google Drive and setup directory structure."""

    print("=" * 80)
    print("CELL 2: MOUNTING GOOGLE DRIVE")
    print("=" * 80)
    print()

    # Check if running in Colab
    try:
        import google.colab
        IN_COLAB = True
    except ImportError:
        IN_COLAB = False

    if IN_COLAB:
        print("📁 Detected Google Colab environment")
        print("📁 Mounting Google Drive...")

        try:
            from google.colab import drive
            drive.mount('/content/drive')
            print("  ✓ Google Drive mounted at /content/drive")

            # Setup base directory
            drive_base = Path("/content/drive/MyDrive/v6_audio_collection")
            print(f"\n📂 Creating directory structure at: {drive_base}")

        except Exception as e:
            print(f"  ✗ Failed to mount Google Drive: {e}")
            print("  → Please manually mount using: from google.colab import drive; drive.mount('/content/drive')")
            return

    else:
        print("💻 Not in Colab - using local directory")
        drive_base = Path.cwd() / "out"
        print(f"📂 Output directory: {drive_base}")

    # Create directory structure
    directories = {
        "base": drive_base,
        "clips": drive_base / "clips",
        "manifests": drive_base / "manifests",
        "cache": drive_base / "cache",
        "logs": drive_base / "logs",
        "metadata": drive_base / "metadata",
    }

    print()
    for name, path in directories.items():
        path.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {name}: {path}")

    # Set environment variable for other cells
    os.environ['OUTPUT_BASE'] = str(drive_base)

    print()
    print("=" * 80)
    print("✅ DRIVE SETUP COMPLETE")
    print("=" * 80)
    print(f"\n📍 Output base directory: {drive_base}")
    print(f"📍 Environment variable OUTPUT_BASE set to: {os.environ['OUTPUT_BASE']}")
    print()
    print("Next step: Run CELL_3_CONFIG.py to configure your collection")
    print("=" * 80)

if __name__ == "__main__":
    mount_drive()
