# Unified local edit

Use Python 3.10 or newer and FFmpeg with ffprobe on PATH. From a repository checkout, install the edit extra once and run the command on footage before SFX.

```sh
python -m pip install ".[edit]"
sfx-skill edit input.mp4 --style auto --quality professional
```

The equivalent source command is `python scripts/cli.py edit input.mp4`. The container accepts `edit /work/input.mp4 --out /work/sfx-edit` with a writable work mount. The Python wheel omits audio assets. Outside the checkout, set SFX_LIBRARY or pass --library with the folder containing manifest.json. Use a fresh output directory per edit. Keep private recordings, transcripts and reports outside version control.

## What runs

The edit command measures input audio, proposes silence trims, detects motion and graphics, ranks available library sounds, protects dialogue, applies balanced spacing and stereo mixing, and checks the encoded MP4. The selector considers available manifest entries with license metadata, usable file paths, appropriate categories or keywords and technical limits. The additional phase2 index supplies action effects. A license tag is not independent license verification. A quiet shot can receive zero effects. Inspect timeline.json, analysis.json and quality.json. QC warnings are advisory. The WAV contains the effects before final loudness processing.

Installed local CLIP and perception models are detected automatically. Use --vision off to skip CLIP, OCR and neural VAD, or --vision on to require the models. Setup needs internet once. Editing makes no model download requests.

```sh
python scripts/local_vision.py --setup
python scripts/perception.py --setup
sfx-skill edit input.mp4 --model "C:/models/faster-whisper-small" --out sfx-edit-2
```

Supply a separate local CTranslate2 Whisper model directory with --model or SFX_WHISPER_MODEL. Without one, the command uses VAD and skips transcription and retake proposals. With one, word timestamps with confidence at least 0.55 reinforce ducking around words. Retakes and trim plans remain proposals. Review language, numbers, names and quiet words. Models can miss or invent speech.

## Review and recovery

To apply an inspected trim plan, run a new edit with --reviewed-trim sfx-edit/trim-proposal.json --out sfx-edit-trimmed. Verify the source and keep intervals first. Analysis is run on the resulting video so timestamps stay in sync. For an audio-bearing reference comparison, pass --reference reference.mp4. The optional benchmark uses two samples per second and supports up to 1,800 samples per input.

After an interruption repeat the same command with --resume. Use only a trusted output directory with unchanged input, models and library. The input hash, options, scripts and manifest are checked. Completed JSON stages are reused. A failed render starts again. The final MP4 is published last and an existing final is never replaced. To change settings, choose a fresh --out folder.

The float stereo mix uses temporary disk storage (about 23 MB per minute). Decoded source audio, OCR observations and analysis arrays still use RAM proportional to duration. Use short clips and leave room for the stem and video. Frame timing assumes near-constant frame rate.

## Context-aware audio

With local vision enabled, consecutive confident samples with motion can identify glass clinks and glass or wood slides alongside food, fire and water actions. Samples are about half a second apart. Brief contacts can be missed. Review the action evidence in analysis.json and the selected sounds in timeline.json.

Studio uses the observed onset for action cues. Pouring and sliding stop at the last confirmed sample or clip end. Confirmed fire and frying can sustain through the observed interval with 120 ms crossfades. Without an end time the sound plays once. Gentle motion reduces the level by 3 dB and frying or fire by another 4 dB before speech ducking. Camera sweeps use frame change as a speed proxy when ranking short and long sounds. Movement alone cannot establish which object produced a sound. Use the optional subset for a library excluding pending packs across all modes.

## Studio sound design

    sfx-skill edit input.mp4 --space auto --distance-m 2 --out sfx-edit-room

Auto adds short stereo reflections to effects when the last room or outdoor observation within three seconds indicates a room with at least 80% confidence. Use dry or room to override. Reflections stay within each cue. Source audio stays on its original track during effects processing.

Distance defaults to one metre. Doubling it reduces effects by about 6 dB, capped at 24 dB attenuation. This is a manual mix setting. Semantic observations supplied to the planner can override distance_m and specify screen_x from 0 (left) to 1 (right). Sweeps move across the stereo field and their accents land on the destination side. Strong accents can receive a low-frequency layer from the same sound when dialogue is absent. The timeline records placement, reflection mode, distance trim, layering and looping.

