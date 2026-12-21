# Experimental footage trimming

Plan: `python scripts/footage_trim.py raw.mp4 --report trim.json`. Review every keep/remove interval against dialogue before rendering. Defaults: -40 dB silence threshold, 0.8 s minimum silence, 0.2 s padding, 0.4 s minimum cut, 0.5 s minimum retained gap and edge protection. Silence is not voice activity detection and does not guarantee dialogue protection. Intentional pauses may be important.

Render only after review: `python scripts/footage_trim.py raw.mp4 --reviewed-plan trim.json --output trimmed.mp4`. Output is a new H.264/AAC file with hard jump cuts; source unchanged. Plan duration is checked but not source identity; use the same source. No automatic semantic take selection, crossfades, reframing, or integration with auto.py yet. Synthetic tests are not real-world quality validation.
