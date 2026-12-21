# Retake detection (experimental)

Run `python scripts/retake_detection.py transcript.json --report retakes.json` after local speech transcription. Compares separate dialogue intervals within 45 seconds using normalized token similarity (0.85 threshold) and exact prefix matching for possible restarts. Four-word minimum. Reports both intervals for human review; no automatic deletion, best-take scoring, or detection of errors without repeated text. Intentional repetition, ASR errors and grouping can affect results. No media upload. Synthetic tests do not validate real footage.
