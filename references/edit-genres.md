# Edit genres: what each one looks like and how to make it (measured, Dec 2026)

Method: `scripts/analyze_edit.py <url>` on 19 popular edits (plus the 8 Unstable SMP shorts in
`story-edit-style.md`). It downloads the video and prints size, fps, cut rate, median shot length, BPM,
loudness, black-bar share, saturation and motion; the contact sheet (`sheet.jpg`, 1 tile = 0.5 s) was then
read by eye for captions, grade and effects. Use the script on any new reference before copying a style.
Caveat: "on-beat" is the share of detected cuts within 80 ms of a librosa beat; librosa often mis-reads
double/half time and many edits cut on the offbeat or on a vocal, so treat it as a hint, not a rule.

| genre (example) | canvas | fps | len | cuts/s | median shot s | on-beat | BPM | mean dB | bars | sat | motion |
|---|---|---|---|---|---|---|---|---|---|---|---|
| car (cinematic) | 1920x1080 | 60 | 23 s | 0.49 | 1.33 | 81% | 136 | -8 | 20% | 0.25 | 1.77 |
| car (CMV, glitch) | 1920x1080 | 60 | 30 s | 1.46 | 0.35 | 40% | 123 | -11 | 21% | 0.46 | 15.94 |
| anime AMV (slow) | 1920x1080 | 24 | 16 s | 0.43 | 1.78 | 28% | 136 | -16 | 16% | 0.27 | 0.6 |
| anime AMV (fast) | 1920x1080 | 30 | 38 s | 0.99 | 0.8 | 60% | 103 | -14 | 11% | 0.53 | 24.94 |
| travel (cinematic) | 1920x816 | 24 | 62 s | 0.82 | 0.93 | 27% | 129 | -24 | 2% | 0.36 | 8.37 |
| travel (iPhone film) | 1920x1080 | 24 | 50 s | 0.81 | 1.0 | 40% | 185 | -19 | 15% | 0.54 | 5.88 |
| product/spec ad | 1920x1080 | 24 | 46 s | 0.37 | 1.57 | 29% | 99 | -14 | 100% | 0.26 | 0.75 |
| nature film | 1920x1080 | 25 | 33 s | 0.28 | 2.6 | 77% | 144 | -18 | 0% | 0.61 | 0.67 |
| fortnite single clip | 1920x1080 | 60 | 22 s | 0.0 | 21.87 | 0% | 161 | -28 | 0% | 0.26 | 26.52 |
| basketball tribute | 1920x1080 | 60 | 50 s | 0.44 | 1.55 | 59% | 152 | -13 | 1% | 0.43 | 7.55 |
| basketball edit | 1920x1080 | 30 | 30 s | 0.63 | 1.25 | 52% | 144 | -12 | 4% | 0.37 | 9.32 |
| kinetic typography | 1920x1080 | 24 | 43 s | 0.58 | 0.92 | 52% | 117 | -12 | 2% | 0.33 | 0.22 |
| city/match cuts | 1920x1080 | 24 | 59 s | 0.76 | 1.28 | 22% | 123 | -13 | 6% | 0.47 | 2.5 |
| valorant (typo fx) | 1920x1080 | 60 | 18 s | 0.73 | 0.6 | 7% | 96 | -20 | 18% | 0.45 | 12.52 |
| valorant (cinematic) | 1920x1080 | 60 | 23 s | 0.47 | 1.83 | 36% | 136 | -13 | 33% | 0.32 | 6.75 |
| GTA cinematic | 1920x1080 | 60 | 57 s | 0.69 | 0.7 | 33% | 83 | -20 | 43% | 0.35 | 2.17 |
| CS2 montage | 1920x1080 | 60 | 63 s | 0.99 | 0.82 | 42% | 136 | -10 | 28% | 0.24 | 15.26 |
| football (Messi, gold type) | 1920x1080 | 60 | 27 s | 0.78 | 0.55 | 9% | 108 | -13 | 0% | 0.6 | 11.65 |
| football (speed x Messi) | 1350x1080 | 30 | 38 s | 0.75 | 1.05 | 13% | 92 | -6 | 32% | 0.53 | 19.75 |

## Cross-genre rules (the new findings)
1. **Canvas is a genre choice, not always 9:16.** Car/anime/football/CS/valorant/basketball are 16:9 1080p at
   24-60 fps. Story edits are 1:1. Cinematic work (car, travel, product, GTA) uses **2.35-2.39 letterbox bars**
   (a 16:9 file with baked black bars: 16-43 % of frames; travel China is natively 1920x816). Plain 9:16 was
   rare in this sample. Ask or pick by where it will be posted; `story_edit.py` supports all of these.
