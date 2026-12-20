---
name: sfx-skill
description: Analyze video and add synchronized sound effects using a local audio library and FFmpeg.
---
# Universal SFX skill
Inspect the video using the host agent's vision tools or extracted frames. Identify visible actions, cuts and motion with timestamps. Choose matching licensed local audio or generate the included synthetic demo effects. Write a JSON array of cues containing time (seconds), file (relative to library), gain_db (default -18), and optional duration (seconds). Never invent events or claim to have inspected unavailable video. Use restrained effects, preserve dialogue and do not add music unless requested. Run the mixer as described in README.md. Review the result and adjust cues. Report missing assets and limitations. If vision or shell access is unavailable, ask for a timeline or provide commands rather than claiming a rendered result.

## Built-in analysis
Run `python scripts/auto.py input.mp4 --plan-only` to obtain a local motion/cut timeline. Review and refine it using host vision when available. Optional `--mode vision` uses the explicitly configured external vision endpoint; ask permission before sending frames. For fully local rendering omit `--plan-only`. Do not claim semantic understanding from optical flow alone.

Use assets/sfx_library/manifest.json to find imported sounds by relative path and category. Wyzowl original selection and sync metadata is in assets/sfx_library/licenses/wyzowl/sounds.json. Prefer suitable imported sounds over demos.

## 1,000 imported SFX update
1,000 SHA-256-distinct imported WAV/OGG files plus four demo sounds. Includes 161 Owlish and 178 selected 800 Game Sound Effects files. Game pack bundled CC0 declaration and source IDs retained; upstream licenses not independently rechecked. Exact file hash deduplication is not acoustic deduplication. Food-specific coverage and listening review remain incomplete. Local mode detects cuts/motion; semantic selection requires configured vision mode.

## Advanced visual mode
Use `python scripts/auto.py input.mp4 --mode advanced --report visual-report.json --timeline cues.json --plan-only`. Inspect event evidence and refine cues using host vision before rendering. Local geometric candidates include hard cuts, flashes, fades, pans, zooms, rotations and foreground motion. Do not infer specific objects or actions from these estimates. Use a new output path for each run.

## V2 Phase 1 (experimental)
Use `python scripts/auto.py input.mp4 --mode intelligent --timeline v2-cues.json --report v2-report.json --plan-only` for metadata-ranked selection, intensity-aware gain, repetition penalties and sparse cues. Review before rendering. This is not semantic vision or perceptual audio analysis. Existing advanced mode remains available for comparison. Use distinct new output paths.
