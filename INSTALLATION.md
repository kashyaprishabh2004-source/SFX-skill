# Install from a checkout

Install Python 3.10+ (3.12 recommended) and both FFmpeg and ffprobe on PATH. Download and extract the repository, open a terminal in the folder containing install.py and run:

    python install.py

On macOS or Linux use python3 if required. The installer creates or reuses .venv, downloads Python dependencies from your configured package index and checks the base audio files against manifest.json. It leaves system packages alone. No administrator access, media upload or AI model download is requested by the script.

Activate the environment in each new terminal:

- Windows CMD: `.venv\Scripts\activate.bat`
- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Then run from the checkout:

    sfx-skill doctor --verify
    sfx-skill edit input.mp4 --style auto

Replace input.mp4 with your own video. Quote paths containing spaces. See [model setup and review](UNIFIED_EDIT.md). Doctor checks imports and tools. Hashes verify file contents against the base manifest only. They do not establish redistribution rights, model availability or audio quality. Check [licences](THIRD_PARTY_LICENSES.md).

If a check fails, fix the listed dependency or restore missing files and rerun the installer. For a custom library set SFX_LIBRARY before setup. Custom manifests without SHA-256 values can use the manual install below with `sfx-skill doctor` without --verify.

## Manual setup

    python -m pip install ".[edit]"

Manual mixing uses the standard library and FFmpeg. For local geometric analysis run:

    python -m pip install -r requirements.txt

For offline semantic recognition after initial model download:

    python -m pip install -r requirements-local.txt
    python scripts/local_vision.py --setup

See README for model cache, Docker and optional external vision settings. Review THIRD_PARTY_LICENSES.md before redistributing assets. Use your own licensed library where appropriate.
