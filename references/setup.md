# Setup: tools phonk-edit needs

Run the checker first; it prints the exact install command for anything missing:

```
python .claude/skills/phonk-edit/scripts/setup_check.py
```

## Required
| Tool | Used for | Windows | macOS | Linux |
|---|---|---|---|---|
| **ffmpeg + ffprobe** (full "gpl" build with `libx264`, `drawtext`/libfreetype) | decoding clips, encoding, captions, audio mix, checks | `winget install yt-dlp.FFmpeg` (what this machine uses) or `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| **Python ≥ 3.10** | render / beat / check scripts | `winget install Python.Python.3.14` | `brew install python` | `sudo apt install python3 python3-pip` |
| **numpy, opencv-python** | per-frame zoom/shake/blur/grade | `python -m pip install numpy opencv-python` | same | same |
| **librosa, soundfile** | beat + drop detection | `python -m pip install librosa soundfile` | same | same |
| **Impact font** | captions | ships with Windows (`C:/Windows/Fonts/impact.ttf`) | ships with macOS | `sudo apt install ttf-mscorefonts-installer`, or point `"font"` in the plan at any bold .ttf |

One-liner for the Python side:
```
python -m pip install numpy opencv-python librosa soundfile pillow
```

## Optional
| Tool | Used for | Install |
|---|---|---|
| **yt-dlp** | downloading source footage / reading a video's channel + title | `winget install yt-dlp.yt-dlp` · `brew install yt-dlp` · `pipx install yt-dlp` |
| **deno** | JS runtime yt-dlp needs to solve YouTube's player challenge (without it, YouTube downloads fail or only get low formats) | `winget install DenoLand.Deno` · `brew install deno` |
| **rembg + onnxruntime** | cutting a character out of a frame for the clone transition (`cutout.py`). First run downloads the u2net model (~176 MB) to `~/.rembg` | `python -m pip install rembg onnxruntime` |
| **ElevenLabs** | narrator voiceover | either the ElevenLabs MCP connector (check with `/mcp`) **or** an `ELEVENLABS_API_KEY` env var |

Keep yt-dlp current (`winget upgrade yt-dlp.yt-dlp` / `yt-dlp -U` for the standalone build): YouTube changes
break old versions every few weeks. When downloads suddenly fail with 403s or "Requested format is not available",
update first.

## Versions this skill was built and tested with (Dec 2026, Windows 11)
ffmpeg N-126374 (yt-dlp.FFmpeg build) · yt-dlp 2026.08.19 · deno 2.9.6 · Python 3.14.7 ·
numpy 2.5.5 · opencv-python 5.1.0 · librosa 1.0.1 · soundfile 0.14.0 · rembg 2.0.88 · onnxruntime 1.32.0

## Version gotchas
- Recent ffmpeg removed `-filter_complex_script`; render.py uses `-/filter_complex <file>` (needs ffmpeg ≥ 7.1).
  On an older ffmpeg, swap it back.
- drawtext `%{pts:d}` text expansion fails on this build; don't use it for contact-sheet labels.
- On Windows, Python's default file encoding is cp1252: use `open(p, "w", encoding="utf-8")` when writing
  skill or plan files, or a stray `−` truncates the file.
- librosa/soundfile can't open `.m4a` ("Format not recognised"). Convert first:
  `ffmpeg -i song.m4a -ar 44100 song.wav`, then run detect_beats.py on the wav.
