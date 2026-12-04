"""Clone-spin cutout transition: replaces one shot of a rendered plan with a freeze-frame where the
subject is lifted out of the frame, two tinted clones orbit and spin around it, and everything spins and
zooms into the camera as the transition into the next shot.

    python clone_fx.py <plan.json> <shot_index> <frame.png> <mask.png> [--fade-bottom PX] [--restore]

  frame.png, mask.png  from cutout.py (mask = same size as the frame, white = subject)
  shot_index           0-based index into intro_shots + drop_shots. Pick a 2-beat drop shot (~1.4 s at
                       86 BPM); shorter than ~60 frames gets cramped.
  --fade-bottom PX     soften the bottom PX source pixels of the subject (use it when the cut ends at
                       the waist, e.g. below that the source had burned-in subtitles)
  --restore            put the untouched render back (undo the effect)

Run AFTER render.py has produced <work_dir>/frames.mp4, then `render.py <plan> --mux-only`.
The untouched render is kept as frames_base.mp4; re-running splices from it, so the effect can be
re-tuned or moved to another shot. A fresh full render is detected and becomes the new base.
The replaced shot keeps the game-audio SFX render.py cut for it.
"""
import json, math, os, shutil, subprocess, sys
import cv2, numpy as np

args = sys.argv[1:]
RESTORE = "--restore" in args; args = [a for a in args if a != "--restore"]
FADE = 0
if "--fade-bottom" in args:
    i = args.index("--fade-bottom"); FADE = int(args[i + 1]); del args[i:i + 2]
plan_p, SHOT = args[0], int(args[1])
plan = json.load(open(plan_p, encoding="utf-8"))
FPS = plan["fps"]; W, H = plan["size"]; WORK = plan["work_dir"]
tmp = f"{WORK}/frames.mp4"; base = f"{WORK}/frames_base.mp4"; rec = f"{WORK}/frames_fx.json"

# keep an untouched copy of render.py's output; a full re-render (frames.mp4 not the one we wrote) replaces it
spliced_size = json.load(open(rec)).get("size") if os.path.exists(rec) else None
if not os.path.exists(base) or os.path.getsize(tmp) != spliced_size:
    shutil.copy(tmp, base)
if RESTORE:
    shutil.copy(base, tmp)
    if os.path.exists(rec): os.remove(rec)
    print(f"restored {tmp} from {base}; now run render.py --mux-only"); sys.exit(0)

FRAME, MASK = args[2], args[3]
b = [t - plan.get("song_start", 0) for t in json.load(open(plan["beats_json"]))["beats"]]
idx = list(plan["intro_cuts"]) + [plan["drop_beat"]]; k = plan["drop_beat"]
for s in plan["drop_steps"]: k += s; idx.append(k)
T = [0] + [b[i] for i in idx]; F = [round(t * FPS) for t in T]
assert 0 <= SHOT < len(idx), f"shot_index must be 0..{len(idx) - 1}"
f0, f1 = F[SHOT], F[SHOT + 1]; N = f1 - f0
print(f"shot {SHOT}: frames {f0}-{f1} ({N} frames, {N/FPS:.2f}s)")

# ---- source frame, 9:16 region centred on the subject ----
src = cv2.imread(FRAME); sh, sw = src.shape[:2]
full_m = cv2.imread(MASK, 0).astype(np.float32) / 255
assert full_m.shape == (sh, sw), "mask must be the same size as the frame (use cutout.py's mask.png)"
ys, xs = np.where(full_m > 0.1)
if FADE:
    y_lo = ys.max()
    for r in range(FADE): full_m[y_lo - r] *= r / FADE
scx = int(xs.mean()); rw = min(sw, int(sh * W / H)); x0 = min(max(0, scx - rw // 2), sw - rw)
region = src[:, x0:x0 + rw]; reg_m = full_m[:, x0:x0 + rw]
bg_full = cv2.resize(region, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
m_full = cv2.resize(reg_m, (W, H), interpolation=cv2.INTER_LINEAR)

def grade(f, sat=1.4, con=1.28, bri=-0.04):
    g = f @ np.array([.114, .587, .299], np.float32)
    f = g[..., None] + (f - g[..., None]) * sat
    return np.clip((f - 128) * con + 128 + bri * 255, 0, 255)

# subject sprite (RGBA, output scale), with a white sticker outline
ys, xs = np.where(m_full > 0.05); by0, by1, bx0, bx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
pad = 40
spr = np.zeros((by1 - by0 + 2 * pad, bx1 - bx0 + 2 * pad, 3), np.float32)
spa = np.zeros(spr.shape[:2], np.float32)
spr[pad:-pad, pad:-pad] = grade(bg_full[by0:by1, bx0:bx1]); spa[pad:-pad, pad:-pad] = m_full[by0:by1, bx0:bx1]
hard = (spa > 0.5).astype(np.uint8)
ring = cv2.dilate(hard, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))).astype(np.float32)
ring = cv2.GaussianBlur(ring, (5, 5), 0)
home = np.array([(bx0 + bx1) / 2, (by0 + by1) / 2])   # where the subject sits in the frame
sp_c = np.array([spr.shape[1] / 2, spr.shape[0] / 2])

def sprite_layers(tint=None, outline=1.0):
    """colour (premultiplied) and alpha of the sprite with outline."""
    col = spr.copy()
    if tint is not None: col = np.clip(col * 0.68 + np.array(tint, np.float32) * 0.32, 0, 255)
    a_out = np.clip(ring * outline, 0, 1)
    a = np.clip(spa + a_out * (1 - spa), 0, 1)
    c = col * spa[..., None] + 255 * (a_out * (1 - spa))[..., None]
    return c, a

L_main = sprite_layers(); L_red = sprite_layers((40, 40, 255)); L_cyan = sprite_layers((255, 230, 40))

def place(acc_c, acc_a, layer, pos, scale, ang, alpha=1.0):
    c, a = layer
    M = cv2.getRotationMatrix2D(tuple(sp_c), ang, scale); M[:, 2] += pos - sp_c
    wc = cv2.warpAffine(c, M, (W, H), flags=cv2.INTER_LINEAR)
    wa = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR) * alpha
    acc_c[:] = wc * alpha + acc_c * (1 - wa[..., None]); acc_a[:] = wa + acc_a * (1 - wa)

