"""Build a song library: analyse every track in a music folder once, so any edit can reuse it.

    python song_library.py <music_dir> [--out <music_dir>/library.json] [--force]

For each audio file (mp3, m4a, wav, flac, ogg, opus, aac, webm) it records:
  duration, BPM as detected, and the BPM the edit should use (fast phonk is often detected at
  double time; above 140 BPM the beats are halved so 1-beat cuts aren't too frantic)
  beats saved to <music_dir>/beats/<name>.json, ready to use as a plan's "beats_json"
  drop candidates: beats where the sub-bass (<120 Hz) jumps the most, best first, with the jump in dB

Beat indices in the output refer to the saved beats file (so "drop_beat" can be copied into a plan).
Tracks already in the library are skipped unless --force. m4a and other formats librosa can't read
are converted through ffmpeg automatically.
"""
import json, os, subprocess, sys, tempfile
import numpy as np, librosa

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXTS = (".mp3", ".m4a", ".wav", ".flac", ".ogg", ".opus", ".aac", ".webm")
args = sys.argv[1:]
FORCE = "--force" in args; args = [a for a in args if a != "--force"]
OUT = None
if "--out" in args:
    i = args.index("--out"); OUT = args[i + 1]; del args[i:i + 2]
if len(args) != 1:
    sys.exit(__doc__)
DIR = args[0]; OUT = OUT or os.path.join(DIR, "library.json")
BEATS_DIR = os.path.join(DIR, "beats"); os.makedirs(BEATS_DIR, exist_ok=True)
lib = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
SR = 22050

def load(p):
    if p.lower().endswith((".wav", ".flac", ".ogg")):
        try: return librosa.load(p, sr=SR, mono=True)[0]
        except Exception: pass
    with tempfile.TemporaryDirectory() as t:   # ffmpeg reads everything librosa/soundfile can't
        w = os.path.join(t, "a.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", str(SR), w], check=True)
        return librosa.load(w, sr=SR, mono=True)[0]

def analyse(p):
    y = load(p); dur = len(y) / SR
    tempo, bf = librosa.beat.beat_track(y=y, sr=SR)
    bpm = float(np.atleast_1d(tempo)[0]); beats_full = librosa.frames_to_time(bf, sr=SR).tolist()
    half = bpm > 140
    beats = beats_full[0::2] if half else beats_full
    # sub-bass energy (dB) over time
    hop = 512
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
    low = S[librosa.fft_frequencies(sr=SR, n_fft=2048) < 120].sum(0)
    low_db = librosa.amplitude_to_db(low, ref=np.max(low) + 1e-9)
    times = librosa.frames_to_time(np.arange(len(low)), sr=SR, hop_length=hop)
    def mean_db(a, b):
        m = (times >= a) & (times < b)
        return float(low_db[m].mean()) if m.any() else -80.0
    cands = []
    for i, t in enumerate(beats):
        if t < 4 or t > dur - 4: continue
        cands.append((mean_db(t, t + 2) - mean_db(t - 2, t), i, t))
    drops = []
    for jump, i, t in sorted(cands, reverse=True):
        if all(abs(i - d["beat"]) >= 4 for d in drops):
            drops.append({"beat": i, "time": round(t, 2), "bass_jump_db": round(jump, 1)})
        if len(drops) == 3: break
    return dur, bpm, half, beats, beats_full, drops

files = sorted(f for f in os.listdir(DIR) if f.lower().endswith(EXTS))
if not files:
    sys.exit(f"no audio files in {DIR}")
for f in files:
    if f in lib and not FORCE:
        continue
    print(f"analysing {f} ...", flush=True)
    try:
        dur, bpm, half, beats, beats_full, drops = analyse(os.path.join(DIR, f))
    except Exception as e:
        print(f"   !! failed: {e}"); continue
    bj = os.path.join(BEATS_DIR, os.path.splitext(f)[0] + ".json")
    json.dump({"bpm": bpm / 2 if half else bpm, "beats": beats, "beats_full": beats_full,
               "half_time": half}, open(bj, "w", encoding="utf-8"))
    lib[f] = {"duration": round(dur, 1), "bpm_detected": round(bpm, 1),
              "bpm": round(bpm / 2 if half else bpm, 1), "half_time": half,
              "beats_json": bj.replace("\\", "/"), "drops": drops}
    json.dump(lib, open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

print(f"\n{'track':44s} {'len':>6s} {'bpm':>6s}  drop candidates (beat @ s, bass jump)")
for f, e in lib.items():
    d = ", ".join(f"b{x['beat']} @ {x['time']}s (+{x['bass_jump_db']} dB)" for x in e["drops"]) or "none found"
    print(f"{f[:44]:44s} {e['duration']:6.1f} {e['bpm']:6.1f}{'*' if e['half_time'] else ' '} {d}")
print(f"\n* = detected at double time, beats halved.  library: {OUT}")
