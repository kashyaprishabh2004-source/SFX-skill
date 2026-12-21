# SFX Skill Python package

Install with `python -m pip install ".[edit]"` from a checkout. Run `sfx-skill edit input.mp4 --style auto` from the repository root. See [the unified workflow](UNIFIED_EDIT.md) for model setup, review and recovery.

Install from a local clone with Python 3.10+ and FFmpeg/ffprobe on PATH:

    python -m pip install .
    sfx-skill --version
    sfx-skill --help

For automatic video analysis install `python -m pip install ".[vision]"`.
For local semantic recognition install `python -m pip install ".[semantic]"` and run `sfx-skill setup-model` once with internet access.

    sfx-skill auto input.mp4 --library /path/to/licensed/library --plan-only --timeline cues.json
    sfx-skill mix input.mp4 cues.json --library /path/to/licensed/library --output edited.mp4 --stem effects.wav

The library must have the appropriate audio files and manifest metadata for the selected mode. Set SFX_LIBRARY instead of passing --library if preferred. The package contains software only; third-party sounds and model weights are not included. Review cue timing and audio levels. External vision requires explicit permission and configuration as described in README.md. No PyPI publication is claimed.

Build distributions with `python -m pip install build` followed by `python -m build`. See LICENSE and THIRD_PARTY_LICENSES.md in the source repository.

