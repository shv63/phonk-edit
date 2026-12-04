# ElevenLabs narrator: what worked

## Route
- If `ELEVENLABS_API_KEY` is set, the REST API works (`POST /v1/text-to-speech/{voice_id}/with-timestamps`,
  model `eleven_v3`/`eleven_v4`, low `stability` ≈ 0.3 for gritty delivery). Use the character
  alignment it returns for the text timing.
- If it is not set but the ElevenLabs MCP connector is connected (it was in the first session), use
  the connector instead. Load the tools with ToolSearch:
  `select:mcp__elevenlabs__creative_list_voices,mcp__elevenlabs__creative_generate_speech,mcp__elevenlabs__creative_get_flow_run_status`

## Voice
- Voice ids come only from `creative_list_voices` (or the user). Search `"deep cinematic narrator"`,
  gender male, languages ["en"].
- `Adam` `pNInz6obpgDQGcFmaJgB` is what users usually ask for, but ElevenLabs lists it as a "bright tenor,
  brash". It works, but it is not truly deep. Deeper library options seen: `Atlas - Deep, Gravelly Narrator`
  (3YzGaTGef0x5PLEK9yGq), `Jack - Deep Dark Horror Narrator` (BVPhWQykET1TSvfGzrUr), `Brad - Deep Cinematic`
  (9z2KRE0crZu7bZt1ZfUH). Re-list them rather than trusting these ids blindly.

## Prompt (model `eleven_v4`, audio tags inline)
```
[deep, gritty, low voice, slow and menacing] The server was at peace. [long pause] Then the alliances broke. [long pause] No armor. No allies. [long pause] [intense whisper-growl] One chance to survive.
```
- `[long pause]` between lines gives clean gaps (~0.5–0.8 s), so each phrase gets its own caption beat.
- 4 lines like this took 10.4–10.6 s. Budget for that against the drop time before generating.
- The connector defaults to 2 takes, about 200 credits each (~400 total). Don't re-call to retry; that charges again.

## Getting the file and word timing
- Poll `creative_get_flow_run_status(flow_id, session_ids)` every ~3 s until `all_completed`.
- Its `media[].words` list has `{text,start,end}` for every word. Tag tokens like `[long` and `pause]`
  are included, so skip them. Use the `start` of each caption line's first word for the plan's
  `narration.phrases`.
- Download the `media[].url` (or `content_url`) with `curl -sL -o audio/narrator.mp3 "<url>"`.
  The signed URL expires after a few hours.
- Pick the take whose length fits the gap before the drop. Mention which one you used.
