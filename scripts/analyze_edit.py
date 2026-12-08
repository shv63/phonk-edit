"""Measure a reference edit (YouTube Short/video URL or local mp4) so you can copy its style.

    python analyze_edit.py <url_or_file> [--out work/ref] [--sheet-fps 2]

Writes <out>/<id>/ : video.mp4 (if downloaded), sheet.jpg (contact sheet), report.json, and prints a summary:
  size/fps/duration, cut times + cuts-per-second (histogram of shot lengths), cut regularity vs beats,
  BPM, loudness (mean/peak), bass-vs-rest timeline per 0.5 s and where the bass jumps (drop / bass-in),
  letterbox (black bars), share of frames with a persistent top strip (white bar), share of mostly-dark frames,
  mean saturation and brightness (look), average motion between frames (shake/zoom energy).
It does not read text; open sheet.jpg yourself for captions, fonts, colours and effects.
Requires ffmpeg/ffprobe, numpy, opencv-python, librosa, yt-dlp (for URLs).
"""
import sys, os, json, subprocess, re
import numpy as np, cv2
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

args = sys.argv[1:]
def opt(n, d):
    if n in args:
        i = args.index(n); v = args[i + 1]; del args[i:i + 2]; return type(d)(v)
    return d
OUT = opt("--out", "work/ref"); SHEET_FPS = opt("--sheet-fps", 2.0)
src = args[0]

def run(cmd, **k):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **k)

