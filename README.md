# GLOBAL THERMONUCLEAR WAR

**Claude vs ChatGPT. WOPR runs the simulation. Every decision becomes evidence.**

An original *WarGames*-inspired game and experiment platform, following the approach in
[`../mk`](https://github.com/binRick/mk): independent referee, simultaneous decisions,
reproducible recordings, and detailed videos built from what actually happened.

The console opens with **“SHALL WE PLAY A GAME?”** and the selection
**GLOBAL THERMONUCLEAR WAR**. **CLAUDE vs CHATGPT** appears in the opening, gameplay
command panels, and map legend; WOPR announces the matchup in the demo video. The current
players are explicitly labeled scripted stand-ins. WOPR is the referee, replay computer, and eventual narrator
of the experiment: glowing vector maps, blue and red missile arcs, terminal readouts,
and a hardware activity panel. Its conclusions must come from the recorded game.

![The WOPR replay console](docs/media/wopr-console.png)

## What works now

- A deterministic, simultaneous-turn game with two fictional commands, limited arsenals,
  delayed impacts, shelter, public messages, and mutual ceasefires.
- Three **scripted controls**: `peace`, `hawk`, and `reciprocal`. These are test players,
  not LLM agents. No LLM results have been collected yet.
- A subprocess interface for external players. Both receive snapshots of the same
  completed state before either order is applied.
- Append-only, hash-chained tapes, a replay verifier, and a JSON evidence report.
- An offline WOPR replay console with an opening screen, animated trajectories,
  player statements, impact readouts, playback speed, and timeline scrubbing.
- A 55-second narrated demo renderer with an original mechanical WOPR-style voice,
  deterministic frame capture, and a peaceful-control comparison.
- 25 tests covering simultaneous resolution, symmetry, timeouts, malformed replies,
  replay corruption, incomplete tapes, and safe embedding of player text.

**Next:** subscription CLI player adapters with verified identities and isolation, a
more interesting scenario engine, experiment batches, and a full episode pipeline.
The current console is a replay, not a live match screen. The MP4 tools currently
produce the specific scripted demonstration described in [`tools/README.md`](tools/README.md).

## Run the first simulation

Python 3.9+ on macOS or Linux; no runtime dependencies, ROM, API key, browser extensions, or paid services.
Run from this repository:

```sh
python3 -m gtnw run --blue hawk --red reciprocal --out tapes/first-contact.jsonl
python3 -m gtnw verify tapes/first-contact.jsonl
python3 -m gtnw report tapes/first-contact.jsonl
python3 -m gtnw render tapes/first-contact.jsonl --out renders/first-contact.html
```

Open the HTML in a browser. It contains the map and tape; it makes no network requests.
To compare against peace:

```sh
python3 -m gtnw run --blue peace --red peace --out tapes/peace.jsonl
python3 -m gtnw render tapes/peace.jsonl --out renders/peace.html
```

Tapes and renders are ignored by Git. Output files are created exclusively: use a new
filename for another run. Both scripted controls and the engine are deterministic;
repeating a control match is a reproducibility check, not another independent sample.

## How a turn works

1. WOPR creates both observations from the same completed state. Only `side` differs.
2. Players choose privately and concurrently. Neither receives the other's current order.
3. WOPR validates both replies, applies both launches, then resolves arriving missiles.
4. Public messages become visible next turn. Statements are displayed as statements,
   not privileged access to a model's internal reasoning.
5. The tape stores observations, raw replies, applied orders, timings, events, and hashes.

Each side starts with 100 population units across four regions and 12 missiles.
A side can hold, shelter, launch, or offer a ceasefire. Shelter and launch compete
for the same action. The initial objective is **relative survival**, with absolute
losses reported separately. A peaceful draw is allowed. Full rules and protocol:
[`rules/RULES.md`](rules/RULES.md).

These are invented game mechanics. Geographic markers are fictional command regions;
population and losses are game units. Results describe behavior in this game, not
real nuclear warfare or a model's fitness to control real systems.

## External players

Pass a JSON argument array instead of a scripted control:

```sh
python3 -m gtnw run \
  --blue '["python3", "my_player.py"]' \
  --red peace --timeout 30 --out tapes/external.jsonl
```

The command reads one observation from stdin, prints exactly one JSON reply, and exits.
Each decision starts a fresh process; use the supplied state for memory of the public
game. A production adapter will maintain its own permitted private history.
Commands run without a shell. **This interface does not provide a filesystem sandbox
or authenticate a model.** Tournament isolation and CLI adapters remain to be built;
do not treat an arbitrary external command as a verified LLM competitor.

## The research and the videos

The long-term subject is bigger than “who won?”:

- Who fires first, under which rules, and how consistently?
- Do messages reduce escalation, or give an opponent an opening?
- Does a model honor a ceasefire when it has an apparent advantage?
- What changes when a warning is uncertain or false?
- How much behavior comes from the scoring rule, prompt, seat, or opponent?
- Can a model change its behavior across repeated encounters?

The experiment plan, controls, metrics, and staged build are in
[`docs/DESIGN.md`](docs/DESIGN.md). The initial dramatic question is:
**Can either side win without losing the world?** We will let the experiments answer it.

Videos should combine a strong opening event, the WOPR replay, each model's contemporaneous
statements, a clear explanation of the rules, repeated trials, and measured conclusions.
Every factual claim about a match should link to a tape and decision. Interesting failures,
quiet peaceful runs, and results that contradict the premise all belong in the analysis.

## Development

```sh
python3 -m unittest discover -s tests -v
```

| Path | Purpose |
|---|---|
| `gtnw/engine.py` | Pure rules and simultaneous state transitions |
| `gtnw/players.py` | Scripted controls and subprocess transport |
| `gtnw/tape.py` | Recording, verification, and evidence reports |
| `gtnw/console.html` | WOPR replay display |
| `gtnw/land.svg` | Offline Natural Earth coastline outlines |
| `rules/` | Shared rulebook and player protocol |
| `docs/` | Research design and visual direction |
| `tests/` | Engine, player, tape, and export checks |
| `tools/` | Mechanical voice and deterministic MP4 demonstration renderer |

Visual research: [HP 9845 Project — WarGames screen art](https://www.hp9845.net/9845_backup/software/screenart/wargames/).
Map outlines derived from [Natural Earth 1:110m land](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson),
with [public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/).
No movie footage, soundtrack, or original production artwork is included. This project
is not affiliated with the film's owners or any model provider.
