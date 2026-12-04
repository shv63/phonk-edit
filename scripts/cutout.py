"""Cut a character out of one video frame, for clone_fx.py.

    python cutout.py <video.mp4|frame.png> <time_s> <out_dir> --box X0 Y0 X1 Y1 [--add "x,y x,y x,y ..."]...

  --box   region around the subject in SOURCE pixels (look at a full-res frame first). Keep burned-in
          subtitles, facecams and HUD outside it; cut the subject at the waist if you must.
  --add   polygon (source pixels) that is definitely subject, for parts the models miss. Repeatable.
          A Minecraft head is a box: four corners are enough.

Writes to out_dir:
  frame.png    the source frame
  mask.png     same size as frame, white = subject  (feed both to clone_fx.py)
  preview.png  the crop with the background painted green: Read it and check head, arms, held item
  grid.png     3x zoom of the crop with a 10 px grid labelled in source coordinates, for --add corners

How: rembg (u2net) gives a first mask, OpenCV GrabCut refines it inside the box using that mask as the
seed, --add polygons are forced in, and only the largest blob is kept. rembg alone tends to drop parts
that match the background (a grey iron helmet on a grey stone wall); that is what --add is for.
Requires: python -m pip install rembg onnxruntime  (first run downloads the ~176 MB u2net model).
"""
import os, subprocess, sys
import cv2, numpy as np

args = sys.argv[1:]
def pop(name, n):
    out = []
    while name in args:
        i = args.index(name); out.append(args[i + 1:i + 1 + n]); del args[i:i + 1 + n]
    return out
box = pop("--box", 4); adds = pop("--add", 1)
if len(args) != 3 or len(box) != 1:
    sys.exit(__doc__)
SRC, ST, OUT = args[0], float(args[1]), args[2]
X0, Y0, X1, Y1 = map(int, box[0])
polys = [np.array([[int(v) for v in p.split(",")] for p in a[0].split()], np.int32) for a in adds]
os.makedirs(OUT, exist_ok=True)

if SRC.lower().endswith((".png", ".jpg")):
    frame = cv2.imread(SRC)
else:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ST), "-i", SRC, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True, check=True).stdout
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
H, W = frame.shape[:2]
X0, Y0, X1, Y1 = max(0, X0), max(0, Y0), min(W, X1), min(H, Y1)
cv2.imwrite(f"{OUT}/frame.png", frame)
crop = frame[Y0:Y1, X0:X1]; ch, cw = crop.shape[:2]

# 1. rembg first guess
try:
    from rembg import remove, new_session
except ImportError:
    sys.exit("rembg missing: python -m pip install rembg onnxruntime")
from PIL import Image
rgba = remove(Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), session=new_session("u2net"))
u = np.array(rgba)[..., 3]

# 2. GrabCut seeded by it, with the forced polygons as sure foreground
local = [p - [X0, Y0] for p in polys]
gc = np.full((ch, cw), cv2.GC_PR_BGD, np.uint8)
gc[:2, :] = gc[:, :2] = gc[:, -2:] = cv2.GC_BGD      # box edges are background (bottom edge may cut the subject)
gc[u > 30] = cv2.GC_PR_FGD; gc[u > 200] = cv2.GC_FGD
for p in local: cv2.fillPoly(gc, [p], cv2.GC_FGD)
if (gc == cv2.GC_FGD).any() or (gc == cv2.GC_PR_FGD).any():
    bgm, fgm = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(crop, gc, None, bgm, fgm, 8, cv2.GC_INIT_WITH_MASK)
m = np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
for p in local: cv2.fillPoly(m, [p], 255)

# 3. keep the biggest blob, close holes, soften the edge
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
if n > 1: m = np.where(lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
m = cv2.GaussianBlur(m, (3, 3), 0)
full = np.zeros((H, W), np.uint8); full[Y0:Y1, X0:X1] = m
cv2.imwrite(f"{OUT}/mask.png", full)

prev = crop.copy(); prev[m < 128] = (0, 200, 0); cv2.imwrite(f"{OUT}/preview.png", prev)
z = cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
for gx in range((X0 // 10 + 1) * 10, X1, 10):
    major = gx % 50 == 0; x = (gx - X0) * 3
    cv2.line(z, (x, 0), (x, z.shape[0]), (0, 255, 255) if major else (90, 90, 90), 1)
    if major: cv2.putText(z, str(gx), (x + 2, 12), 0, 0.4, (0, 255, 255), 1)
for gy in range((Y0 // 10 + 1) * 10, Y1, 10):
    major = gy % 50 == 0; y = (gy - Y0) * 3
    cv2.line(z, (0, y), (z.shape[1], y), (0, 255, 255) if major else (90, 90, 90), 1)
    if major: cv2.putText(z, str(gy), (2, y + 12), 0, 0.4, (0, 255, 255), 1)
cv2.imwrite(f"{OUT}/grid.png", z)
print(f"frame {W}x{H}; subject {int((m > 128).sum())} px; wrote {OUT}/frame.png mask.png preview.png grid.png")
