---
name: sfx-skill
description: Plan, synchronize and render sound effects for video edits, reels, motion graphics, cuts, transitions and visible actions using local FFmpeg and SFX-skill. Use when asked to add or review video sound effects.
---
# Video sound effects
Work from the SFX-skill repository root. If scripts/auto.py and assets/sfx_library are absent, ask for the repository location and a licensed library. Read root SKILL.md and THIRD_PARTY_LICENSES.md before proceeding.
1. Confirm input video exists, Python 3.10+, ffmpeg and ffprobe are available. Ask before installing dependencies or downloading models.
2. Use python scripts/auto.py INPUT --mode intelligent --library assets/sfx_library --timeline cues.json --report review.json --plan-only (use fresh paths). For semantic recognition follow root SKILL.md; do not send frames to an external endpoint without explicit permission.
3. Inspect actual frames where available and review timestamps, cue paths, gains and evidence. Do not claim visual or audio inspection without tools. Exclude pending Owlish and Game800 assets from final cues unless their rights have been established; consult the licence report. Preserve dialogue, avoid music unless requested, and avoid excessive effects.
4. Render with python scripts/mix.py INPUT cues.json --library assets/sfx_library --output edited.mp4 --stem effects.wav using distinct new paths. Never overwrite input.
5. Check output with ffprobe, listen if possible, report files, cue count and limitations. If shell or video access is missing, provide a plan instead of claiming completion.
