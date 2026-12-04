"""Verify a finished edit:  python check.py <video> <drop_seconds> [sheet.jpg]

Prints resolution / fps / duration, loudness of the intro (narration) vs the drop, and writes a
contact sheet of 8 frames (4 intro, the drop flash, 3 drop shots) to look at with the Read tool.
"""
import subprocess, sys, re
v, drop = sys.argv[1], float(sys.argv[2]); sheet = sys.argv[3] if len(sys.argv) > 3 else "check_sheet.jpg"
run = lambda a: subprocess.run(a, capture_output=True, text=True)
print(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
           "-of", "compact", v]).stdout.strip())
dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v]).stdout)

def vol(a, b):
    e = run(["ffmpeg", "-ss", f"{a}", "-to", f"{b}", "-i", v, "-vn", "-af", "volumedetect", "-f", "null", "-"]).stderr
    g = lambda k: re.search(k + r": (-?[\d.]+) dB", e).group(1)
    return f"mean {g('mean_volume')} dB, peak {g('max_volume')} dB"
print("intro:", vol(0.5, drop - 0.3), "  (narration peaks should reach about -3..0 dB)")
print("drop :", vol(drop + 0.3, dur - 0.3))
fps = 60
ts = [drop * f for f in (0.12, 0.35, 0.6, 0.85)] + [drop + 0.5 / fps] + [drop + (dur - drop) * f for f in (0.25, 0.55, 0.85)]
sel = "+".join(f"eq(n\\,{round(t*fps)})" for t in ts)
run(["ffmpeg", "-v", "error", "-y", "-i", v, "-vf", f"select='{sel}',scale=270:480,tile=8x1", "-frames:v", "1", sheet])
print("contact sheet:", sheet)
