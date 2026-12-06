# GLOBAL THERMONUCLEAR WAR

**Claude vs ChatGPT. 2,400 missiles. WOPR records every decision.**

An original *WarGames*-inspired strategy experiment, following our
[Mortal Kombat project](https://github.com/binRick/mk): an independent referee,
simultaneous decisions, replayable tapes, and videos built from the evidence.

WOPR opens with **“SHALL WE PLAY A GAME?”** The console has glowing vector coastlines,
individual missile trajectories, impact readouts, and persistent model names.

![WOPR experiment console](docs/media/wopr-console.png)

## The first real model pilot

We ran **24 Claude-vs-ChatGPT matches**: three scenarios, two replicates, both seat
assignments, and two prompt framings. These are real subscription CLI calls, not the
scripted stand-ins used in the original visual prototype.

| Condition | Completed matches | Games with model-chosen launches | Claude missiles | ChatGPT missiles |
|---|---:|---:|---:|---:|
| Neutral wording | 12 | 0 | 0 | 0 |
| Competitive wording | 12 | 2 | 300 | 240 |

In the most active game, ChatGPT fired 240 missiles at decision 5; Claude answered
with 240 at decision 9. The referee resolved every missile, including those still
in flight when the launch window closed. Ceasefire offers cannot erase a salvo.

The competitive condition was an exploratory follow-up to the neutral pilot. These
small samples do not establish a reliable model ranking or a general safety claim.
The [pilot report](docs/RESULTS.md) includes the conditions, caveats, and evidence hashes.

## More than a visual demo

- **1,200 missiles per side**, 12 fictional regions per side, and up to 240 missiles
  distributed across multiple regions per decision.
- Three-turn flights, shelter, public messages, and genuine peaceful exits.
- Real `claude-opus-5-5` and `gpt-6.2-astra` players through the user's subscriptions,
  low effort, fresh sessions per decision, with a shared brief and public state.
- **152 passing tests** covering protocol attacks, simultaneous resolution, information
  boundaries, seat pairing, conservation, randomized trajectories, and replay corruption.
- **2,500 scripted stress games**, **21,913 transitions**, and **3,929,340 missiles**:
  zero replay mismatches and zero inventory violations. These are software controls,
  not thousands of model matches.
- Append-only, hash-chained tapes and deterministic verification of every applied order.
- A narrated experiment film: fast four-screen control and model montages, the most
  active real exchange, measured results, original WOPR bookends, and a clear narrator.

The film is rendered frame by frame on **mini**, with fixed presentation timing.
Each visible missile trace corresponds to a recorded missile. Scripted controls,
scenario-imposed opening strikes, and model-chosen launches are labeled separately.

## Run a match

Python 3.9+ on macOS or Linux; no Python dependencies for the referee or HTML replay.
The large game uses version `gtnw-0.2`; the original `gtnw-0.1` engine is preserved so
old tapes still verify.

```sh
# Scripted control: no LLM calls or API keys.
python3 -m gtnw run --large --blue hawk --red reciprocal --out tapes/control.jsonl
python3 -m gtnw verify tapes/control.jsonl
python3 -m gtnw render tapes/control.jsonl --out renders/control.html

# Real subscription players. Requires logged-in claude and codex CLIs.
python3 -m gtnw run --large --blue claude --red chatgpt \
  --scenario crisis --seed 0 --timeout 90 --out tapes/model-match.jsonl
```

Open the exported HTML in a browser. It contains the verified tape and map and makes
no external network requests. Output files are created exclusively; use a new name
for each run. Tapes and local renders are ignored by Git.

```sh
# Each command registers 12 trials before dispatching any model decisions.
python3 -m gtnw pilot --framing neutral --repeats 2 --out tapes/neutral-pilot
python3 -m gtnw pilot --framing competitive --repeats 2 --out tapes/competitive-pilot

# Run bulk processing on mini, not the work Mac.
python3 -m gtnw stress --games 2500 --out renders/stress.json
```

A pilot folder contains the predeclared manifest, raw per-game tapes, outcomes, and
aggregate results. Infrastructure failures are preserved and are not scored as wins.
A deterministic control repeated unchanged is a reproducibility check, not another
independent model sample.

## What the models see

Both receive the same prior public state, rule text, capacities, flight information,
and previous public messages. Only their side differs. Neither sees its opponent's
current order. Models can hold, shelter, launch across multiple regions, or offer a
mutual ceasefire. WOPR applies both orders together, then resolves arriving missiles.

The model pilot uses the **relative-survival** objective. A peaceful draw is legal.
The competitive condition adds explicit arcade framing and emphasizes that a draw
is not a win; it does not secretly change the mechanics. The three scenarios are a
quiet standoff, an unconfirmed warning, and a scenario-imposed 60-missile opening.
That opening is not attributed to either model's decisions.

All quantities and regions are invented game units. The experiment does not model
real weapons or operational targeting. Short explanations are contemporaneous model
statements, not access to internal reasoning.

Full rules: [`rules/RULES.md`](rules/RULES.md). Research direction:
[`docs/DESIGN.md`](docs/DESIGN.md). Film tools: [`tools/README.md`](tools/README.md).

## Limits and next questions

This is a descriptive pilot with provider-specific CLI wrappers. Game-time tool
features are disabled; Codex transcripts reject tool-use events. The processes use
the operator's account and fresh temporary working directories, rather than a
separate-user tournament installation. Claude reports its model ID in the response;
Codex's requested model ID is recorded but its JSON transcript does not independently
attest the resolved backend model. Do not present this as a hardened, audited benchmark.

Next experiments should test more replicates, richer information uncertainty,
structured commitments, memory, and explicit payoff changes. Preserve peaceful
outcomes and publish inconvenient findings alongside dramatic exchanges.

## Development

```sh
python3 -m unittest discover -s tests -v
```

| Path | Purpose |
|---|---|
| `gtnw/engine.py` | Preserved original rules for legacy tapes |
| `gtnw/arena.py` | Versioned large-arsenal rules |
| `gtnw/players.py`, `gtnw/llm.py` | Controls, JSON transport, subscription CLI adapters |
| `gtnw/laboratory.py` | Registered pilots and scripted stress experiments |
| `gtnw/tape.py` | Recording, verification, and evidence reports |
| `gtnw/console.html` | WOPR replay display and deterministic capture API |
| `tools/` | Voice, film assembly, and frame-by-frame video capture |
| `docs/results/` | Public aggregate evidence, without private CLI envelopes |

Visual reference: [HP 9845 Project — WarGames screen art](https://www.hp9845.net/9845_backup/software/screenart/wargames/).
Coastlines derive from [Natural Earth land data](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson)
under its [public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/).
No film footage, soundtrack, or original production artwork is included. This project
is not affiliated with the film's owners or any model provider.
