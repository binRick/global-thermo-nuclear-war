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
