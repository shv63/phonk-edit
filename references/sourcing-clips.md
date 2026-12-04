# Getting footage

## Your own recordings
Medal saves to `~/Videos/Medal/Clips/<Game>/`. These are full-length 16:9 recordings; render.py crops
the centre to 9:16 itself, so use them directly in `clips_dir` and pick start times from a contact sheet.

## YouTube (creator edits like "wemmbu edit")
Use `scripts/fetch_highlights.py`. It uses YouTube's "most replayed" heatmap to grab the moments
viewers rewatch, which are almost always the fights:

```
python .claude/skills/phonk-edit/scripts/fetch_highlights.py work/clips <id or url> <id> ... --per 4 --len 14
```

Find a creator's videos without downloading anything:
```
yt-dlp --flat-playlist --print "%(id)s | %(title)s" "https://www.youtube.com/@Wemmbu/videos" -I 1:15
```
Check whose an existing clip is (clip names start with the video id):
```
yt-dlp --no-warnings --skip-download --print "%(channel)s | %(title)s" -- <id>
```

Useful yt-dlp flags:
- `--download-sections "*START-END"` + `--force-keyframes-at-cuts`: download only a window, cut cleanly
- `-f "bv*[height<=1080]+ba/b"` + `--merge-output-format mp4`: ≤1080p video + audio as mp4
- `-J`: full metadata JSON (`heatmap`, `chapters`, `duration`, `channel`)
- put `--` before ids that start with `-` (e.g. `-YEo4K3UcRk`)

Edits made from other creators' videos are fan edits. Credit the creator when posting, and only download
what the user is entitled to use.

## Music
Any audio file works (`song` in the plan). Keep songs in one folder and run `scripts/song_library.py`
on it; see `references/songs.md` for picking a track. If the
user names a track but you don't have it, ask for the file rather than guessing.
