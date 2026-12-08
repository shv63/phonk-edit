"""Beat-synced 9:16 phonk edit renderer, driven by a plan JSON.

    python render.py plan.json             # render frames + mux
    python render.py plan.json --mux-only  # re-run only the text/audio mux (seconds, not minutes)

Stage 1 renders every frame in Python (OpenCV warp = smooth sub-pixel zoom/shake/whips with
motion blur, which ffmpeg zoompan can't do without jitter) and pipes raw frames to x264.
Stage 2 burns the drawtext captions and mixes music / narration / game SFX in one ffmpeg pass.
Keeping them separate means audio or text tweaks never force a frame re-render.
See references/plan-example.json for every field.
"""
import subprocess, json, math, sys, os
import numpy as np, cv2

plan = json.load(open(sys.argv[1], encoding="utf-8"))
MUX_ONLY = "--mux-only" in sys.argv
FPS = plan.get("fps", 60); W, H = plan.get("size", [1080, 1920])
WORK = plan["work_dir"]; os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.dirname(plan["output"]) or ".", exist_ok=True)
CLIPS = plan["clips_dir"]
SONG = plan["song"]; SONG_START = plan.get("song_start", 0.0)
b = [t - SONG_START for t in json.load(open(plan["beats_json"]))["beats"]]

# ---- timeline: every cut lands on a detected beat ----
DROP = plan["drop_beat"]
idx = list(plan["intro_cuts"]) + [DROP]; NI = len(idx)        # NI = index of the drop shot
k = DROP
for s in plan["drop_steps"]: k += s; idx.append(k)
T = [0] + [b[i] for i in idx]; F = [round(t * FPS) for t in T]; N = len(idx)
shots = plan["intro_shots"] + plan["drop_shots"]
assert len(plan["intro_shots"]) == NI and len(shots) == N, \
    f"need {NI} intro shots and {N-NI} drop shots, got {len(plan['intro_shots'])}/{len(plan['drop_shots'])}"
Dp = T[NI]; END = F[-1] / FPS
SLOW = N - 2  # slow-mo dip on the shot right before the final hit
tmp = f"{WORK}/frames.mp4"

def clip_path(name):
    p = os.path.join(CLIPS, name)
    return p if os.path.splitext(p)[1] else p + ".mp4"

