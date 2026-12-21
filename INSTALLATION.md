# Installation

Requires Python 3.10+ and FFmpeg/ffprobe on PATH. Clone the repository and enter its root. Check python --version, ffmpeg -version and ffprobe -version.

Manual mixing uses the standard library and FFmpeg. For local geometric analysis run:

    python -m pip install -r requirements.txt

For offline semantic recognition after initial model download:

    python -m pip install -r requirements-local.txt
    python scripts/local_vision.py --setup

See README for model cache, Docker and optional external vision settings. Review THIRD_PARTY_LICENSES.md before redistributing assets. Use your own licensed library where appropriate.
