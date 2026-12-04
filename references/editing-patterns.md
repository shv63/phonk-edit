# Phonk edit mechanics (what the render script does, and why)

Research summary (Dec 2026). Searches for "Minecraft phonk edit" mostly return listings for the in-game
"Phonk Edit" / "Phonk Effects" mods, which recreate the look. They are still a good spec for it:
- zoom pulse per beat, about 1.0 → 1.3×, eased
- shake of ~0.5 s with smooth easing out; the final stretch gets more violent, effects stack
- a freeze or slow-mo moment with a dark overlay just before the payoff
- 9:16 framing
General editing references (Kdenlive/Shotcut camera shake, ffmpeg timing guides) add:
- shake = sine offsets on x/y/rotation, always with extra zoom so frame edges never show
- impact flash ≤ 0.3 s, zoom punch ≤ 0.5 s
- FFmpeg has no shake filter; `zoompan` rounds to whole pixels and jitters on slow zooms, so
  render.py moves the image with sub-pixel OpenCV warps instead

## Structure that works for a ~20–25 s edit
| Section | Cuts | Grade | Motion | Audio |
|---|---|---|---|---|
| Intro / buildup (to first big drop) | slow: every 4 beats (~1.8 s) | cold, desaturated (sat 0.55), heavy vignette | slow creeping zoom 1.04→1.14, slight drift; zoom-in / whip transitions | music ducked −18 dB, narration on top, swell (power curve) over the last intro shot |
| Drop | hard cut, 2 white frames, then fade back over 6 | punchy: contrast 1.28, sat 1.4, brightness −0.04 | zoom punch +0.36, shake amplitude ×2, RGB split | music 0 dB, narration hard-cut |
| Combat | 1–2 beats each (0.46 / 0.93 s at 129 BPM) | punchy | decaying shake on each cut; transitions cycle zoom-in, whip L, zoom-out, whip R, spin, whip U | game audio −12 dB under music |
| Final hit | slow-mo dip (0.3× speed) on the second-to-last shot, then flash + double shake | punchy | | 0.3 s fade-out |

## Velocity ramps (source speed per output frame)
- 2-beat combat shots: `0.45 + 2·|2u−1|^2.5`: fast in, slow on the hit in the middle, fast out
- 1-beat shots: `0.7 + 1.4·(1−u)²`: whips in, settles
- intro: constant 0.7 (slightly slowed = tension)
- frame blending between source frames keeps slow-mo smooth without optical flow

## Typography
- Impact, white, 9 px black border, black@0.75 shadow at (7,10), fontsize 112 at 1080 wide
- about 16 characters fit on one line at 112 px; split phrases into 2 stacked lines
- each line appears on the exact word it starts with (ElevenLabs word timestamps), 0.1 s alpha fade-in
- a phrase stays up until the next phrase starts; the last phrase disappears exactly on the drop

## Timing rule of thumb
Narration of 3–4 short lines with `[long pause]` tags runs ~10.5 s. Start it ~0.9 s in, so it ends
~0.4 s before the drop. That silence before the drop matters: the drop hits harder after a breath.

## Cutout clone transition (clone_fx.py)
A "subject pop-out" is a staple of creator edits: it makes the person, not the action, the beat.
- Frame 0–2: white flash, then freeze. The background darkens to ~20%, blurs heavily (downscale ×24, not a
  Gaussian: a Gaussian left 70 px subtitles readable), desaturates, and the lower 45% is crushed to near
  black so the source's subtitles and HUD vanish.
- The cutout lifts from where it stood to the centre at 0.72× (bigger hid the clones completely), with
  a small scale pop, a white outline (sticker look) and an RGB split.
- From frame 10 two clones orbit on a flat ellipse (radius 400 px, y × 0.35) for 1.25 turns while each
  spins 720° in opposite directions. Each clone's depth (sin of its orbit angle) sets its scale and
  whether it draws behind or in front of the main, which sells the 3D orbit.
- Tint is 32% colour / 68% original: at 55% the clones turned into flat red/blue blocks.
- Last 18 frames: everything spins 540° and zooms 6× into the camera with a white-out, and the next
  shot's own impact flash takes over. 5-sample motion blur during the orbit and the spin-out.
