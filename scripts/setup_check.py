"""Check that everything phonk-edit needs is installed; print the install command for anything missing.

    python .claude/skills/phonk-edit/scripts/setup_check.py

Exit code 0 = ready to render. Exit code 1 = something required is missing; the list says what to run.
"""
import shutil, subprocess, importlib, os, sys, platform

WIN = platform.system() == "Windows"
MAC = platform.system() == "Darwin"
ok = True

def install(win, mac, linux):
    return win if WIN else mac if MAC else linux

def tool(name, required, how, version_args=("--version",), probe=None):
    global ok
    path = shutil.which(name)
    if not path:
        print(f"[{'MISSING' if required else 'optional'}] {name:10s} -> {how}")
        ok &= not required
        return
    try:
        v = subprocess.run([name, *version_args], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
    except Exception:
        v = "?"
    extra = probe() if probe else ""
    print(f"[ok]      {name:10s} {v[:70]} {extra}")

def ffmpeg_probe():
    global ok
    f = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    missing = [x for x in ("drawtext", "acompressor", "alimiter", "volumedetect") if f" {x} " not in f]
    e = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    if "libx264" not in e: missing.append("libx264")
    if missing:
        ok = False
        return f"\n          !! this ffmpeg build lacks {missing}; install a full 'gpl' build (see references/setup.md)"
    return "(drawtext, libx264 OK)"

print("== command-line tools ==")
tool("ffmpeg", True, install("winget install yt-dlp.FFmpeg   (or: winget install Gyan.FFmpeg)", "brew install ffmpeg", "sudo apt install ffmpeg"),
     ("-version",), ffmpeg_probe)
tool("ffprobe", True, "comes with ffmpeg", ("-version",))
tool("yt-dlp", False, install("winget install yt-dlp.yt-dlp", "brew install yt-dlp", "pipx install yt-dlp"))
tool("deno", False, install("winget install DenoLand.Deno", "brew install deno", "curl -fsSL https://deno.land/install.sh | sh")
     + "   (yt-dlp needs a JS runtime for YouTube)", ("--version",))

print("== python packages ==")
print(f"[ok]      python     {sys.version.split()[0]}" if sys.version_info >= (3, 10) else "[MISSING] python >= 3.10")
for mod, pkg, req in (("numpy", "numpy", True), ("cv2", "opencv-python", True), ("librosa", "librosa", True), ("soundfile", "soundfile", True), ("PIL", "pillow", True)):
    try:
        m = importlib.import_module(mod); print(f"[ok]      {pkg:14s} {getattr(m, '__version__', '?')}")
    except Exception:
        print(f"[{'MISSING' if req else 'optional'}] {pkg:14s} -> python -m pip install {pkg}"); ok &= not req

for mod, pkg in (("rembg", "rembg"), ("onnxruntime", "onnxruntime")):
    try:
        m = importlib.import_module(mod); print(f"[ok]      {pkg:14s} {getattr(m, '__version__', '?')}")
    except Exception:
        print(f"[optional] {pkg:14s} -> python -m pip install {pkg}   (only for the cutout clone transition)")

print("== font ==")
font = install("C:/Windows/Fonts/impact.ttf", "/System/Library/Fonts/Supplemental/Impact.ttf", "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf")
print(f"[ok]      Impact     {font}" if os.path.exists(font) else
      f"[MISSING] Impact font at {font} -> {install('ships with Windows', 'ships with macOS', 'sudo apt install ttf-mscorefonts-installer')}; or set \"font\" in the plan to any bold .ttf")

print("== narration (only for voiceover edits) ==")
print("[ok]      ELEVENLABS_API_KEY is set" if os.environ.get("ELEVENLABS_API_KEY") else
      "[optional] ELEVENLABS_API_KEY not set -> fine if the ElevenLabs MCP connector is connected (/mcp); otherwise set the key")

print("\nREADY" if ok else "\nNOT READY - install the MISSING items above, then re-run")
sys.exit(0 if ok else 1)
