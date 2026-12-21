# Real footage validation

Local test using user-provided footage and older uploaded SFX-skill ZIP. The ZIP advanced.scan/select ran on a 270x480 proxy of the previously trimmed video; four Wyzowl zip sounds selected at 0.21, 3.01, 21.42, 44.52 seconds. ZIP mixer generated stem; current GitHub ducking/loudnorm filter graph applied separately with FFmpeg. This is a component-level test, not execution of the current integrated CLI. No client media committed.

| Metric | Raw | Test | Human reference |
|---|---:|---:|---:|
| Duration (s) | 48.21 | 47.904 | 25.71 |
| Integrated LUFS | -19.5 | -16.4 | -17.3 |
| LRA (LU) | 10.9 | 5.0 | 3.3 |
| True peak (dBTP) | -1.3 | -1.4 | -0.2 |

No listening-based quality assessment, semantic take selection, typography generation, or B-roll insertion validated. Motion cues may be false positives. Full current pipeline end-to-end validation remains pending.
