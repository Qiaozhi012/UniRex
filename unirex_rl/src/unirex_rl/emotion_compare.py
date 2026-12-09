"""Make synchronized three-panel comparisons for the enhanced emotion library."""

import argparse
import json
from pathlib import Path
import subprocess

from .emotion_replay import PROJECT

PANELS = ("Microduck official", "UniRex original", "UniRex Enhanced")


def compare(sources, sound, destination):
    inputs = [arg for path in (*sources, sound) for arg in ("-i", str(path))]
    # The official demo includes the final display frame interval. Hold the last
    # frame in the UniRex panels for any difference in container duration.
    filters = []
    for i, label in enumerate(PANELS):
        filters.append(
            f"[{i}:v]fps=50,scale=480:360:force_original_aspect_ratio=decrease,"
            "pad=480:388:(ow-iw)/2:28:color=black,setsar=1,"
            f"drawtext=text='{label}':fontcolor=white:fontsize=17:x=(w-tw)/2:y=5"
            f"{',tpad=stop_mode=clone:stop=-1' if i else ''}[v{i}]"
        )
    filters.append("[v0][v1][v2]hstack=inputs=3:shortest=1[v]")
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", *inputs, "-filter_complex_threads", "1",
        "-filter_complex", ";".join(filters), "-map", "[v]", "-map", "3:a:0",
        "-c:v", "libx264", "-threads", "2", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-af", "apad", "-shortest", "-movflags", "+faststart", str(destination),
    ], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True, help="UniRex original replay directory")
    parser.add_argument("--enhanced", type=Path, required=True, help="UniRex enhanced replay directory")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    official = PROJECT / "assets/microduck-emotions"
    rows = {row["name"]: row for row in map(json.loads, (official / "metadata.jsonl").read_text().splitlines())}
    replay = json.loads((args.enhanced / "summary.json").read_text())["clips"]
    args.output.mkdir(parents=True, exist_ok=False)
    for name, result in replay.items():
        if result["status"] != "completed":
            raise ValueError(f"{name} requires a completed enhanced replay")
        row = rows[name]
        sound = official / row["sounds"][0]
        if result["sound"] != sound.name:
            raise ValueError(f"{name} requires the official demo's WAV for the three-panel comparison")
        sources = (official / row["video"], args.original / f"{name}.mp4", args.enhanced / f"{name}.mp4")
        compare(sources, sound, args.output / f"{name}.mp4")


if __name__ == "__main__":
    main()
