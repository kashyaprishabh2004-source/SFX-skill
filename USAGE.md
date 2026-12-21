# Usage

From the repository root, create a reviewed timeline before rendering:

    python scripts/auto.py input.mp4 --mode advanced --timeline cues.json --report review.json --plan-only

For local semantic recognition after model setup, replace advanced with semantic. Review timestamps, sound choices, gain and confidence. Render with fresh output names:

    python scripts/mix.py input.mp4 cues.json --output edited.mp4 --stem effects.wav

See examples/cues.json for cue structure and SKILL.md for host-agent observations. Geometry is heuristic; semantic recognition can miss short events. Review dialogue, sync and loudness by ear. No automatic dialogue isolation is promised. External vision requires explicit permission and configured credentials.
