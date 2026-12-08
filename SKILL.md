---
name: phonk-edit
description: Make beat-synced 9:16 (1080x1920, 60fps) gaming phonk edits from gameplay clips and a music track. Includes an optional deep ElevenLabs narrator buildup with word-synced captions, then a hard bass drop into fast combat cuts with flash, shake, zoom punch, velocity ramps and a punchy grade. Also makes other genres on request (cinematic letterbox travel/car/product films, kinetic typography, sports tributes, CMV/AMV glitch edits) and analyses reference edits. Also makes the square "story" style seen in creator Shorts (white title strip like "IT TOOK", one coloured caption per shot, manga quote cards). Use this whenever the user wants a phonk edit, Minecraft / SMP / PvP / Fortnite montage, a creator edit ("wemmbu edit", "parrot edit"), TikTok/Shorts/Reels gaming edit, "edit to the beat", narrator or voiceover intro before a drop, cutting a player out of the frame with spinning clones as a transition, or types /phonk-edit, even if they only describe the vibe ("make a hype edit of these clips").
compatibility: Requires ffmpeg/ffprobe (gpl build with libx264 + drawtext), Python 3.10+ with numpy, opencv-python, librosa, soundfile, pillow, and a bold font (Impact). Optional - yt-dlp + deno for downloading YouTube footage, ElevenLabs (MCP connector or ELEVENLABS_API_KEY) for narration, rembg + onnxruntime for the cutout clone transition. Run scripts/setup_check.py to verify.
---

# Gaming phonk edit

The full rendering pipeline is in
`scripts/`. Reuse it rather than rebuilding effects from scratch: the effect maths is already tuned. Your
work is the plan (which beats, which clips, what text), the narration, and checking the result.

Files in this skill:
- `scripts/setup_check.py`: checks every required tool and prints the install command for anything missing.
- `scripts/fetch_highlights.py <out_dir> <ids...>`: downloads the most-replayed moments of YouTube videos as clips.
- `scripts/detect_beats.py <audio>`: prints `{bpm, beats[], drops[]}` (librosa). Save it to a json.
- `scripts/song_library.py <music_dir>`: analyses every song in a folder once: BPM (half-time aware),
  a ready beats json per song, and ranked drop candidates as beat indices. Writes `library.json`.
- `scripts/render.py plan.json [--mux-only]`: renders the edit from a plan.
- `scripts/check.py <video> <drop_s> <sheet.jpg>`: specs, loudness per section, contact sheet.
- `scripts/cutout.py <video> <t> <out_dir> --box ...`: cuts a character out of one frame (rembg + GrabCut).
- `scripts/clone_fx.py <plan> <shot> <frame.png> <mask.png>`: the cutout clone-spin transition (section 5b).
- `scripts/story_edit.py plan.json`: the square "IT TOOK …" story-edit renderer (section 5c).
- `references/story-edit-style.md` + `references/story-plan-example.json`: analysis of 8 creator Shorts and a working plan.
- `scripts/analyze_edit.py <url|file>`: measure any reference edit (cuts/s, shot length, BPM, loudness, bars, grade, bass jumps, contact sheet).
- `references/edit-genres.md`: 19 edits across 14 genres (car, anime, travel, product, nature, sports, typography, GTA/CS/valorant) with measured stats and recipes; plans `story-plan-cinematic.json`, `story-plan-typography.json`.
- `references/plan-example.json`: a complete, known-good plan (with narration). Copy it and edit.
- `references/editing-patterns.md`: why the cuts, ramps, grade and text look the way they do. Read
  it before you change effect parameters, and summarise it when a user asks for "research first".