if not MUX_ONLY:
    cyc = ["zoomin", "whipL", "zoomout", "whipR", "spin", "whipU"]
    trans = [None] + [("zoomin" if i % 2 else "whipL") if i < NI else cyc[(i - NI) % 6] for i in range(1, N)]
    trans[NI] = None; trans[N - 1] = None   # hard cuts on the drop and the final hit

    def pose(i, k, fr):
        """zoom, dx, dy, angle for shot i at (fractional) frame k."""
        t = k / FPS; drop = i >= NI; p = min(max(k / fr, 0), 1)
        if drop: z = 1.07 + 0.05 * p; dx = 14 * (p - .5) * (1 if i % 4 < 2 else -1); a = (p - .5) * (1.2 if i % 2 else -1.2)
        else:    z = 1.04 + 0.10 * p; dx = 0; a = 0.4 * (p - .5)     # slow creeping zoom (intro)
        dy = 0
        if drop:  # decaying impact punch + shake on every drop-section cut, double on drop/final hit
            amp = 2.0 if i in (NI, N - 1) else 1.0
            e = math.exp(-t * (7 if amp > 1 else 11)); z += 0.18 * e * amp
            dx += 34 * amp * e * math.sin(t * 85); dy += 34 * amp * e * math.cos(t * 67); a += 1.6 * amp * e * math.sin(t * 55)
        n = min(7 if drop else 12, fr // 3)
        for kind, u, out in ((trans[i], (n - k) / n, False), (trans[i + 1] if i + 1 < N else None, (k - (fr - n)) / n, True)):
            if not kind or u <= 0: continue
            c = min(u, 1) ** 3; s = 1 if out else -1
            if kind == "zoomin":  z *= (1 + 1.3 * c) if out else (1 - 0.45 * c)
            if kind == "zoomout": z *= (1 - 0.45 * c) if out else (1 + 1.3 * c)
            if kind == "whipL": dx += -s * W * 0.85 * c
            if kind == "whipR": dx += s * W * 0.85 * c
            if kind == "whipU": dy += -s * H * 0.55 * c
            if kind == "spin": a += s * 38 * c; z *= 1 + 0.5 * c
        return z, dx, dy, a

    def warp(img, z, dx, dy, a):
        M = cv2.getRotationMatrix2D((W / 2, H / 2), a, z); M[0, 2] += dx; M[1, 2] += dy
        return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    y, x = np.mgrid[0:H, 0:W]; r2 = ((x - W / 2) / W) ** 2 * 2 + ((y - H / 2) / H) ** 2 * 2
    vig_drop = (1 - 0.3 * np.clip(r2 - 0.15, 0, 1)).astype(np.float32)[..., None]
    vig_dark = (1 - 0.7 * np.clip(r2 - 0.05, 0, 1) ** 0.8).astype(np.float32)[..., None]
    G = plan.get("grade", {}); GC, GS, GB = G.get("contrast", 1.28), G.get("saturation", 1.4), G.get("brightness", -0.04)

    def grade(f, drop):  # same maths as ffmpeg eq=contrast:saturation:brightness (frames are BGR 0-255)
        g = f @ np.array([.114, .587, .299], np.float32)
        if drop:
            f = g[..., None] + (f - g[..., None]) * GS; f = (f - 128) * GC + 128 + GB * 255
            return np.clip(f * vig_drop, 0, 255)
        f = g[..., None] + (f - g[..., None]) * 0.55; f = (f - 128) * 1.15 + 128 - 14   # cold, desaturated intro
        f = f * np.array([1.10, 1.0, 0.88], np.float32)
        return np.clip(f * vig_dark, 0, 255)

    def duration(p):
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True).stdout)

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    sfx = []
    for i, s in enumerate(shots):
        name, ss = s.rsplit(":", 1); fr = F[i + 1] - F[i]; drop = i >= NI; D = fr / FPS
        beats = idx[i] - (idx[i - 1] if i else 0); u = (np.arange(fr) + .5) / fr
        # velocity ramps: source playback speed per output frame
        if i == SLOW:             speed = np.full(fr, 0.3) + 0.25 * u ** 3          # slow-mo dip before final hit
        elif drop and beats >= 2: speed = 0.45 + 2.0 * np.abs(2 * u - 1) ** 2.5     # fast-slow-fast
        elif drop:                speed = 0.7 + 1.4 * (1 - u) ** 2                 # whip in, settle
        else:                     speed = np.full(fr, 0.7)                          # intro: slightly slowed, tense
        st = np.concatenate([[0], np.cumsum(speed)[:-1]]) / FPS
        need = st[-1] + 0.2; cp = clip_path(name); ss = max(0, min(float(ss), duration(cp) - need))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", cp, "-t", str(need), "-an",
                              "-vf", (plan["src_vf"] + "," if plan.get("src_vf") else "") + f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.8",
                              "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
        src = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
        if drop:  # the clip's own game audio, time-fitted to the shot, mixed under the music later
            a = f"{WORK}/sfx{i:02}.wav"; sfx.append(a); tempo = max(0.5, min(2, need / D))
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", cp, "-t", str(need), "-vn",
                                "-af", f"atempo={tempo},aresample=48000,apad,atrim=0:{D},afade=t=in:d=0.01,afade=t=out:st={D-0.02}:d=0.02",
                                "-ac", "2", a])
            if r.returncode:  # clip without audio: silent stand-in
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", str(D), a], check=True)
        for k in range(fr):
            q = min(st[k] * FPS, len(src) - 1); j = int(q); w = q - j
            img = src[j] if w < 0.05 or j + 1 >= len(src) else cv2.addWeighted(src[j], 1 - w, src[j + 1], w, 0)
            a0 = pose(i, k - 0.35, fr); a1 = pose(i, k + 0.35, fr)
            move = abs(a1[1] - a0[1]) + abs(a1[2] - a0[2]) + abs(a1[0] - a0[0]) * 900 + abs(a1[3] - a0[3]) * 18
            m = 1 if move < 4 else min(24, int(move / 9) + 3)             # motion-blur subsamples
            acc = np.zeros((H, W, 3), np.float32)
            for v in (np.linspace(-0.35, 0.35, m) if m > 1 else [0]): acc += warp(img, *pose(i, k + v, fr))
            f = grade(acc / m, drop)
            if i in (NI, N - 1):
                if k < 2: f[:] = 255                                     # 2-frame white flash
                elif k < 8: f += (255 - f) * 0.35 * (1 - (k - 2) / 6)
            elif drop and beats >= 2 and k < 4: f += (255 - f) * 0.25 * (1 - k / 4)
            if drop and k < 8:                                           # RGB-split on impact
                o = int(14 * (1 - k / 8))
                if o: f[..., 2] = np.roll(f[..., 2], o, 1); f[..., 0] = np.roll(f[..., 0], -o, 1)
            if i == 0 and k < 24: f *= k / 24
            enc.stdin.write(f.astype(np.uint8).tobytes())
        print(f"shot {i+1}/{N}", flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    open(f"{WORK}/sfx.txt", "w").write("".join(f"file '{os.path.basename(a)}'\n" for a in sfx))

# ---- stage 2: captions + audio mix ----
db = lambda d: 10 ** (d / 20)
NAR = plan.get("narration")
font = plan.get("font", "C:/Windows/Fonts/impact.ttf").replace(":", "\\:")
fs = plan.get("fontsize", 112)
dt = []
inputs = ["-i", tmp, "-ss", str(SONG_START), "-i", SONG, "-f", "concat", "-safe", "0", "-i", f"{WORK}/sfx.txt"]
CAP = NAR or plan.get("captions")   # captions also work without a voiceover
if CAP:
    off = CAP["offset"]; ph = CAP["phrases"]
    starts = [p["lines"][0][1] + off for p in ph] + [Dp]
    for pi, p in enumerate(ph):
        hide = Dp if pi == len(ph) - 1 else starts[pi + 1] - 0.04       # last phrase hard-cuts on the drop
        nl = len(p["lines"])
        for li, (text, t0) in enumerate(p["lines"]):
            a = t0 + off
            y = f"h*0.40+{(li - nl / 2) * (fs + 12):.0f}"                  # stacked lines centred at 40% height
            text = text.upper().replace("'", "\u2019").replace(":", "\\:").replace("%", "\\%")
            dt.append(f"drawtext=fontfile='{font}':text='{text}':fontsize={fs}:fontcolor=white:borderw=9:bordercolor=black:"
                      f"shadowcolor=black@0.75:shadowx=7:shadowy=10:x=(w-text_w)/2:y={y}:"
                      f"alpha='min(1,(t-{a:.3f})/0.10)':enable='between(t,{a:.3f},{hide:.3f})'")
# optional free text anywhere on the timeline (e.g. drop labels, brand end card):
# "overlays": [{"text": "MY BRAND", "t0": 19.95, "t1": 22.0, "y": 0.40, "fontsize": 150}, ...]
for o in plan.get("overlays", []):
    text = o["text"].upper().replace("'", "’").replace(":", "\\:").replace("%", "\\%")
    ofs = o.get("fontsize", fs); a = o["t0"]; z = o.get("t1", 1e9)
    dt.append(f"drawtext=fontfile='{font}':text='{text}':fontsize={ofs}:fontcolor={o.get('color', 'white')}:"
              f"borderw={max(4, ofs // 12)}:bordercolor=black:shadowcolor=black@0.75:shadowx=7:shadowy=10:"
              f"x=(w-text_w)/2:y=h*{o.get('y', 0.40)}-text_h/2:"
              f"alpha='min(1,(t-{a:.3f})/0.08)':enable='between(t,{a:.3f},{z:.3f})'")
if NAR:
    inputs += ["-i", NAR["file"]]
# -18 dB under narration; without narration only a light dip so the intro isn't silent
duck = db(plan.get("duck_db", -18)) if NAR else db(plan.get("buildup_db", -6))
sw0 = T[NI - 1]          # swell from the last intro cut into the drop
vchain = ",".join(dt) if dt else "null"
fc = (f"[0:v]{vchain}[v];"
      f"[1:a]aresample=48000,volume='if(lt(t,{sw0}),{duck},if(lt(t,{Dp}),{duck}+(1-{duck})*pow((t-{sw0})/({Dp}-{sw0}),2.2),1))':eval=frame[mus];"
      f"[2:a]volume={db(plan.get('sfx_db', -12)):.3f},adelay={round(Dp*1000)}:all=1[sfx];")
mix = "[mus][sfx]"
if NAR:
    # compressor needs makeup gain + volume, otherwise the VO sits ~15 dB under the drop
    fc += (f"[3:a]aresample=48000,atrim=0:{Dp-NAR['offset']},bass=g=5:f=110,"
           f"acompressor=threshold=0.1:ratio=4:attack=5:release=120:makeup=3,aecho=0.8:0.4:70|140:0.22|0.12,"
           f"volume={NAR.get('gain', 2.4)},adelay={round(NAR['offset']*1000)}:all=1,aformat=channel_layouts=stereo[vo];")
    mix += "[vo]"
n_in = mix.count("[")
fc += (f"{mix}amix=inputs={n_in}:duration=first:normalize=0,atrim=0:{END},"
       f"alimiter=limit=0.95:level=false,afade=t=out:st={END-0.3}:d=0.3[a]")
open(f"{WORK}/filter.txt", "w", encoding="utf-8").write(fc)
# NOTE: recent ffmpeg builds removed -filter_complex_script; "-/filter_complex <file>" is the replacement.
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-/filter_complex", f"{WORK}/filter.txt",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-t", str(END), "-movflags", "+faststart", plan["output"]], check=True)
print(f"done: {plan['output']}  shots={N} drop={Dp:.2f}s end={END:.2f}s")
