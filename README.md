# phonk-edit

A [Claude Code](https://claude.com/claude-code) skill for making beat-synced **9:16 gaming phonk edits** (1080x1920, 60 fps) from gameplay clips and a music track.

What it does:
- detects the beats and the bass drop in your song
- builds a slow, cold intro, then hard-cuts into fast combat shots on the drop (white flash, shake, zoom punch, RGB split, velocity ramps, punchy grade)
- optional **deep narrator voiceover** (ElevenLabs) with word-synced Impact captions before the drop
- optional **cutout clone-spin transition**: lifts a player out of the frame, with tinted clones orbiting and spinning around them
- optional **other formats**: square "story" edits with a title strip, cinematic letterbox films, kinetic typography, glitch/AMV-style cuts
- **reference analysis**: measures any edit you like (cut rate, BPM, loudness, grade) so it can be copied in structure
- optional clip sourcing: downloads the "most replayed" moments of YouTube videos

Ask Claude for things like *"make a phonk edit of these clips"*, *"wemmbu edit with a narrator intro"*, or type `/phonk-edit`.

---

## Setup

### 1. Install the skill

Clone this repo into a Claude Code skills folder. The folder must be named `phonk-edit`.

**For one project** (recommended; the scripts are called with paths relative to the project root):
```bash
cd your-edits-project
git clone https://github.com/shv63/phonk-edit.git .claude/skills/phonk-edit
```

**For all projects:**
```bash
git clone https://github.com/shv63/phonk-edit.git ~/.claude/skills/phonk-edit
```
> With a global install, the commands in `SKILL.md` refer to `.claude/skills/phonk-edit/...`. Claude adjusts them, but a per-project install is the simplest option.

Restart Claude Code (or start a new session). `phonk-edit` should then appear in the skill list.

### 2. Install the tools

| Tool | Needed for | Windows | macOS | Linux |
|---|---|---|---|---|
| **ffmpeg + ffprobe** (full build with `libx264` and `drawtext`, version 7.1 or newer) | decoding, encoding, captions, audio mix | `winget install yt-dlp.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| **Python 3.10+** | all scripts | `winget install Python.Python.3.14` | `brew install python` | `sudo apt install python3 python3-pip` |
| **Python packages** | rendering, beat detection | `python -m pip install numpy opencv-python librosa soundfile pillow` | same | same |
| **Impact font** | captions | built in | built in | `sudo apt install ttf-mscorefonts-installer` (or set `"font"` in the plan to any bold `.ttf`) |

Optional:

| Tool | Needed for | Install |
|---|---|---|
| **yt-dlp** + **deno** | downloading YouTube footage | `winget install yt-dlp.yt-dlp DenoLand.Deno` · `brew install yt-dlp deno` |
| **rembg** + **onnxruntime** | cutout clone transition (~150 MB; the first run downloads a ~176 MB model) | `python -m pip install rembg onnxruntime` |
| **ElevenLabs** | narrator voiceover | the ElevenLabs MCP connector in Claude, **or** an `ELEVENLABS_API_KEY` environment variable (see below) |

### 3. Check the setup

```bash
python .claude/skills/phonk-edit/scripts/setup_check.py
```
It ends with **READY** or **NOT READY** and prints the install command for each missing item.

### 4. ElevenLabs (only for narration)

Choose one:
- **MCP connector:** connect ElevenLabs in Claude and check it with `/mcp`. No key is needed in your files.
- **API key:** set it as an environment variable. Never put it in a plan file or commit it.
  ```powershell
  # Windows (PowerShell, persistent)
  setx ELEVENLABS_API_KEY "your-key-here"
  ```
  ```bash
  # macOS / Linux
  export ELEVENLABS_API_KEY="your-key-here"   # add to ~/.zshrc or ~/.bashrc
  ```

A narration take costs about 200 credits, and the connector makes 2 takes by default. The skill doesn't call ElevenLabs unless you ask for narration.

---

## Project layout

The skill expects a folder roughly like this (Claude finds the closest match if yours differs):

```
your-edits-project/
├── .claude/skills/phonk-edit/   ← this repo
├── audio/music/                 ← your songs (any format) + library.json from song_library.py
├── work/clips/                  ← gameplay clips (.mp4)
├── audio/                       ← generated narration
└── output/                      ← finished edits
```

## Song library

No music is included; the songs are copyrighted. Put the tracks you own in `audio/music/` and analyse them once:

```bash
python .claude/skills/phonk-edit/scripts/song_library.py audio/music
```

This prints each song's length, BPM and best drop beats, and saves a ready-to-use beats file per song, so Claude can pick and sync a song without re-analysing it. Add songs any time; re-runs only analyse new files. `references/songs.md` lists well-known phonk tracks by mood (aggressive, drift/cowbell, Brazilian funk, melodic) and what each style suits.

## Usage

Just ask Claude, e.g.:
- `make a 20s phonk edit from the clips in work/clips using song.m4a`
- `/phonk-edit wemmbu edit with a deep narrator intro`
- `add the clone spin transition on the mace hit`

### Running the scripts yourself

```bash
# beats + drop candidates (convert .m4a to .wav first; librosa can't read m4a)
ffmpeg -i song.m4a -ar 44100 song.wav
python .claude/skills/phonk-edit/scripts/detect_beats.py song.wav > work/beats.json

# copy and edit the example plan, then render (takes ~5 min for 22 s)
cp .claude/skills/phonk-edit/references/plan-example.json work/plan.json
python .claude/skills/phonk-edit/scripts/render.py work/plan.json

# caption / audio tweaks only (seconds)
python .claude/skills/phonk-edit/scripts/render.py work/plan.json --mux-only

# verify specs, loudness, and write a contact sheet
python .claude/skills/phonk-edit/scripts/check.py output/edit.mp4 <drop_seconds> sheet.jpg

# grab highlight clips from YouTube
python .claude/skills/phonk-edit/scripts/fetch_highlights.py work/clips <video_id> ... --per 4 --len 14
```

## Files

| Path | What it is |
|---|---|
| `SKILL.md` | instructions Claude follows |
| `scripts/render.py` | the renderer (plan JSON → finished mp4) |
| `scripts/detect_beats.py` | BPM, beats and drop candidates for one song |
| `scripts/song_library.py` | analyse a whole music folder once (BPM, beats files, drop beats) |
| `scripts/story_edit.py` | story / cinematic / typography renderer (square, 16:9 or 9:16) |
| `scripts/analyze_edit.py` | measure a reference edit and make a contact sheet |
| `scripts/check.py` | specs, loudness and contact sheet |
| `scripts/fetch_highlights.py` | YouTube most-replayed clip downloader |
| `scripts/cutout.py`, `scripts/clone_fx.py` | cutout clone-spin transition |
| `scripts/setup_check.py` | dependency checker |
| `references/` | example plans, genre recipes, editing notes, ElevenLabs guide, setup details, clip sourcing |

`story_edit.py` looks for its fonts in `C:/Windows/Fonts`, so it has only been tested on Windows.

## Troubleshooting

- **`-/filter_complex` error:** your ffmpeg is older than 7.1. Update it.
- **YouTube download fails (403 / format not available):** update yt-dlp (`yt-dlp -U` or `winget upgrade yt-dlp.yt-dlp`) and make sure deno is installed.
- **Captions show a box instead of `’`:** the font lacks the glyph. Use Impact or another full font.
- **`Format not recognised` on beat detection:** convert the song to `.wav` first.

## Notes

Edits made from other creators' footage are fan edits. Credit the creator when you post, and only use footage and music you have the right to use.
