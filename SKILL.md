---
name: sfx-skill
description: Analyze video and add synchronized sound effects using a local audio library and FFmpeg.
---
# Universal SFX skill
Inspect the video using the host agent's vision tools or extracted frames. Identify visible actions, cuts and motion with timestamps. Choose matching licensed local audio or generate the included synthetic demo effects. Write a JSON array of cues containing time (seconds), file (relative to library), gain_db (default -18), and optional duration (seconds). Never invent events or claim to have inspected unavailable video. Use restrained effects, preserve dialogue and do not add music unless requested. Run the mixer as described in README.md. Review the result and adjust cues. Report missing assets and limitations. If vision or shell access is unavailable, ask for a timeline or provide commands rather than claiming a rendered result.

## Dialogue-aware motion graphics mix

For short, constant-frame-rate map animations and infographics, run the following from the repository root with FFmpeg and ffprobe on PATH.

```sh
python -m pip install -r requirements.txt
python scripts/pro.py input.mp4 --out pro-edit
```

Use the original video before effects and a fresh output directory. The command writes final.mp4, a stereo effects.wav stem, timeline.json and analysis.json. For a combined workflow, first run auto.py with --mode semantic --plan-only, then supply its timeline with --base timeline.json. The graphics pass replaces card guesses and prioritizes graphics near coincident cues. It rebalances retained assets. Its timeline records effect start times, anchor frames and average ducking. Use the rendered stem to preserve dynamic gain and panning.

The graphics pass looks for bright text bands, changing glyphs alongside a stable suffix, and motion peaks. It estimates counter activity without reading numeric values. Review ticks, reveals and quick camera movement for false positives. A rotating sound pool, directional sweeps and light impact layers follow these candidates. WebRTC VAD lowers effects by up to 5 dB during likely speech. Music may trigger it. FFmpeg targets -14 LUFS and -1.8 dBTP before AAC encoding. Clips shorter than three seconds or without active effects use a limiter alone. Check the encoded file before delivery. Frame timing is approximate for variable frame rate. Processing holds the effects stem in memory.

## Built-in analysis
Run `python scripts/auto.py input.mp4 --plan-only` to obtain a local motion/cut timeline. Review and refine it using host vision when available. Optional `--mode vision` uses the explicitly configured external vision endpoint; ask permission before sending frames. For fully local rendering omit `--plan-only`. Do not claim semantic understanding from optical flow alone.

Use assets/sfx_library/manifest.json to find imported sounds by relative path and category. Wyzowl original selection and sync metadata is in assets/sfx_library/licenses/wyzowl/sounds.json. Prefer suitable imported sounds over demos.

## 1,000 imported SFX update
1,000 SHA-256-distinct imported WAV/OGG files plus four demo sounds. Includes 161 Owlish and 178 selected 800 Game Sound Effects files. Game pack bundled CC0 declaration and source IDs retained; upstream licenses not independently rechecked. Exact file hash deduplication is not acoustic deduplication. Food-specific coverage and listening review remain incomplete. Local mode detects cuts/motion; semantic selection supports offline CLIP, host observations or an explicitly configured endpoint.

## Advanced visual mode
Use `python scripts/auto.py input.mp4 --mode advanced --report visual-report.json --timeline cues.json --plan-only`. Inspect event evidence and refine cues using host vision before rendering. Local geometric candidates include hard cuts, flashes, fades, pans, zooms, rotations and foreground motion. Do not infer specific objects or actions from these estimates. Use a new output path for each run.

## V2 Phase 1 (experimental)
Use `python scripts/auto.py input.mp4 --mode intelligent --timeline v2-cues.json --report v2-report.json --plan-only` for metadata-ranked selection, intensity-aware gain, repetition penalties and sparse cues. Review before rendering. This is not semantic vision or perceptual audio analysis. Existing advanced mode remains available for comparison. Use distinct new output paths.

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

## Phase 2 host and endpoint modes

Use host vision to inspect consecutive frames. Record the first visible action in seconds and include evidence. Keep static objects silent. Save observations.json in this format, replacing the example with actual observations.

```json
{"observations":[{"time":1.25,"object":"water","action":"splash","confidence":0.9,"evidence":"Droplets scatter as the object hits the surface"}]}
```

Run `python scripts/auto.py input.mp4 --mode semantic --observations observations.json --report review.json --timeline timeline.json --plan-only`. This path stays local. To render after review use `python scripts/mix.py input.mp4 timeline.json --output result.mp4 --stem effects.wav` with the same library.

For external recognition only with permission to share frames, replace `--observations observations.json` with `--send-frames`. Configure SFX_VISION_URL (trusted HTTPS chat completions endpoint), SFX_VISION_API_KEY and SFX_VISION_MODEL (multimodal with JSON output). Up to 120 JPEGs per clip in batches of 12 are sent, at most two frames per second. Short events may be missed. No model weights are bundled.

Actions include card_reveal, water_pour, tap_running, splash, fire_burning, food_frying, food_chop, food_bite, glass_clink, footstep, door_close and none. Review confidence below 0.75 and missing_sound entries. Sound matching requires suitable filenames and manifest metadata. Motion cues remain active. A matched action takes priority within 350 ms. Verify the timing and sound by ear before publishing.

## Optional neural speech detection and number recognition

Use the original video before SFX. Run these commands from the repository root with Python 3.10+, FFmpeg and ffprobe. The setup needs internet access once. It downloads the Silero VAD and RapidOCR wheels via pip, extracts only the two ONNX models and checks their SHA-256 digests. Inference runs locally on CPU. Models are cached under ~/.cache/sfx-perception.

```sh
python -m pip install -r requirements.txt "onnxruntime>=1.18,<2"
python scripts/perception.py --setup
python scripts/pro.py input.mp4 --intelligence --out voice-ocr
```

Choose a fresh output directory each time. Without --intelligence the standard graphics pass still uses WebRTC and glyph changes. With the option, Silero speech probability controls up to 5 dB of effects ducking. It does not isolate vocals or remove background music. Music and singing may affect the detector.

The optional pass reads bright numeric overlays roughly ten times per second with the PP-OCRv4 recognizer from RapidOCR. It replaces heuristic counter guesses with groups of at least three different ascending or descending readings. Review the frame numbers in analysis.json, especially decimals, obscured text and fast transitions. Each group contributes at most three ticks. OCR timing is approximate. No user media is sent to an endpoint.

Model sources are [Silero VAD](https://pypi.org/project/silero-vad/6.3/) and [RapidOCR ONNX Runtime](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/).

## Unified edit

For a complete edit use `python scripts/cli.py edit input.mp4 --style auto --out sfx-edit`. Read UNIFIED_EDIT.md for optional models, library location, recovery and reference comparison. Use --model with a local CTranslate2 Whisper directory when available. Report skipped features, silence and retake proposals, and any QC warnings. Apply only reviewed trims. Never commit private outputs.