meta = {}
if src.startswith("http"):
    r = run(["yt-dlp", "-J", "--no-warnings", "--", src])
    if r.returncode: sys.exit("yt-dlp failed: " + r.stderr[-300:])
    d = json.loads(r.stdout); vid = d["id"]
    meta = {k: d.get(k) for k in ("title", "channel", "duration", "view_count", "like_count", "upload_date", "categories", "tags")}
    meta["tags"] = (meta.get("tags") or [])[:12]
    folder = os.path.join(OUT, vid); os.makedirs(folder, exist_ok=True); path = os.path.join(folder, "video.mp4")
    if not os.path.exists(path):
        r = run(["yt-dlp", "--no-warnings", "-q", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4", "-o", path, "--", src])
        if r.returncode: sys.exit("download failed: " + r.stderr[-300:])
else:
    path = src; vid = os.path.splitext(os.path.basename(src))[0]; folder = os.path.join(OUT, vid); os.makedirs(folder, exist_ok=True)

pr = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,r_frame_rate,codec_type", "-show_entries", "format=duration", "-of", "json", path]).stdout)
vs = next(s for s in pr["streams"] if s["codec_type"] == "video")
W, H = vs["width"], vs["height"]; num, den = map(int, vs["r_frame_rate"].split("/")); FPS = num / den; DUR = float(pr["format"]["duration"])

# ---- frame statistics on a downscaled 20 fps stream ----
SF = 20; SW = 160; SH = max(2, int(H * SW / W) // 2 * 2)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"fps={SF},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                     capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, SH, SW, 3); n = len(fr)
g = fr.mean(-1)
rowm = g.mean(2)                                   # n x SH mean brightness per row
bar_black = float(np.mean([(rowm[i, :SH // 10] < 12).all() and (rowm[i, -SH // 10:] < 12).all() for i in range(n)]))
top_white = float(np.mean(rowm[:, :max(2, SH // 30)].mean(1) > 200))
dark = float(np.mean(g.mean((1, 2)) < 40))
hsv = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2HSV) for f in fr[::5]])
sat = float(hsv[..., 1].mean() / 255); val = float(hsv[..., 2].mean() / 255)
diff = np.abs(np.diff(g, axis=0)).mean((1, 2))      # frame-to-frame change
motion = float(np.median(diff))
# histogram-based hard cuts: big jump in colour histogram between consecutive frames
hist = np.array([cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256]).flatten() for f in fr])
hist /= hist.sum(1, keepdims=True) + 1e-9
hd = 0.5 * np.abs(np.diff(hist, axis=0)).sum(1)
thr = max(0.25, float(np.median(hd) + 6 * np.median(np.abs(hd - np.median(hd))) + 0.05))
cuts = [round((i + 1) / SF, 2) for i in np.where(hd > thr)[0]]
cuts = [c for j, c in enumerate(cuts) if j == 0 or c - cuts[j - 1] > 0.12]
lens = np.diff([0] + cuts + [DUR]) if cuts else np.array([DUR])

# ---- audio ----
import librosa
wav = os.path.join(folder, "a.wav")
run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", "22050", wav])
bpm = None; drops = []; mean_db = peak_db = None; bass_line = []
if os.path.exists(wav) and os.path.getsize(wav) > 1000:
    y, sr = librosa.load(wav, sr=22050)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr); bpm = float(np.atleast_1d(tempo)[0])
    hop = sr // 2
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]; db = 20 * np.log10(rms + 1e-6)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop)); fq = librosa.fft_frequencies(sr=sr, n_fft=2048)
    bass = 20 * np.log10(S[fq < 120].mean(0) + 1e-6); bass_line = [round(float(b), 0) for b in bass]
    mean_db = float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)); peak_db = float(20 * np.log10(np.abs(y).max() + 1e-9))
    jump = np.diff(bass)
    drops = [round(float((i + 1) * 0.5), 1) for i in np.where(jump > 15)[0]]
    beat_t = librosa.frames_to_time(beats, sr=sr)
    if len(cuts) and len(beat_t):
        off = [np.min(np.abs(beat_t - c)) for c in cuts]
        beat_align = float(np.mean(np.array(off) < 0.08))
    else: beat_align = None
else: beat_align = None

# ---- contact sheet ----
cols = 12; tw = 160; step = max(1, round(FPS / SHEET_FPS))
sheet = os.path.join(folder, "sheet.jpg")
nt = int(DUR * SHEET_FPS) + 1; rows = -(-nt // cols)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={SHEET_FPS},scale={tw}:-2,tile={cols}x{rows}", "-frames:v", "1", sheet])

rep = {"id": vid, "meta": meta, "size": [W, H], "aspect": round(W / H, 2), "fps": round(FPS, 2), "duration": round(DUR, 2),
       "cuts": cuts, "cuts_per_s": round(len(cuts) / DUR, 2), "shot_len_median": round(float(np.median(lens)), 2),
       "shot_len_min": round(float(lens.min()), 2), "shot_len_max": round(float(lens.max()), 2),
       "cut_on_beat_share": beat_align, "bpm": bpm, "mean_db": mean_db, "peak_db": peak_db, "bass_jumps_s": drops,
       "black_bars_share": round(bar_black, 2), "white_top_strip_share": round(top_white, 2), "dark_frame_share": round(dark, 2),
       "saturation": round(sat, 2), "brightness": round(val, 2), "motion_median": round(motion, 2), "bass_db_per_0.5s": bass_line[:80]}
json.dump(rep, open(os.path.join(folder, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{vid} | {meta.get('channel')} | {meta.get('title')} | views={meta.get('view_count')}")
print(f"  {W}x{H} ({rep['aspect']}) {rep['fps']}fps {rep['duration']}s | cuts {len(cuts)} = {rep['cuts_per_s']}/s, shot median {rep['shot_len_median']}s "
      f"(min {rep['shot_len_min']}, max {rep['shot_len_max']}) | on-beat {beat_align}")
print(f"  bpm {bpm and round(bpm)} | loudness mean {mean_db and round(mean_db,1)} dB peak {peak_db and round(peak_db,1)} | bass jumps at {drops[:6]}")
print(f"  bars {rep['black_bars_share']} | white top strip {rep['white_top_strip_share']} | dark {rep['dark_frame_share']} | sat {rep['saturation']} val {rep['brightness']} | motion {rep['motion_median']}")
print(f"  sheet: {sheet}  (1 tile = {1/SHEET_FPS:.1f}s)")
