# Universal AI SFX Skill — V3.0

From a checkout with Python and FFmpeg installed, run `python install.py` and [activate .venv](INSTALLATION.md). Run `sfx-skill edit input.mp4 --style auto` from the repository root. See [the unified workflow](UNIFIED_EDIT.md) for model setup, review and recovery.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Local-first sound-effect planning and FFmpeg mixing for video editors and AI agents. The original software and documentation are MIT licensed; imported assets retain their upstream terms. See [third-party licence audit](THIRD_PARTY_LICENSES.md).

**Documentation:** [Installation](INSTALLATION.md) · [Usage](USAGE.md) · [Agent instructions](SKILL.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

The repository contains 1,010 audio paths: 1,000 imported base sounds, six supplemental excerpts and four synthetic demos. Some upstream licence checks remain pending; consult the audit before redistribution.
Portable agent instructions plus a local FFmpeg mixer. Requires Python 3.10+ and FFmpeg/ffprobe on PATH. No Python packages or paid API needed for mixing.

## Dialogue-aware motion graphics mix

For short, constant-frame-rate map animations and infographics, run the following from the repository root with FFmpeg and ffprobe on PATH.

```sh
python -m pip install -r requirements.txt
python scripts/pro.py input.mp4 --out pro-edit
```

Use the original video before effects and a fresh output directory. The command writes final.mp4, a stereo effects.wav stem, timeline.json and analysis.json. For a combined workflow, first run auto.py with --mode semantic --plan-only, then supply its timeline with --base timeline.json. The graphics pass replaces card guesses and prioritizes graphics near coincident cues. It rebalances retained assets. Its timeline records effect start times, anchor frames and average ducking. Use the rendered stem to preserve dynamic gain and panning.

The graphics pass looks for bright text bands, changing glyphs alongside a stable suffix, and motion peaks. It estimates counter activity without reading numeric values. Review ticks, reveals and quick camera movement for false positives. A rotating sound pool, directional sweeps and light impact layers follow these candidates. WebRTC VAD lowers effects by up to 5 dB during likely speech. Music may trigger it. FFmpeg targets -14 LUFS and -1.8 dBTP before AAC encoding. Clips shorter than three seconds or without active effects use a limiter alone. Check the encoded file before delivery. Frame timing is approximate for variable frame rate. Processing holds the effects stem in memory.

## Phase 2 local recognition

Install Python 3.10+ and FFmpeg with ffprobe. From the repository root, run these setup commands once with internet access.

```sh
python -m pip install -r requirements-local.txt
python scripts/local_vision.py --setup
```

The setup verifies SHA-256 digests for the [quantized CLIP ViT-B/32 files](https://huggingface.co/Xenova/clip-vit-base-patch32) and tokenizer (about 156 MB). Set SFX_MODEL_DIR to override the cache at ~/.cache/sfx-clip. Inference uses ONNX Runtime on CPU and requires no API key. Video frames stay on the machine. Use fresh output paths.

```sh
python scripts/auto.py input.mp4 --mode semantic --report review.json --timeline cues.json --plan-only
python scripts/mix.py input.mp4 cues.json --output edited.mp4 --stem effects.wav
```

Inspect review.json before rendering. Local mode compares centre crops at about two frames per second to scene descriptions. A pair of confident frames and motion evidence can trigger a cue for pouring water, tap water, splashing, fire, frying, chopping, biting or graphic reveals. Scores are relative to the prompt set. Cropped objects, quick actions and graphics can be missed. Camera movement can trigger false positives. This is scene classification without bounding boxes. Use host observations for precise timing. Keep the existing advanced or intelligent mode for geometry alone.

Six supplemental [CC0](https://creativecommons.org/publicdomain/zero/1.0/) Freesound recordings are indexed in [sounds.json](assets/sfx_library/phase2/sounds.json) for semantic mode. The index includes creator credits, original URLs, excerpt start times and hashes. These mono OGG excerpts were trimmed, faded and level-adjusted from HQ MP3 previews. The model weights are downloaded separately.

## Setup
Clone or extract the repository. Run `python scripts/generate_demo.py` to generate four original synthetic demo sounds (whoosh, impact, pop, riser). Add your own licensed realistic sounds to assets/sfx_library.

## Use with agents
Give the host agent SKILL.md and access to the repository and video. Ask: “Analyze this video and add synchronized cinematic SFX. Preserve dialogue. No music.” The agent must have vision and shell access to complete the workflow. Claude Code, Codex, Gemini CLI and Cursor may use different skill installation conventions; this package does not install native integrations automatically.

## Manual rendering
Create a cue list like examples/cues.json, using actual timestamps. From the repository root run:

```sh
python scripts/mix.py input.mp4 examples/cues.json --output output.mp4 --stem sfx.wav
```

Use fresh output names. The video stream is copied without re-encoding; its codec must be compatible with the output container. The first original audio stream is mixed with SFX and encoded as AAC. A separate stereo 48 kHz 24-bit WAV stem is exported. Review levels and sync before publishing. No automatic dialogue isolation or ducking. Millisecond cue placement; not guaranteed frame-accurate detection. Example timestamps are illustrative. Semantic analysis can use the optional downloaded local model, host observations or an external vision endpoint. No model weights, MCP server or realistic sound generation API are bundled.

## Docker / GitHub Packages
Upload the complete project, including `.github/workflows/publish.yml`, to main. The workflow builds, smoke-tests and publishes to GHCR using the built-in GITHUB_TOKEN. Check Actions for results. Set package visibility to Public in package settings if anonymous pulls are desired.

```sh
docker pull ghcr.io/kashyaprishabh2004-source/sfx-skill:latest
docker run --rm -v "$(pwd):/work" ghcr.io/kashyaprishabh2004-source/sfx-skill:latest /work/input.mp4 /work/cues.json --output /work/output.mp4 --stem /work/sfx.wav
```
Use `--library /work/my-sounds` for a custom licensed library. The container mixes cues; video analysis still requires an external agent. For local builds use `docker build -t sfx-skill .` and substitute `sfx-skill` for the image name.

## V2.0 automatic visual analysis
Install dependencies: `pip install -r requirements.txt`. Run:

```sh
python scripts/auto.py input.mp4 --output output.mp4 --stem sfx.wav --timeline timeline.json
```
Local mode uses frame differences and optical flow to estimate cuts and motion onsets. It cannot identify food, fire, footsteps, camera movement types or semantic actions reliably. Use `--sensitivity 0.5` for fewer detections, up to `2` for more. Use `--plan-only` to inspect and edit the JSON before mixing. Static videos may produce no cues.

Optional semantic mode: set `SFX_VISION_URL` to your trusted HTTPS OpenAI-compatible chat completions endpoint, `SFX_VISION_MODEL` to a vision-capable model supporting JSON output, and `SFX_VISION_API_KEY` to your key. Run the same command with `--mode vision`. This sends up to 24 sampled video frames to the configured provider; obtain permission for sensitive videos. API charges may apply. No key is bundled. This integration requires provider-specific testing and sampled frames can miss brief events. Only existing library sounds can be selected. Add licensed realistic effects for better results.

Docker automatic mode:
```sh
docker run --rm -v "$(pwd):/work" ghcr.io/kashyaprishabh2004-source/sfx-skill:latest auto /work/input.mp4 --output /work/output.mp4 --stem /work/sfx.wav --timeline /work/timeline.json
```
For optional vision mode pass the three environment variables with Docker `-e` flags. Never commit API keys. Original audio is mixed, not isolated; review dialogue levels. Local detection and mixing are not guaranteed frame-accurate.

## Library acquisition update
See LIBRARY_PLAN.md and assets/sfx_library/sources.json. Historical acquisition plan; imported audio is now bundled as described below.

## Integrated CC0 library
Historical milestone: 661 unique imported audio files (exact file hash), plus four synthetic demo sounds. See assets/sfx_library/manifest.json and licenses/ for provenance and original publisher metadata. Local mode selects imported whoosh/impact sounds when available; vision mode accepts nested paths. No subjective listening review performed. Target 1000 imported sounds; remaining 339.

## 1,000 imported SFX update
1,000 SHA-256-distinct imported WAV/OGG files plus four demo sounds. Includes 161 Owlish and 178 selected 800 Game Sound Effects files. Game pack bundled CC0 declaration and source IDs retained; upstream licenses not independently rechecked. Exact file hash deduplication is not acoustic deduplication. Food-specific coverage and listening review remain incomplete. Local mode detects cuts/motion; semantic selection requires configured vision mode.

## Advanced local visual analysis
Default auto mode now uses aspect-preserving sampled frames, histogram/pixel cut detection, forward-backward checked feature tracking and robust affine motion estimation. Candidate events: hard cut, flash, fade, pan, zoom, rotation, foreground motion. Selects matching imported categories with duration and peak filtering and avoids repeating sounds where possible.

```bash
python scripts/auto.py input.mp4 --mode advanced --report visual-report.json --timeline cues.json --plan-only
python scripts/auto.py input.mp4 --mode advanced --report render-report.json --timeline render-cues.json --output edited.mp4 --stem effects.wav
python tests/test_advanced.py
```

Report includes sampled timestamps, event evidence and limitations. This is heuristic geometry, not semantic recognition of food, objects, gestures, logos or specific actions. Timing is approximate for variable frame rate. External vision mode remains optional and requires credentials and permission; it has not been live tested. Legacy mode remains `--mode local`. Synthetic cut regression test included; real-world accuracy and other event types need validation.

## Installable Python package

See [package installation and CLI guide](PACKAGE.md). Install from the repository with `python -m pip install .` or `python -m pip install ".[semantic]"`. Use `sfx-skill --help`. Audio is not bundled in the Python distribution; provide `--library` or `SFX_LIBRARY`. PyPI publication is not yet performed.

## Codex and Claude Code

Repository-local agent skills are available. See [agent integration guide](AGENT_INTEGRATION.md) for setup, invocation and limitations.