VGRAD = np.clip(1 - (np.linspace(0, 1, H) - 0.55) / 0.12, 0.05, 1).astype(np.float32)[:, None, None]
ease = lambda u: u * u * (3 - 2 * u)
centre = np.array([W / 2, H * 0.47])

def frame_at(t):
    """t in output frames (float) -> BGR float frame."""
    u = t / N
    # background: frozen, darkening + blurring + slow push-in
    bu = ease(min(1, t / 10))
    dark = 1 - 0.8 * bu
    z = 1.0 + 0.06 * u
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
    bg = cv2.warpAffine(bg_full, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    if bu > 0:   # heavy blur via downscale: hides the source video's subtitles and HUD
        d = max(1, int(1 + 23 * bu))
        small = cv2.resize(bg, (W // d, H // d), interpolation=cv2.INTER_AREA)
        bg = cv2.resize(cv2.GaussianBlur(small, (5, 5), 0), (W, H), interpolation=cv2.INTER_CUBIC)
    bg = grade(bg, sat=1.4 - 0.9 * bu) * dark
    bg = bg * np.array([1.0, 0.92, 1.12], np.float32)          # cool tint
    bg = bg * (1 - bu * (1 - VGRAD))                           # crush the lower part (subtitles/HUD)
    out = bg.copy(); a_dummy = np.zeros((H, W), np.float32)
    # main subject: lifts from its spot toward centre, punches up
    lift = ease(min(1, t / 12)); main_pos = home * (1 - lift) + centre * lift
    pop = 1 + 0.2 * math.exp(-max(0, t - 2) / 5) * min(1, t / 2)
    main_s = 1.0 * (1 - lift) + 0.72 * lift
    main_s *= pop
    outline = min(1, max(0, (t - 2) / 4))
    # end: everything spins + zooms into camera
    end_u = max(0, (t - (N - 18)) / 18); e3 = end_u ** 2.2
    spin_all = 540 * e3; zoom_all = 1 + 5.0 * e3
    # clones: emerge at t=10, orbit and spin
    cu = max(0, min(1, (t - 10) / (N - 28)))
    clones = []
    if t > 10:
        r = 400 * ease(min(1, (t - 10) / 12)) * (1 - 0.7 * e3)
        th0 = 2 * math.pi * 1.25 * ease(cu) + math.radians(spin_all)
        for k, L in enumerate((L_red, L_cyan)):
            th = th0 + k * math.pi
            pos = centre + np.array([math.cos(th) * r, math.sin(th) * r * 0.35])
            ang = 720 * ease(cu) * (1 if k else -1) + spin_all
            depth = 0.5 + 0.5 * math.sin(th)                     # 0 = behind the main, 1 = in front
            sc = main_s * (0.62 + 0.3 * depth) * zoom_all
            clones.append((depth, L, pos, sc, ang, 0.9 * min(1, (t - 10) / 5)))
    for c in sorted(clones, key=lambda c: c[0]):
        if c[0] < 0.5: place(out, a_dummy, *c[1:])
    place(out, a_dummy, L_main if outline >= 1 else sprite_layers(outline=outline),
          main_pos, main_s * zoom_all, spin_all * 0.6)
    for c in sorted(clones, key=lambda c: c[0]):
        if c[0] >= 0.5: place(out, a_dummy, *c[1:])
    # impact flash at start, white-out at the end
    if t < 2: out[:] = 255
    elif t < 8: out += (255 - out) * 0.35 * (1 - (t - 2) / 6)
    if end_u > 0.7: out += (255 - out) * ((end_u - 0.7) / 0.3) ** 2 * 0.9
    # RGB split on the pop and on the spin-out
    o = int(16 * max(0, 1 - t / 8) + 22 * e3)
    if o: out[..., 2] = np.roll(out[..., 2], o, 1); out[..., 0] = np.roll(out[..., 0], -o, 1)
    return out

# ---- render the effect with motion blur ----
fx = []
for i in range(N):
    sub = 5 if i > N - 22 or 10 < i < N - 22 else 1
    acc = np.zeros((H, W, 3), np.float32)
    for v in (np.linspace(-0.4, 0.4, sub) if sub > 1 else [0.0]): acc += frame_at(i + v)
    fx.append(np.clip(acc / sub, 0, 255).astype(np.uint8))
    if i % 20 == 0: print(f"fx frame {i}/{N}", flush=True)
cv2.imwrite(f"{WORK}/clone_preview.jpg", cv2.resize(np.hstack([fx[j] for j in np.linspace(0, N - 1, 6).astype(int)]), None, fx=0.25, fy=0.25))

# ---- splice into frames.mp4 (always from the untouched base) ----
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
n = 0; fsz = W * H * 3
while True:
    buf = dec.stdout.read(fsz)
    if len(buf) < fsz: break
    enc.stdin.write(fx[n - f0].tobytes() if f0 <= n < f1 else buf); n += 1
enc.stdin.close(); assert enc.wait() == 0; dec.wait()
json.dump({"size": os.path.getsize(tmp), "shot": SHOT}, open(rec, "w"))
print(f"spliced {N} frames into {tmp} ({n} total); preview: {WORK}/clone_preview.jpg; now run render.py --mux-only")
