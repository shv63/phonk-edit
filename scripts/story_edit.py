"""Story / "IT TOOK ..." edit renderer: the square 1:1 creator style seen in the Unstable SMP shorts.

    python story_edit.py plan.json            # render frames + mux
    python story_edit.py plan.json --mux-only # only re-run the audio mux

What it makes (details and why in references/story-edit-style.md):
  * a persistent white title strip on top with black bold text ("IT TOOK", "JUST BE THE HONOURED ONE")
  * one coloured, glowing caption per shot that builds a sentence ("A COMBAT MASTER", "THE BIGGEST BIRD", ...)
  * every cut on a beat, a punch-zoom + shake + flash + RGB-split on each cut, slow push-in between
  * per-shot colour tint (purple / red / green / ...), optional quote-card cutaways (paper card that
    double-exposes over the footage), a blinking channel watermark, square canvas by default

Plan (see references/story-plan-example.json):
  song, song_start_beat, beats_json, beats_step (2 = half-time), clips_dir, work_dir, output, fps, size [W,H]
  title: "IT TOOK"  or  [[shot_index, "TEXT"], ...] to change the strip text mid-edit
  title_h: strip height as a fraction of H (default 0.105); title_font (default impact)
  watermark: "CHANNEL"      grade: {contrast, saturation, brightness}      end_fade: seconds (default 0.4)
  letterbox: 2.39 (black bars, cinematic; no title strip)   caption_style: default text style
  grade: {preset: teal_orange|red_noir|warm_film|cold|neon|bw, contrast, saturation, brightness, mult, shadow, high, lift, vignette, grain}
  grain: 0.03 (film grain amount)
  shots: [{clip: "name:start_s" (omit for a typography card with bg), bg: "black|white|#hex", beats: 2,
           text: "A COMBAT MASTER", color: "#ff3030", style: "glow|big|poetry|lower_third", tint: "purple",
           fx: "hit|glitch|flash|calm|none", speed: 1.0, ramp: "fast_slow_fast|slow_fast|fast_slow|[speeds]",
           push: 0.10, zoom: "in"|"out", pos: 0.55, card: {text, head?, head_color?}}]
"""
import subprocess, json, math, sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

plan = json.load(open(sys.argv[1], encoding="utf-8"))
MUX_ONLY = "--mux-only" in sys.argv
FPS = plan.get("fps", 60); W, H = plan.get("size", [1080, 1080])
WORK = plan["work_dir"]; os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.dirname(plan["output"]) or ".", exist_ok=True)
CLIPS = plan["clips_dir"]; SONG = plan["song"]
beats_all = json.load(open(plan["beats_json"]))["beats"][::plan.get("beats_step", 1)]
S0 = plan.get("song_start_beat", 0); T0 = beats_all[S0]
shots = plan["shots"]
cum = np.cumsum([0] + [s["beats"] for s in shots])
T = [beats_all[S0 + int(c)] - T0 for c in cum]; F = [round(t * FPS) for t in T]; N = len(shots)
END = F[-1] / FPS
LB = plan.get("letterbox")                                         # e.g. 2.39: black bars top/bottom (cinematic)
if LB: BAR = 0; CH = int(W / LB) // 2 * 2; TOP = (H - CH) // 4 * 2   # content centred between the bars
else:  BAR = int(H * plan.get("title_h", 0.105)) // 2 * 2 if plan.get("title") else 0; CH = H - BAR; TOP = BAR
tmp = f"{WORK}/frames.mp4"
FONTS = "C:/Windows/Fonts/"

def font(name, size):
    for n in (name, "impact.ttf", "arialbd.ttf"):
        try: return ImageFont.truetype(FONTS + n, size)
        except OSError: pass
    return ImageFont.load_default()

def clip_path(name):
    p = os.path.join(CLIPS, name)
    return p if os.path.splitext(p)[1] else p + ".mp4"

def duration(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)

def hexcol(c):
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