Where alternatives match, Studio prefers different files within four seconds and the semantic planner prefers alternatives within eight. A unique match may repeat.

## Visual Intelligence V4 (experimental, opt-in)

    sfx-skill edit input.mp4 --visual-v4 --out sfx-edit-v4

Adds a local OpenCV pass even with --vision off. Use near-constant frame rate footage. visual-v4.json contains zero-based camera intervals and motion tracks. Each point is [frame, normalized x, normalized y, relative size, residual pixels per frame]. visual-sync.json shows the refined events and actions before final selection. Timeline and QC remain the final outputs.

The tracker groups moving features after estimating global zoom and rotation. It can confuse foreground motion with camera motion and loses tracks across occlusion. Camera peaks keep their frame timing instead of shifting to a beat. Only a single nearby moving cluster can refine an existing bite, chop, clink or slide. Cluster position controls pan. Smaller clusters apply up to 2x the configured distance as a relative mix estimate. This does not measure physical depth or identify object classes. Action matching needs local vision models. Inspect results before delivery.

### Optional hand pass (Python 3.12)

Keep MediaPipe in its own environment to avoid competing OpenCV packages. On Windows CMD from the checkout:

    python -m venv .venv-hands
    .venv-hands\\Scripts\\python.exe -m pip install mediapipe==0.10.21 "opencv-contrib-python<4.12"
    .venv-hands\\Scripts\\python.exe scripts/hand_tracks.py input.mp4 hands.json
    sfx-skill edit input.mp4 --hand-tracks hands.json --out sfx-edit-hands

On Linux use .venv-hands/bin/python for the hand commands. Run sfx-skill in your usual edit environment. Availability depends on compatible wheels. Keep the environment and reports private. Use the exact video used for the report, without --reviewed-trim. The report enables V4 and contains single-hand pinch and horizontal swipe candidates. Swipes are for review only. A nearby pinch may refine an existing slide. Gestures alone never create sound.

## Encoded audio verification

For a measurable mix at least three seconds long, the unified editor may retry an export once when only loudness or true peak needs review. It reuses the input and PCM effects stem and applies a bounded level correction after limiting. The second export replaces the first only if its decoded quality checks pass and loudness improves or an excessive peak is fixed. Check mastering_retry in quality.json for the decision. The effects stem stays unchanged.

V4 uses median track size and a local median position to reduce pan and distance jumps from a single unstable contour. These estimates are relative to the image.

## Editing style and technical review

    sfx-skill edit input.mp4 --style auto --mood auto
    sfx-skill edit cooking.mp4 --style food --mood warm --out sfx-edit-food
    sfx-skill edit tour.mp4 --style real-estate --mood calm --out sfx-edit-tour

Auto selects one preset for the whole clip. Confident food and property labels require local CLIP. Without these, speech coverage and cut or sweep rate guide the choice. Check analysis.json for profile, reason and transition intervals. The style can be overridden for mixed footage.

| Style | Max independent anchors per 10 s | Effects trim |
| --- | ---: | ---: |
| dialogue | 3 | -4 dB |
| real-estate | 4 | -3 dB |
| food | 8 | -1 dB |
| cinematic | 9 | 0 dB |
| balanced | 7 | 0 dB |

Confirmed semantic actions take priority in the density pass. Supporting accents share an anchor and are allowed in balanced and cinematic. At 10 samples per second, simple brightness ramps to or from black and brief flashes suppress generic transition sounds. Visually locked camera cues and confirmed actions survive this filter.

Mood options are auto, neutral, calm, warm, energetic and dramatic. They influence selection among existing ranked transition sounds. Auto derives tone from pace and preset, without inferring personal emotions. The selected file depends on library coverage.

quality.json includes review.technical_score. Start at 100, subtract 30 for each missing video or duration warning, 15 for each other QC warning, 5 for each consecutive file repeat under four seconds (up to 20) and 10 if cue starts exceed the preset density. The floor is zero. This diagnostic cannot judge artistic quality, action accuracy or missing opportunities. A deliberately quiet scene may score 100.
