# Optional audio-aware mixing

Run `python scripts/mix.py input.mp4 cues.json --output edited.mp4 --stem effects.wav --duck --target-lufs -16`.

Ducking uses original audio amplitude as a sidechain, not speech recognition. Music and noise can also trigger it. The exported stem remains the pre-duck SFX mix. The original audio is not sidechain-compressed. Optional single-pass loudnorm targets integrated loudness with a -1.5 dBTP target before AAC encoding; measure the encoded output with audio_intelligence.py to verify actual levels. Default behavior is unchanged. No-audio inputs skip ducking. Use distinct output paths. Agent and auto.py defaults remain unchanged; invoke mix.py directly to opt in.