NAMED = {"black": "#000000", "white": "#ffffff", "red": "#ff2a2a", "purple": "#b44cff", "cyan": "#35e6ff", "green": "#3dff5a",
         "gold": "#ffd84a", "yellow": "#fff27a", "pink": "#ff5ad2", "orange": "#ff8a1f"}
TINT = {"purple": (1.30, 0.80, 1.05), "red": (0.75, 0.85, 1.35), "green": (0.85, 1.25, 0.85),
        "blue": (1.35, 0.95, 0.75), "gold": (0.70, 1.0, 1.35), "none": (1, 1, 1)}   # BGR multipliers

def text_layer(text, color, pos, style="glow"):
    """RGBA float layer (H x W). styles: glow (coloured, stroked, glowing) | big (huge Impact, typography cards)
    | poetry (small soft caption for cinematic edits) | lower_third ('NAME|subtitle' plate bottom-left)."""
    if style in ("poetry", "lower_third", "big"): return styled_text(text, color, pos, style)
    col = hexcol(NAMED.get(color, color)); size = int(H * 0.085)
    f = font("seguibl.ttf", size)
    while f.getlength(text) > W * 0.90 and size > 24: size -= 3; f = font("seguibl.ttf", size)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tw = f.getlength(text); xy = ((W - tw) / 2, H * pos - size / 2)
    d.text(xy, text, font=f, fill=col + (255,), stroke_width=max(3, size // 14), stroke_fill=(0, 0, 0, 255))
    a = np.array(im).astype(np.float32) / 255
    glow = cv2.GaussianBlur(a[..., 3], (0, 0), size * 0.22)[..., None] * np.array(col, np.float32) / 255 * 1.6
    rgb = a[..., :3] * a[..., 3:4] + np.clip(glow, 0, 1) * (1 - a[..., 3:4])
    alpha = np.clip(a[..., 3:4] + np.clip(glow.max(-1, keepdims=True), 0, 1) * 0.9, 0, 1)
    return (rgb[..., ::-1] * 255).copy(), alpha                          # BGR 0-255 + alpha

def styled_text(text, color, pos, style):
    col = hexcol(NAMED.get(color, color)); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if style == "poetry":
        size = int(H * 0.034); f = font("segoeui.ttf", size)
        while f.getlength(text) > W * 0.86 and size > 14: size -= 2; f = font("segoeui.ttf", size)
        d.text((W / 2 + 2, H * pos + 2), text, font=f, fill=(0, 0, 0, 200), anchor="mm")
        d.text((W / 2, H * pos), text, font=f, fill=col + (255,), anchor="mm")
    elif style == "lower_third":
        name, _, sub = text.partition("|"); s1 = int(H * 0.05); s2 = int(H * 0.028)
        f1, f2 = font("impact.ttf", s1), font("arialbd.ttf", s2); x0 = W * 0.06; y0 = H * pos
        w_ = max(f1.getlength(name), f2.getlength(sub)) + W * 0.04
        d.rectangle([x0 - W * 0.02, y0 - s1 * 1.1, x0 + w_, y0 + s2 * 1.6], fill=(0, 0, 0, 150))
        d.rectangle([x0 - W * 0.02, y0 - s1 * 1.1, x0 - W * 0.012, y0 + s2 * 1.6], fill=col + (255,))
        d.text((x0, y0 - s1 * 0.95), name, font=f1, fill=(255, 255, 255, 255)); d.text((x0, y0 + s2 * 0.1), sub, font=f2, fill=col + (255,))
    else:  # big
        size = int(H * 0.16); f = font("impact.ttf", size)
        while f.getlength(text) > W * 0.9 and size > 30: size -= 4; f = font("impact.ttf", size)
        d.text((W / 2, H * pos), text, font=f, fill=col + (255,), anchor="mm")
    a = np.array(im).astype(np.float32) / 255
    return (a[..., 2::-1] * 255).copy(), a[..., 3:4]

def title_strip(text):
    im = Image.new("RGB", (W, BAR), (255, 255, 255)); d = ImageDraw.Draw(im)
    size = int(BAR * 0.78); f = font(plan.get("title_font", "impact.ttf"), size)
    while f.getlength(text) > W * 0.94 and size > 20: size -= 2; f = font(plan.get("title_font", "impact.ttf"), size)
    d.text(((W - f.getlength(text)) / 2, BAR / 2), text, font=f, fill=(8, 8, 8), anchor="lm")
    return np.array(im)[..., ::-1].copy()

def quote_card(c):
    """Paper-white quote card (double-exposed over footage). Optional pixel 'head' on a dark silhouette."""
    rng = np.random.default_rng(7)
    base = np.full((CH, W), 236, np.float32) + rng.normal(0, 5, (CH, W))
    yy, xx = np.mgrid[0:CH, 0:W]; r = ((xx - W / 2) / W) ** 2 + ((yy - CH / 2) / CH) ** 2
    base *= (1 - 0.55 * np.clip(r - 0.08, 0, 1)); im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im)
    if c.get("head", True):
        hs = int(W * 0.22); hx, hy = int(W * 0.66), int(CH * 0.10)
        d.polygon([(hx - hs * .9, CH), (hx - hs * .25, hy + hs * 1.05), (hx + hs * 1.25, hy + hs * 1.05), (hx + hs * 1.9, CH)], fill=(14, 14, 14))
        hc = hexcol(c.get("head_color", "#5b2fbf")); d.rectangle([hx, hy, hx + hs, hy + hs], fill=hc)
        e = hs // 6; d.rectangle([hx + e, hy + e * 2, hx + e * 2, hy + e * 3], fill=(10, 10, 10))
        d.rectangle([hx + e * 4, hy + e * 2, hx + e * 5, hy + e * 3], fill=(10, 10, 10)); d.rectangle([hx + e * 2, hy + e * 4, hx + e * 4, hy + e * 4 + e // 2], fill=(10, 10, 10))
    size = int(CH * 0.095); f = font("timesbi.ttf", size); words = c["text"].split(); lines, cur = [], ""
    maxw = W * (0.50 if c.get("head", True) else 0.8)
    for w_ in words:
        if f.getlength((cur + " " + w_).strip()) > maxw and cur: lines.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    lines.append(cur)
    y = CH * 0.12 if c.get("head", True) else CH * 0.5 - len(lines) * size * 0.6
    for ln in lines:
        d.text((W * 0.06, y), ln, font=f, fill=(10, 10, 10)); y += size * 1.12
    return np.array(im)[..., ::-1].astype(np.float32)

PRESETS = {   # colour looks seen in the reference edits (BGR multipliers / tints)
    "teal_orange": {"saturation": 1.15, "contrast": 1.12, "shadow": (22, 14, -8), "high": (-10, 6, 22)},
    "red_noir":    {"saturation": 0.6, "contrast": 1.3, "brightness": -0.05, "mult": (0.85, 0.9, 1.18), "vignette": 0.6},
    "warm_film":   {"saturation": 1.05, "contrast": 1.04, "mult": (0.94, 1.0, 1.07), "lift": 10, "grain": 0.035, "vignette": 0.25},
    "cold":        {"saturation": 0.8, "contrast": 1.15, "mult": (1.12, 1.0, 0.9), "vignette": 0.4},
    "neon":        {"saturation": 1.6, "contrast": 1.25, "shadow": (20, -10, 16), "high": (16, 8, -6)},
    "bw":          {"saturation": 0.0, "contrast": 1.3, "vignette": 0.45},
    "none":        {}}

def ramp_curve(spec, n):
    """Source speed per output frame. 'fast_slow_fast' | 'slow_fast' | 'fast_slow' | [a, b, ...] linear keys."""
    u = (np.arange(n) + .5) / n
    if spec == "fast_slow_fast": return 0.45 + 2.0 * np.abs(2 * u - 1) ** 2.5
    if spec == "slow_fast": return 0.25 + 2.2 * u ** 2
    if spec == "fast_slow": return 0.25 + 2.2 * (1 - u) ** 2
    return np.interp(u, np.linspace(0, 1, len(spec)), spec)

def warp(img, z, dx, dy, a):
    M = cv2.getRotationMatrix2D((W / 2, CH / 2), a, z); M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, CH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

if not MUX_ONLY:
    titles = plan.get("title", "")
    titles = [] if not titles else ([[0, titles]] if isinstance(titles, str) else sorted(titles))
    strips = {t: title_strip(txt) for t, txt in titles}
    G = {**PRESETS.get(plan.get("grade", {}).get("preset", "none"), {}), **plan.get("grade", {})}
    GC, GS, GB = G.get("contrast", 1.15), G.get("saturation", 1.25), G.get("brightness", 0.0)
    GMULT = np.array(G.get("mult", (1, 1, 1)), np.float32); GSH = np.array(G.get("shadow", (0, 0, 0)), np.float32)
    GHI = np.array(G.get("high", (0, 0, 0)), np.float32); GLIFT = G.get("lift", 0); GVIG = G.get("vignette", 0.35)
    GRAIN = plan.get("grain", G.get("grain", 0)); rng_g = np.random.default_rng(3)
    grain_bank = [rng_g.normal(0, 255 * GRAIN, (CH, W, 1)).astype(np.float32) for _ in range(6)] if GRAIN else []
    y_, x_ = np.mgrid[0:CH, 0:W]; r2 = ((x_ - W / 2) / W) ** 2 * 2 + ((y_ - CH / 2) / CH) ** 2 * 2
    vig = (1 - GVIG * np.clip(r2 - 0.12, 0, 1)).astype(np.float32)[..., None]
    wm = plan.get("watermark"); wmf = font("impact.ttf", int(H * 0.034)) if wm else None
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    wm_layer = None
    if wm:
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((W / 2, H - H * 0.045), wm, font=wmf, fill=(255, 255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 255))
        a = np.array(im).astype(np.float32) / 255; wm_layer = (a[..., 2::-1] * 255, a[..., 3:4])
    for i, s in enumerate(shots):
        fr = F[i + 1] - F[i]; D = fr / FPS
        spd = ramp_curve(s["ramp"], fr) if s.get("ramp") else np.full(fr, s.get("speed", 1.0))
        qpos = np.concatenate([[0], np.cumsum(spd)[:-1]])                  # source frame index per output frame
        if s.get("clip"):
            name, ss = s["clip"].rsplit(":", 1); need = qpos[-1] / FPS + 0.4; cp = clip_path(name)
            ss = max(0, min(float(ss), duration(cp) - need))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", cp, "-t", str(need), "-an", "-vf",
                                  (plan["src_vf"] + "," if plan.get("src_vf") else "") + f"fps={FPS},scale={W}:{CH}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{CH},unsharp=5:5:0.6",
                                  "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
            src = np.frombuffer(raw, np.uint8).reshape(-1, CH, W, 3)
        else:                                                              # typography card: solid background
            bg = hexcol(NAMED.get(s.get("bg", "black"), s.get("bg", "#000000")) if s.get("bg", "black") != "black" else "#000000")
            src = np.tile(np.array(bg[::-1], np.uint8), (2, CH, W, 1))
        mult = np.array(TINT.get(s.get("tint", "none"), (1, 1, 1)), np.float32) ** s.get("tint_amt", 0.55)
        fx = s.get("fx", "hit"); hit = fx in ("hit", "glitch"); flash = fx in ("hit", "glitch", "flash"); zdir = -1 if s.get("zoom") == "out" else 1
        push = s.get("push", 0.10)
        tstyle = s.get("style", plan.get("caption_style", "big" if not s.get("clip") else "glow"))
        defpos = {"poetry": (TOP + CH + (H - TOP - CH) / 2) / H if H - TOP - CH > H * 0.08 else 0.92, "lower_third": 0.86, "big": 0.5}.get(tstyle, 0.55)
        tpos = s.get("pos", defpos)
        tcol = s.get("color", ("white" if s.get("bg", "black") == "black" else "black") if not s.get("clip") else "white")
        layer = text_layer(s["text"], tcol, tpos, tstyle) if s.get("text") else None
        card = quote_card(s["card"]) if s.get("card") else None
        strip = strips[max(t for t in strips if t <= i)] if strips else None
        for k in range(fr):
            t = k / FPS; p = k / max(fr - 1, 1)
            q = min(qpos[k], len(src) - 1); j = int(q); w = q - j
            img = src[j] if w < 0.05 or j + 1 >= len(src) else cv2.addWeighted(src[j], 1 - w, src[j + 1], w, 0)
            e = math.exp(-t * 10) if hit else 0
            z = 1.04 + push * (p if zdir > 0 else 1 - p) + 0.14 * e
            dx = 22 * e * math.sin(t * 85); dy = 22 * e * math.cos(t * 67); ang = 1.2 * e * math.sin(t * 55)
            f = warp(img.astype(np.float32), z, dx, dy, ang)
            g = f @ np.array([.114, .587, .299], np.float32)
            f = g[..., None] + (f - g[..., None]) * GS; f = (f - 128) * GC + 128 + GB * 255 + GLIFT
            lum = (g / 255)[..., None]; f = f + GSH * (1 - lum) + GHI * lum
            f = np.clip(f * mult * GMULT * vig, 0, 255)
            if grain_bank: f = f + grain_bank[k % 6]
            if card is not None:                                          # paper card double-exposure
                ca = 0.8 * min(1, k / 6) * min(1, (fr - 1 - k) / 6 + 0.001)
                f = f * (1 - ca) + card * ca
            if flash and k < 3: f += (255 - f) * 0.30 * (1 - k / 3)       # flash on the cut
            if fx == "glitch" and k < 8:                                  # horizontal slice tears
                gr = np.random.default_rng(i * 100 + k)
                for _ in range(6):
                    y0 = int(gr.integers(0, CH - 20)); hh = int(gr.integers(6, 40)); f[y0:y0 + hh] = np.roll(f[y0:y0 + hh], int(gr.integers(-60, 60)), 1)
            if hit and k < 6:                                             # RGB split on the cut
                o = int(10 * (1 - k / 6))
                if o: f[..., 2] = np.roll(f[..., 2], o, 1); f[..., 0] = np.roll(f[..., 0], -o, 1)
            out = np.zeros((H, W, 3), np.float32); out[TOP:TOP + CH] = f
            if strip is not None: out[:BAR] = strip
            if layer is not None:
                rgb, al = layer
                if tstyle in ("poetry", "lower_third"):                   # soft fade in / out
                    al = al * min(1, (k + 1) / 12) * min(1, (fr - k) / 12)
                elif k < 6:                                               # pop-in: scale 1.25 -> 1, fade in
                    sc = 1.25 - 0.25 * (k + 1) / 6; M = cv2.getRotationMatrix2D((W / 2, H * tpos), 0, sc)
                    rgb = cv2.warpAffine(rgb, M, (W, H)); al = cv2.warpAffine(al, M, (W, H))[..., None]
                    al = al * ((k + 1) / 6)
                out = out * (1 - al) + rgb * al
                if strip is not None: out[:BAR] = strip
            if wm_layer is not None:
                bl = 0.35 + 0.35 * (0.5 + 0.5 * math.sin((i * 1.7 + t) * 5))
                out = out * (1 - wm_layer[1] * bl) + wm_layer[0][..., ::-1][..., ::-1] * wm_layer[1] * bl
            if i == 0 and k < 10: out[TOP:TOP + CH] *= k / 10
            enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
        print(f"shot {i+1}/{N}", flush=True)
    enc.stdin.close(); assert enc.wait() == 0

fade = plan.get("end_fade", 0.4)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ss", str(T0), "-i", SONG, "-filter_complex",
                f"[1:a]aresample=48000,atrim=0:{END},alimiter=limit=0.95:level=false,afade=t=out:st={END-fade}:d={fade}[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str(END), "-movflags", "+faststart", plan["output"]], check=True)
print(f"done: {plan['output']}  shots={N} end={END:.2f}s")