- `references/elevenlabs-voiceover.md`: voice choice, prompt, credits, word timestamps.
- `references/setup.md`: what to install on Windows/macOS/Linux, tested versions, version gotchas.
- `references/songs.md`: picking a track by style, well-known phonk tracks by mood, posting/copyright.
- `references/sourcing-clips.md`: yt-dlp recipes (creator's video list, channel lookup, section downloads), Medal clips.

## 0. Setup (first use on a machine, or when a command is "not found")
Run `python .claude/skills/phonk-edit/scripts/setup_check.py`. It ends in READY or NOT READY, with the
install command for each missing piece. Required:
- ffmpeg/ffprobe: `winget install yt-dlp.FFmpeg`, `brew install ffmpeg` or `apt install ffmpeg`
- Python packages: `python -m pip install numpy opencv-python librosa soundfile pillow`
- the Impact font (built into Windows and macOS)

Optional:
- yt-dlp and deno, only if you need to download footage: `winget install yt-dlp.yt-dlp DenoLand.Deno`
- ElevenLabs, only for narration
- rembg and onnxruntime, only for the cutout clone transition: `python -m pip install rembg onnxruntime`
  (~150 MB, and the first run downloads a ~176 MB model)

Installing software changes the user's machine, so tell the user what you're about to install and get an
OK before you run it, rather than installing silently. Details and other platforms: `references/setup.md`.

## 1. Find the inputs (they are often not where the prompt says)
Prompts name `clips/` and `audio/phonk.mp3`, but the material is often somewhere else. Look in:
- clips: `work/clips/<youtubeId>_<n>.mp4` (~14 s highlight cuts from fetch_highlights.py), any other
  folder of `.mp4`s in the project, and raw recordings in `~/Videos/Medal/Clips/<Game>/`
- music: audio files in the project root, `audio/` or `audio/music/` (with a `library.json` if
  song_library.py has run), plus any `song.wav` / `beats.json` already in `work/`
- no song given: suggest one from `library.json` that fits the mood (styles in `references/songs.md`)

No usable footage for the request (e.g. a creator with no clips yet)? Fetch it with
`scripts/fetch_highlights.py`; see `references/sourcing-clips.md`.

If the named paths are missing, use the closest match and say so in the final answer. Ask only when
nothing plausible exists. Check that the song is actually phonk; if you used a different genre, say so.

**Creator-specific edits** (e.g. "wemmbu edit"): work out which clips are that creator's. The clip file
names start with the YouTube id, so
`yt-dlp --no-warnings --skip-download --print "%(channel)s | %(title)s" -- <id>` tells you the channel.
Known so far:
- Wemmbu: `f_aRA-KcTQs` (The LAW), `5hG_nAYEC2g` (Saved the World's Largest Server), `Ytm8WiQLNZA` (Destroyed an Entire Civilization)
- Parrot: `bHxLy6Qza3M`, `NT2Is90lFoI`, `2WusTNLmBpE`, `FW095YeIhmU`
- Technoblade: own channel `PPtJDKCkGs4`, `vAACnDkKqFo`, `BLfzlwgxs00`, `09CeBwGbCeg`. Fan clips of the
  Dream SMP execution: `PBc2PZ98938` (pickaxe line, his voice at 0.16–2.9 s, 480p), `OlOT17YkJPA` (anvil
  ~114.5 s, totem pop ~117 s), `Kws8qIBG2Ak` (both POVs; Technoblade in view from Quackity's side at ~76 s).
  He died in 2022, so these edits are tributes; keep the tone respectful.

A creator's own videos are first-person, so the creator is almost never in frame. For a shot of the
creator (or a cutout), look for another player's POV of the same event ("<event> both POV", "<other
player> POV").

## 2. Beats and the drop
If the song's folder has a `library.json` (from `song_library.py`), use its `beats_json` and drop
candidates; otherwise run `song_library.py` on the folder (it saves the work for next time) or
`detect_beats.py` on the one file. Detected drops are candidates;
choose the drop by ear and by beat index. A big energy change on a bar line (every 4 beats from the first
downbeat) is usually it. In the example, the drop is beat 23 (11.98 s) and beat 45 (22.20 s) ends a 22 s
edit. Edit length = `beats[last] − song_start`, so pick the end beat to hit the requested duration
(default ~22 s if the user doesn't say).

Fast phonk often detects double-time (e.g. METAMORPHOSIS reads 172 BPM). 1-beat cuts at 0.35 s are too
frantic, so write a half-time beats file (`beats[0::2]`) and use beat indices on that. To find the drop,
print RMS and <120 Hz energy per 0.5 s: the drop is where the bass jumps 30–40 dB.

## 3. Shot list
Look before you pick. One sheet per clip at 1 frame/s makes timestamps easy to read: tile index = second.

```
ffmpeg -i clip.mp4 -vf "fps=1,crop=ih*9/16:ih,scale=150:266,tile=14x1" -frames:v 1 sheet.jpg
```

Don't burn timestamps in with drawtext `%{pts:d}`; this ffmpeg build rejects it.
- Intro shots: tense, slow, atmospheric (dark castles, tunnels, standoffs, armies waiting, flyovers).
  One per `intro_cuts` segment (~4 beats each).
- Drop shots: the strongest hit for the drop itself (an explosion or mace slam is ideal), then combos,
  army clashes, crystal/mace/totem moments, betrayals. One per `drop_steps` entry: mostly 1 beat, a
  2-beat step every 3–4 cuts (2-beat shots get the fast-slow-fast ramp). The second-to-last shot gets a
  slow-mo dip, and the last should be a big payoff (e.g. a mace dive).
- Shot format is `"clipname:start_seconds"`. Skip inventory/crafting screens and menus. Reused clips
  need different start times.

## 4. Narration (only when asked)
Follow `references/elevenlabs-voiceover.md`. Key points:
- Write 3–4 punchy lines that fit the clips. Narration must end ~0.3–0.5 s before the drop: 4 short
  lines with `[long pause]` tags take ~10.5 s, so set `offset` = drop − VO length − 0.4.
- Without `ELEVENLABS_API_KEY`, use the ElevenLabs MCP connector. Its status result gives per-word
  timestamps, so captions can sync to the exact word, not just the phrase.
- It costs credits (~200 per take, 2 takes by default). One generation call only; never retry by calling again.
- Save to `audio/narrator_<edit>.mp3`, not `audio/narrator.mp3`: another edit's plan already points at that file.
- To mix in a creator's real voice line (e.g. a famous quote), cut it from a clip with ffmpeg, level it
  to the narrator (stream audio is often ~8 dB louder; `volume=-6dB,highpass=f=90`), and build ONE
  composite file with `adelay` per segment. Caption times are then times in that composite file.
  Word timings for a YouTube clip are free: `yt-dlp --skip-download --write-auto-subs --sub-langs en
  --sub-format json3` (gives per-word offsets; YouTube rate-limits this with HTTP 429 after a few calls).
  ElevenLabs transcription works too but cost 333 credits for 24 s; tell the user before using it.
- No narration requested: delete the `narration` block from the plan and spend no credits. The music
  then dips only `buildup_db` (-6 dB) before the swell, not the -18 dB narration duck.

## 5. Render
1. Write `<work_dir>/plan.json` from the example: shots, beats, narration phrases. Split caption
   lines at ~16 characters so they fit 1080 px at fontsize 112.
2. Run `python .claude/skills/phonk-edit/scripts/render.py <plan>` in the background. Frame rendering
   with motion blur takes ~5 min for 22 s at 60 fps. Don't pipe it through `tail`; the per-shot lines are
   your progress readout.
3. For text or audio fixes, use `--mux-only`. It reuses `frames.mp4` and finishes in seconds.

Known gotchas this pipeline already handles. Keep them if you modify it:
- This ffmpeg build rejects `-filter_complex_script`; use `-/filter_complex <file>`.
- drawtext on Windows needs the font path as `C\:/Windows/Fonts/impact.ttf` inside quotes.
- A compressor on the VO without makeup gain buried the narration ~15 dB under the drop. Keep
  `makeup=3` and `gain` ≈ 2.4.
- render.py writes `filter.txt` as UTF-8; without that, the `'` → `’` swap in captions rendered as a box.
- When editing these files from Python on Windows, pass `encoding="utf-8"` to `open()`. The default
  cp1252 codec crashes on characters like `−`, and `open(p, "w")` truncates the file before it fails.

## 5b. Cutout clone transition (only when asked: "cut him out", "clones", "spin transition")
A freeze-frame where the character is lifted out of the shot with a white sticker outline, two tinted
clones (red, cyan) orbit and spin around it, then everything spins and zooms into the camera into the
next shot. Tricks and why: `references/editing-patterns.md`.
1. Find a frame where the character is large and unobstructed, from another player's POV (see section 1).
2. Read a full-res frame and choose `--box` around the character, keeping subtitles, facecams and HUD out.
3. `python .claude/skills/phonk-edit/scripts/cutout.py <clip> <t> <work_dir>/cut --box X0 Y0 X1 Y1`
   then Read `preview.png`. If a part is missing (a grey helmet on a grey wall is typical), read the
   corners off `grid.png` (source coordinates) and re-run with `--add "x,y x,y x,y x,y"`.
4. After a normal render, pick a 2-beat drop shot in the middle of the drop (≥ ~60 frames; right after
   a hit by that character works well) and run
   `python .claude/skills/phonk-edit/scripts/clone_fx.py <plan> <shot_index> <cut>/frame.png <cut>/mask.png`
   with `--fade-bottom 26` when the box cut the character at the waist. Then `render.py <plan> --mux-only`.
5. Check: sample the shot at 10 fps into a tile sheet and Read it. Clones must be visible beside the
   character, not hidden behind it, and no source subtitles readable. `--restore` undoes the effect.
It works on the frames only; captions and audio are untouched. Re-running a full render drops the effect,
so run clone_fx again afterwards (it notices the new render and takes it as the new base).

## 5c. Story edit (only when asked: "IT TOOK ...", "<name> the greatest ...", "like these shorts", a square/1:1 creator edit)
A different format from the drop edit: square 1080x1080, a white title strip on top for the whole video, one
glowing coloured caption per shot that together build a sentence, beat-locked cuts, per-shot colour tint,
optional quote-card cutaways. Learned from 8 Unstable SMP Shorts; read `references/story-edit-style.md`
first (what each reference does, measured cut rates, BPM, loudness, known gaps).
1. Write the premise and 6-10 captions that read as one sentence; the last is the payoff.
2. Pick one close-up shot per caption (names/people it mentions). Use half-time beats so cuts are >= 0.45 s.
3. Copy `references/story-plan-example.json`, fill `shots` (`clip`, `beats`, `text`, `color`, `tint`,
   optional `card`, `fx: calm`), `title` (string, or `[[shot_index, "TEXT"], ...]`), `watermark`.
4. `python .claude/skills/phonk-edit/scripts/story_edit.py plan.json` (about 1 min per 10 s). `--mux-only` re-does audio.
5. Check with a contact sheet (`ffmpeg ... tile=6x4`): strip present on every frame, captions readable and
   inside the frame, no text over the card text, tint not crushing the footage.
There is no narration, no drop and no clip audio in this mode: the music plays flat from `song_start_beat`.
Quote cards are procedural (paper, serif quote, pixel head); do not reuse the creators' manga art.

## 5d. Other genres and learning a new one ("make a car edit", "travel film", "typography video", "like this video")
`story_edit.py` is the general renderer for everything that is not the drop-style phonk edit. Pick the
genre recipe in `references/edit-genres.md` (canvas, fps, cut rate, grade, text style), then:
1. New or unknown style? Run `python .claude/skills/phonk-edit/scripts/analyze_edit.py <url> --out work/ref`
   on 2-3 examples, read the printed numbers and `sheet.jpg`, and write the findings into edit-genres.md.
2. Plan fields beyond section 5c: `letterbox` (2.39 = cinematic bars), `size` [1920,1080] for 16:9, `fps` (24 cinematic,
   60 gaming), `grade.preset` (`teal_orange`, `red_noir`, `warm_film`, `cold`, `neon`, `bw`) + `grain`, per shot
   `fx` (`hit`, `glitch`, `flash`, `calm`/`none`), `ramp` (`fast_slow_fast`, `slow_fast`, `fast_slow` or a list of
   speeds), `push` (slow zoom amount), caption `style` (`glow`, `big`, `poetry`, `lower_third`), and shots
   without `clip` but with `bg` + `text` for typography cards.
3. Render, then check a contact sheet; text inside the bars/frames, grade not crushing, cuts on beats.
Recorded limits (3D text, particle overlays, match-cut pairing) are listed in edit-genres.md.

## 6. Check before saying it's done
Run `check.py`, then Read the contact sheet image. Confirm:
- 1080x1920, 60/1 fps, duration matches the request
- captions (if any) are readable and inside the frame; the drop frame is the white flash; drop shots look punchy
- the intro isn't buried: peaks around -3…0 dB. With narration, raise `narration.gain`; without
  narration, raise `buildup_db`. Then `--mux-only`.

## Final answer to the user
Keep it short and specific:
- output path and specs
- the research summary, if asked
- narration lines, voice used, credits spent (or that narration was skipped)
- every substitution you made (paths, genre, voice depth, SFX sourced from clip audio vs. a sound library)
- anything you did not verify, such as whether you watched it end to end
