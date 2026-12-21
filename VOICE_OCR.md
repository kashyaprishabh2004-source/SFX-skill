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

## Balanced mix

Run `python scripts/pro.py input.mp4 --intelligence --balanced --out balanced-edit` on footage without previously added effects. The optional --balanced flag also works without --intelligence. Choose a fresh directory.

This mode prioritizes strong movements, leaves gaps around speech, and limits counter ticks to one per detected run with at least 2.1 seconds between ticks. It reduces effects in quieter passages and suppresses decorative cues in near silence. Review decisions in analysis.json for each candidate and the resulting timeline.json for rendered levels. The original sound bed is retained. The heuristics do not guarantee dialogue intelligibility.