2. **fps follows feel**: 24 fps for cinematic/typography/product, 60 for gaming/phonk/CMV, 30 for casual.
3. **Cut rate by intent**: slow/cinematic 0.3-0.5 cuts/s (shots 1.3-2.6 s); medium 0.7-1.0/s (0.8-1.3 s);
   frantic CMV/fast AMV 1-1.5/s with many sub-0.3 s hits. A single continuous clip with zero cuts also works
   (fortnite). Mix lengths: min ~0.15 s, max 4-9 s; every good edit holds one shot long for the breath.
4. **Audio**: phonk/funk at 83-136 BPM; loud and compressed for hype genres (mean -6 to -13 dB), quieter for
   cinematic/travel (-19 to -24 dB, peak -1.6). Bass jumps (+15 dB in <120 Hz) mark intros ending: car at
   8 s, travel at 10-18 s, football at 17.5 s.
5. **Text is genre-specific** (see recipes). Text appears ON a beat, 1-4 words, and never covers the subject.
6. **Grade by genre**: car = low-key black with one accent colour (red tail lights); anime = oversaturated,
   glow, gold/blue; travel = teal-orange or warm film, grain; product = cold-to-warm story; nature = warm
   green film emulation, soft; football = saturated, gold typography; typography = flat solid cards.
7. **Impact tools** used across genres: white flash frames between cuts, RGB split, glitch slice tears,
   speed ramps into the hit, push-ins on hero shots, whip/blur between shots, match cuts (shape or motion
   continues across the cut; ~22 % on-beat because they cut on the action).

## Recipes (plan fields for `scripts/story_edit.py`; examples in references/)
**Cinematic car / GTA / product ad** (`"letterbox": 2.39`, 24-60 fps): 12-20 shots of 1-2 s, `fx: "none"`
or `"flash"`, `push` 0.15-0.25 slow reveals, `ramp: "slow_fast"` into a hit, `grade.preset: "red_noir"`
(or `teal_orange`), `grain` 0.02-0.04, end card (shot with `bg` and `text`) "THANKS FOR WATCHING"-style or logo.
Product ad: timer/countdown motif and a cold -> warm shift over the film (set per-shot `tint`).
**Car CMV / anime fast / valorant / CS montage** (60 fps 16:9): `fx: "glitch"` on the beat, `ramp:
"fast_slow_fast"`, 0.35-0.8 s shots, red/pink or purple tint per shot, 1-3 word typography with `style: "glow"`.
Anime: letterbox 2.39 + high saturation (`grade.saturation` 1.4) + flash.
**Travel / nature film** (`letterbox`, `warm_film` or `teal_orange`, 24 fps): 0.8-2.6 s shots, no hits
(`fx: "none"`), `style: "poetry"` captions (small, warm white, in the bottom bar, soft fade) telling a line of
narration, one slow push per shot, end on the signature landmark. `references/story-plan-cinematic.json`.
**Sports tribute (basketball/football)**: interview or speech clip with word captions, then highlight reel;
name plate with `style: "lower_third"` (`"NAME|subtitle"`); gold `glow` captions for the title word;
white/b&w flash cuts; `grade.saturation` 1.3-1.5; hard cuts 0.5-1.5 s.
**Kinetic typography / lyric video**: no footage; each shot is `bg` (`black`, `white`, accent colour) + one
word, 1 beat each, `fx: "flash"`, alternate black/white/colour every 3-4 words, finish on a gold word.
`references/story-plan-typography.json`.
**Story edit ("IT TOOK...")**: see `story-edit-style.md`.
**Match-cut montage (city, transitions)**: choose pairs of shots whose subject shape/motion lines up at the
cut; cut on the action, not the beat; 1.2-1.3 s shots; see no text. Not automated: pick the pairs by eye
from contact sheets.

## Known gaps (not automated)
Matching real 3D/chrome typography (anime, football) and stretch-warp text (valorant), word-synced interview
captions (use yt-dlp `--write-auto-subs` json3 + one `text` per shot), AE-style particle/smoke overlays,
match-cut selection, football/basketball broadcast lower-thirds with logos. Their sources are copyrighted
footage and artwork: collect your own or licensed clips; the analysis only copies structure and timing.
