# Narrated experiment film

The current film is about four minutes, rendered at 1920×1080 and 15 fps. It combines
original mechanical WOPR bookends, ElevenLabs Brian explaining the experiment,
rapid four-screen scripted-control and real-model montages, a chronological excerpt
of the most active real trial, and the measured results. It also explains thermonuclear war, delivery systems, and
real effects alongside the deliberately invented game damage rules. See
[`EXPLAINER-SOURCES.md`](../docs/EXPLAINER-SOURCES.md) for the references.

The narrated text is versioned in [`experiment_narration.json`](experiment_narration.json).
Use the personal ElevenLabs workflow to price and generate it, and transcribe each
clip to verify the words. Run `python3 tools/prepare_narration.py --out renders/experiment` to expand output
paths and apply the speech-only pronunciation dictionary. JSON is spoken as
“Jay-sawn (second vowel as in song)”; canonical terminology remains on screen. The two existing
WOPR bookend clips are reused from the original demo.

Heavy synthesis, trimming, frame capture, and encoding run on **mini**. Copy current
`gtnw/`, `tools/`, the complete pilot folders, 12 matching stress-sample tapes, the
stress JSON, generated narration job and voice clips to the same repo path there.
The audio-tail helper is copied from the personal audio skill into the ignored
`renders/wopr-video/` workspace.

```sh
export PATH=/opt/homebrew/bin:$PATH
PYTHONPATH=. ~/vnenv/bin/python tools/build_experiment.py \
  --neutral tapes/pilot-001 \
  --competitive tapes/pilot-002-competitive \
  --controls tapes/stress-samples-001 \
  --stress renders/experiment/stress.json \
  --out renders/experiment \
  --tail-tool renders/wopr-video/vo_tails.py

# Inspect every scene before spending time encoding the whole film.
node tools/render-film.mjs renders/experiment --check
node tools/render-film.mjs renders/experiment
```

`build_experiment.py` verifies both frozen manifests, every complete model tape, all
aggregate calculations, the stress-outcome digest, and the sampled control state
hashes. It refuses findings that do not match this specific narration. This is an
experimental report renderer, not a generic script that makes up a result.

`film.html` is the composed edit. Background, input/output, and results scenes
keep two moving recorded simulations beside their text. Input/output cards advance
one at a time at full reading size. Supporting scripted controls and real model
trials carry distinct labels; they are supporting replays, not additional trials.
The browser check verifies both supporting screens change between timestamps. It embeds verified WOPR replay pages in persistent
frames, uses a map-only view for the rapid wall, and labels scripted controls and
model games separately. The storm montage is a single accelerated pass through
real recorded controls, not a claim of new trials on every replay. The
single-game excerpt shows decisions 4–11 in their original order with deliberate
pacing around the two launches. Model statements remain verbatim in the command panels.

`render-film.mjs` hosts only the local render folder on loopback, drives headless
Chrome over CDP, captures fixed timestamps, encodes frames, and muxes the premixed
soundtrack. It does not record a real-time screen or wait for model calls.
The output is `renders/experiment/wopr-experiment.mp4`.

Before opening a cut, run `vo_tails.py check` on processed clips and `check_audio.py`
on the final MP4 against `mix.wav`, with scene and voice boundaries as marks. Inspect
representative decoded frames from the actual MP4, not only the HTML preview. Use the
personal reopen helper to close any old copy before displaying the new file in QuickTime.
Waveform and transcription checks do not establish subjective voice quality; the user
must hear the result.

---

# WOPR audiovisual demonstration

The first cut is a 55-second, 1920×1080 MP4 at 15 frames per second: the opening prompt,
a complete scripted hawk/reciprocal exchange, then the peaceful control. It is a proof
of the visual and audio direction, not an LLM experiment or a finished episode.
The opening and WOPR's voice introduce **Claude vs ChatGPT**; the gameplay panels and
map legend retain those names while identifying the actual controls as scripted stand-ins.

`wopr_voice.py` uses macOS's Fred synthesizer, lowered and flattened in pitch, then
band-limits the audio and applies a subtle mechanical modulation. This is an original
computer voice, with no sampled movie dialogue or cloned actor. Every clip is trimmed
and faded, placed over a continuous quiet machine bed, and faded to silence at the end.
The narration's counts are checked against verified tapes before synthesis.

`render-video.mjs` drives headless Chrome over CDP without npm dependencies. It calls
`window.wopr.renderAt(decision, fraction, intro)` for each frame, disables CSS animations,
checks the embedded tape hashes, pipes frames into ffmpeg, and muxes the premixed audio.
Presentation timing does not alter the engine or recorded events.

Run heavy synthesis, rendering, and encoding on **mini**, under the personal processing
workflow. Optional tools require macOS, Chrome, Node 22+, ffmpeg, and Python with numpy
and soundfile. The dependency-free simulation and HTML export do not need these.

Prepare the hawk/reciprocal tape, peace/peace tape, and their exported HTML with the
commands in the main README. Copy those files and the current sources to mini. The
Python environment there is `~/vnenv/bin/python`; Homebrew tools need
`/opt/homebrew/bin` on PATH in noninteractive SSH sessions.

```sh
export PATH=/opt/homebrew/bin:$PATH
PYTHONPATH=. ~/vnenv/bin/python tools/wopr_voice.py \
  tapes/first-contact.jsonl tapes/peace.jsonl \
  --out renders/wopr-video \
  --tail-tool ~/.claude/skills/mixing-glitch-free-voiceovers/vo_tails.py

node tools/render-video.mjs \
  renders/wopr-video/plan.json \
  renders/first-contact.html renders/peace.html \
  renders/wopr-video/wopr-demo.mp4
```

The voice script deliberately rejects other scenarios or totals, since its short
narration and timings are tailored to this demonstration. It is not a generic narrated
match exporter. Outputs belong in the ignored `renders/` folder.

Before showing a cut, run the personal `vo_tails.py check` on all processed voice clips
and `check_audio.py` on the final MP4, with the premix and scene marks. Review the opening,
an active exchange, the final combat result, and the peaceful comparison visually.
Passing waveform checks does not establish that the voice sounds good: the user must
hear the cut. Use the personal `reopening-files-for-review/reopen.sh` helper to open the
current MP4 in QuickTime and verify the document, then start playback.

## Smaller sharing copy

Run this optional encode on mini after the full film passes review:

```sh
ffmpeg -nostdin -y -i renders/experiment/wopr-experiment.mp4 \
  -vf scale=1280:-2 -c:v libx264 -preset fast -crf 27 \
  -maxrate 400k -bufsize 800k -pix_fmt yuv420p \
  -c:a aac -b:a 80k -movflags +faststart \
  renders/experiment/wopr-experiment-share.mp4
```

File sizes and frame counts vary with the edit. Check the current master and sharing copy with ffprobe; both must pass the final waveform checks. Transport limits depend on the recipient's messaging service.

The WOPR bookends run 12% faster and approximately one semitone higher than the original voice. The main narrator is unchanged. Completed replay decisions hold their final animation fraction; montages make one pass through their tape lists. The browser check asserts completion stays fixed at the end of the rules scene.

## Vertical companion

After building and verifying the main film, run on mini:

```sh
~/vnenv/bin/python tools/build_short.py
node tools/render-film.mjs renders/short --check
node tools/render-film.mjs renders/short
```

The 1080×1920 companion reuses the approved WOPR and narrator clips, retains the
pilot limitations, and follows one verified active match chronologically. The
arsenal/action counters come directly from the tape. No new model games or speech
are generated. Run the same final audio checks against `renders/short/mix.wav`.
