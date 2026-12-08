# "Story" edits: what the Unstable SMP creator shorts do (analysis, Dec 2026)

Analysed 8 YouTube Shorts (downloaded with yt-dlp, scene-cut detection, 2–3 fps contact sheets, librosa
BPM / per-0.5 s loudness and <120 Hz bass). Renderer for this style: `scripts/story_edit.py`,
plan example `references/story-plan-example.json`.

| id | creator | len | canvas | style |
|---|---|---|---|---|
| xdlM_qFfBss "The LAW" | Furious Flare | 12.9 s | 1080² | **"IT TOOK …" list**: fixed strip + one coloured caption per shot |
| r3T3E8nOzfo "One Man One Army" | OvereBlox | 19.9 s | 1080² | "IT TOOK 5K+ Null Army / 25+ Wraiths / And Orbital Wither Cannon / TO MAKE THIS PLAYER RETREAT", then a player-nametag montage on 1 beat cuts |
| AluS9olvAVA "Wemmbu vs Everyone" | Jettstream | 22.5 s | 1080² | strip "THE OVERWORLD IS COOKED", effect-heavy: coloured grades, particle/smoke overlays, name tags, channel watermark |
| GZ5HJz8LW3A "Wemmbu the Honoured One" | AW EDITZ | 27.8 s | 1440² | strip "JUST BE THE HONOURED ONE" + **manga quote cards** (player head as the face) flashed between gameplay shots |
| M_XJfFhIYjs "ParrotX2 The Greatest King" | AW EDITZ | 35 s | 1080² | same recipe: strip "PARROTX2 THE GREATEST KING", quote cards ("Hero", "Dedicate your heart", "Try again & again", "Glory to the overworld") |
| r-kKK_2qwLU "Civil War map edit" | WyattMC | 16.8 s | 1080² | screen-recorded map, no gameplay: status caption per second ("LOSS", "FAILED", "CINDERCREST ADVANCING…"), red/teal territory colours, ends on a blurred zoom into the winner's face |
| kGxiQOgczos "1 vs 10k" | kapeman0099 | 50.9 s | 720×1280 | 16:9 gameplay letterboxed in 9:16, white title strip changing by phase ("10k vs 10k" → "30 vs 10k" → "6 vs 10k" → "1 vs 10k"), 8 s quiet build, bass enters at 8 s |
| EC48TH1fiGQ "Fly forever glitch" | RCM_EDITS | 55 s | 1440² | not phonk: tutorial/meme with word-synced bottom subtitles (2–3 words per caption, small white caps with outline) over one continuous take |

## What they share
1. **Square 1:1 canvas** (1080² or 1440²), not 9:16. Shorts shows it centred on black. 6 of 8 are square, so
   `"size": [1080, 1080]` is the default for this style.
2. **Persistent top title strip**: solid white bar, ~9–11 % of the height, black bold text (condensed
   Impact/Bebas-like, one is italic). It states the premise for the whole video ("IT TOOK", "JUST BE THE
   HONOURED ONE"). In "1 vs 10k" it changes per phase. Footage lives below it; the strip never moves.
3. **One short caption per shot builds a sentence**, centred around 50–60 % height, 2–4 words, heavy
   rounded bold (Montserrat ExtraBold-like), colour-coded by meaning (red = threat/enemy, cyan/gold =
   power, green = win/"to defeat", purple = the hero), black stroke + soft glow, pops in at ~1.25× and settles.
   Hook grammar: `IT TOOK` + `A COMBAT MASTER / STRONGEST PLAYER / AN EXPLOITER / SMARTEST PLAYER / 2 SACRIFICES /
   AN IMPOSTER / THE BIGGEST BIRD / ALL PLOT RELEVANT PLAYERS` + `TO DEFEAT LAW`. Each caption is matched to
   a close-up of the person/thing it names.
4. **Cut rhythm follows the beat**. Measured from scene cuts: setup shots ≈ 1.07 s (2 beats at ~112 BPM),
   climax 0.57 s (1 beat at 103 BPM). Same logic as the phonk pipeline: slow → fast → one hard payoff.
5. **Music**: phonk/drift at 83–103 BPM (96 BPM twice; 129 for the 1-vs-10k edit). Loudness is flat and loud
   (mean −7 … −14 dB RMS), bass 26–38 dB in <120 Hz all the way through. Most have **no drop**, only a steady
   groove; two start quiet and let the bass in (GZ5H at ~21 s, M_XJ at ~20.5 s, kGxi at ~8 s: <120 Hz jumps
   +25…+30 dB). Do not require a drop here; a bass-in point is enough.
6. **Heavy colour treatment per shot**: purple/violet grade for the hero's colour, red for conflict, green for
   win, plus magenta glows. Hit frames: white flash, RGB split, zoom punch with a decaying shake.
7. **Quote cards** (GZ5H, M_XJ): b/w paper-white card with a quote ("You become stronger every time you refuse
   to quit", "Your limits only exist in your mind", "A bad start isn't a bad finish"), the hero's skin head
   pasted on a manga silhouette. It is crossfaded for ~0.4–0.8 s over the footage (double exposure, footage
   still visible), usually on a beat before a big moment. `story_edit.py` draws a procedural version
   (paper texture, serif italic text, pixel head on a silhouette); it deliberately does not reuse their art
   (copyrighted manga panels).
8. **Name tags and close-ups**: in-game name tags stay visible and are often enlarged/rotated; the same
   player is intercut at different zoom levels. A channel watermark sits bottom-centre and blinks.
9. **Source footage** is almost always the creator's own POV or the SMP's official footage with the HUD visible;
   the HUD is not cropped out.

## How to reproduce (decision guide)
- Pick the premise ("IT TOOK …", "JUST BE THE …", "<NAME> THE GREATEST …"). Write 6–10 captions that read as
  one sentence; the last one is the payoff (the person's name or "TO DEFEAT X").
- Choose one beat-aligned shot per caption (close-up of what it names). 2 beats for setup, 1 beat for the
  fast section. Use half-time beats (`beats_step` or a half-time beats json) so a cut is not under 0.45 s.
- Put 1–2 quote cards before the payoff (`"card": {...}` on a shot). Keep them under 1.4 s.
- Tint by role (`tint`), match caption colour (`color`). `"fx": "calm"` on cards and quiet openers.
- Square canvas, no narrator, watermark = the user's channel name. Render with
  `python scripts/story_edit.py plan.json`; check a contact sheet like phonk edits (section 6 in SKILL.md).

## Not done by story_edit.py (known gaps vs the references)
- particle/smoke overlays on cuts (Jettstream), RGB glitch bursts between shots, map zoom pans (WyattMC),
  letterboxed 9:16 with a changing phase title (kapeman: use `"size": [1080, 1920]` and a tall `title_h`,
  but the footage then fills the area instead of being 16:9 letterboxed), word-synced subtitles (RCM:
  use `overlays` in render.py or a caption JSON from yt-dlp `--write-auto-subs`).
- manga artwork on the quote cards (not reproduced, copyright).
- verified only on a ~11 s test render (`output/story_demo.mp4`, Wemmbu clips + METAMORPHOSIS); not yet judged
  side by side against a reference by ear/eye over the full length.
