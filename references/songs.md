# Song library

This skill ships no audio: the songs are copyrighted, and the user supplies the file. This page helps
pick a track that fits the edit, and `scripts/song_library.py` analyses the user's own music folder once
so every edit can reuse the beats and drop.

## Analyse the user's music once

```
python .claude/skills/phonk-edit/scripts/song_library.py audio/music
```

For each track it saves `audio/music/beats/<name>.json` (a plan's `beats_json`, already halved for
double-time phonk) and lists the BPM and the top 3 drop candidates as beat indices into that file. Copy
the best candidate into the plan's `drop_beat` and check it by ear: on tracks where the bass ramps in,
the hit you want is often one beat earlier than the strongest candidate. Re-runs only analyse new files.

Before you suggest a song, read `library.json` and match it to the request: length (the drop must sit
far enough in for the intro the user wants), tempo (around 85–100 BPM half-time suits 1–2 beat cuts) and
style (below).

## Picking a style

| Style | Sound | Fits |
|---|---|---|
| **Drift / house phonk** | cowbell melody, distorted 808s, 120–130 BPM feel (often detected at double time) | car and movement clips, parkour, smooth flying, a stylish "aura" edit |
| **Brazilian funk phonk** | funk carioca drums, chopped vocal chants, very punchy | fast PvP, crystal/mace combos, meme-energy and comeback edits |
| **Aggressive / dark phonk** | heavy distortion, screams, hard drops | war, betrayals, SMP lore, villain arcs, boss fights |
| **Melodic / atmospheric phonk** | pads, piano or synth leads, softer drop | tributes, sad or emotional edits, long narrated buildups |
| **Memphis / classic phonk** | lo-fi samples, old-school rap vocals | retro or ironic edits, slower 1–2 beat pacing |
| **Jumpstyle / hardstyle** (not phonk) | four-on-the-floor kick, big lead | high-energy edits when the user doesn't insist on phonk; say it isn't phonk |

A long quiet intro suits narration. For a no-narration edit, pick a track whose drop comes within about
8–12 s, or set `song_start` so the edit starts a few bars before the drop.

## Well-known tracks people ask for

Names only, grouped by mood. Measure the BPM and drop with `song_library.py` on the user's copy rather
than trusting numbers from memory: different uploads, edits and "sped up" versions all differ.

**Aggressive / hype**
- METAMORPHOSIS – INTERWORLD
- RAPTURE – INTERWORLD
- Murder In My Mind – Kordhell
- Live Another Day – Kordhell
- Scopin – Kordhell
- Killers From The Northside – Kordhell
- RAVE – Dxrk ダーク
- Devil Eyes – ZODIVK
- LOVELY BASTARDS – ZXKAI, yatashigang
- Scary Garry – Kaito Shoma

**Drift / cowbell**
- Close Eyes – DVRST
- Sahara – Hensonn
- NEON BLADE – MoonDeity
- Wake Up! – MoonDeity
- Override – KSLV Noh
- Aura – Ogryzek
- Why Not – Ghostface Playa
- Phonky Town – PlayaPhonk

**Brazilian funk**
- SLAY! – Eternxlkz
- Brodyaga Funk – Eternxlkz
- MATUSHKA ULTRAFUNK – SCXR SOUL

**Melodic / emotional**
- Memory Reboot – VØJ, Narvent
- Fainted – Narvent

If a track the user names isn't in their folder, ask for the file. Don't guess, and don't download
music without the user confirming they're entitled to use it.

## Posting and copyright

Most phonk on TikTok, YouTube Shorts and Reels is available in each platform's own sound library. A
reliable route: render with the user's copy (for exact sync), then when posting, select the same
song in the app's sound picker at the same start point, or post as-is and accept that the platform may
attach the claim to the original track. Royalty-free phonk packs and the creators' own "free for
use" releases avoid claims entirely; check the licence on each.
