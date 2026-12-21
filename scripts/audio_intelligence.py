"""Measure audio quality using FFmpeg EBU R128; no external services."""
import argparse
import json
import re
import subprocess
from pathlib import Path

def analyze(path):
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-map", "0:a:0", "-vn", "-af", "ebur128=peak=true,silencedetect=n=-35dB:d=0.35", "-f", "null", "-"], capture_output=True, text=True, check=True)
    return parse_report(result.stderr)

def parse_report(log):
    summary = log.rsplit("Summary:", 1)[-1]
    def metric(pattern):
        m = re.search(pattern, summary)
        return float(m.group(1)) if m and m.group(1) not in ("-inf", "inf") else None
    loudness = metric(r"I:\s+(-?\d+(?:\.\d+)?|-inf)\s+LUFS")
    spread = metric(r"LRA:\s+(\d+(?:\.\d+)?)\s+LU")
    peak = metric(r"Peak:\s+(-?\d+(?:\.\d+)?|-inf)\s+dBFS")
    silences = [{"end": float(end), "duration": float(duration)} for end, duration in re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", log)]
    return {"integrated_lufs": loudness, "loudness_range_lu": spread, "true_peak_dbtp": peak, "silences": silences, "silence_threshold_db": -35, "peak_warning": peak is not None and peak > -1, "limitations": "Mixed audio measurements; silence is not speech detection. Do not automatically delete quiet sections."}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--reference", type=Path)
    p.add_argument("--report", type=Path, required=True)
    a = p.parse_args()
    report = {"input": analyze(a.video)}
    if a.reference:
        report["reference"] = analyze(a.reference)
    with a.report.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)

if __name__ == "__main__":
    main()
