"""Download the most-replayed moments of YouTube videos as short clips, ready for the shot list.

    python fetch_highlights.py <out_dir> <video_id_or_url> [more ids...] [--per 4] [--len 14]

For each video it reads YouTube's "most replayed" heatmap (via yt-dlp -J), picks the top --per
peaks (spread at least 3 min apart, skipping the intro and outro), and downloads a --len second
window around each peak as <out_dir>/<id>_<n>.mp4 (max 1080p). It prints channel + title so you know
whose footage each clip is. Videos without a heatmap fall back to evenly spaced windows.

Requires yt-dlp (+ deno for YouTube's JS challenge) and ffmpeg on PATH. See references/setup.md.
"""
import json, subprocess, sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # emoji in titles crash cp1252 consoles

args = [a for a in sys.argv[1:]]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return type(default)(v)
    return default
PER = opt("--per", 4); LEN = opt("--len", 14)
out, vids = args[0], args[1:]
os.makedirs(out, exist_ok=True)

for v in vids:
    r = subprocess.run(["yt-dlp", "-J", "--no-warnings", "--", v], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(f"!! {v}: {r.stderr.strip()[-300:]}"); continue
    d = json.loads(r.stdout); vid = d["id"]; dur = d.get("duration") or 0
    print(f"{vid} | {d.get('channel')} | {d.get('title')} | {dur}s", flush=True)
    peaks = []
    for x in sorted(d.get("heatmap") or [], key=lambda x: -x["value"]):
        t = x["start_time"]
        if 90 < t < dur - 120 and all(abs(t - p) > 180 for p in peaks): peaks.append(t)
        if len(peaks) == PER: break
    if not peaks and dur:  # no heatmap: evenly spaced
        peaks = [dur * (i + 1) / (PER + 1) for i in range(PER)]
    for n, t in enumerate(sorted(peaks)):
        a = max(0, t - 4)
        r = subprocess.run(["yt-dlp", "--no-warnings", "-q", "-f", "bv*[height<=1080]+ba/b",
                            "--download-sections", f"*{a:.0f}-{a + LEN:.0f}", "--force-keyframes-at-cuts",
                            "--merge-output-format", "mp4", "-o", f"{out}/{vid}_{n}.%(ext)s", "--", vid],
                           capture_output=True, text=True)
        print(f"   {vid}_{n}.mp4  @ {a:.0f}s  {'ok' if r.returncode == 0 else 'FAILED ' + r.stderr.strip()[-200:]}", flush=True)
