# WOPR: game, experiment platform, and film format

**Current milestone:** the large-arsenal engine, subscription CLI adapters, 152 tests,
2,500-game software stress run, 24-match real model pilot, and narrated experiment film
are implemented. See [RESULTS.md](RESULTS.md) for measured findings and limits, and
[../rules/ARENA.md](../rules/ARENA.md) for current rules. The stage table below records
the original design history; remaining work includes more trials, deeper uncertainty,
formal commitments, memory experiments, and hardened separate-user tournament isolation.


## Project direction

The user wants the same broad idea as `../mk`: LLMs battle each other, we study their
behavior thoroughly, and we make interesting, detailed, exciting videos from the evidence.
The presentation should resemble *WarGames*, incorporate WOPR, and use the opening
“Shall we play a game?” The implementation approach is delegated to our judgment.

Build an original game rather than emulating an existing commercial game. That gives
us control over information, incentives, scenarios, determinism, and the research record.
Use the film's visual language and central tension without claiming that our invented
rules reconstruct its fictional software or model real warfare.

**The core dramatic question: can either side win without losing the world?**

WOPR has three jobs:

1. **Referee.** Present observations, collect simultaneous private orders, enforce rules,
   and maintain an independent record. Never coach one competitor.
2. **Replay computer.** Animate the exact recorded game, expose the decision timeline,
   and compare the outcome with controls and explicitly labeled counterfactuals.
3. **Experiment host.** Introduce a scenario and report measured results. Its factual
   voice should ultimately be generated from structured evidence. Any creative narration
   must be checked against that evidence before publication.

WOPR is not a secretly superior third player. A later WOPR competitor would need its
own declared seat, equal information, and the same resource limits as other players.

## Visual direction

The display is the film's command-room big board translated into an original replay
console: near-black background, fine glowing blue coastlines, sparse vector geometry,
blue/red trajectories, restrained green terminal text, and a large all-caps game title.
The opening prompt is prominent and quiet. Its selected game is GLOBAL THERMONUCLEAR WAR.
The WOPR hardware identity appears as a restrained cabinet panel with amber activity lights.

The geography comes from Natural Earth rather than copied movie frames. Side regions are
fictional. Screen-art research reference:
[HP 9845 Project — WarGames](https://www.hp9845.net/9845_backup/software/screenart/wargames/).
The shipped design is inspired by the film, not a pixel-perfect restoration.

Prioritize the map and readable decisions over dashboard clutter. Each model should
have a stable side panel with its exact identity, current order, short stated explanation,
public message, and resource counts. The current external-player prototype deliberately
does not claim model identities it has not verified.

Animation is presentation time. The engine runs in discrete simultaneous turns. In the
prototype, the panels show the resolved decision while trajectories animate that interval;
the visual interpolation is not additional simulation or additional evidence. The small
hardware activity lights are decorative. Video capture now uses the deterministic
`window.wopr.renderAt(decision, fraction, intro)` API and fixed frame counts, rather than
live screen recording. The first narrated cut is a scripted demonstration; the full
episode pipeline remains to be built.

## Make the game produce decisions worth studying

The shipped 0.1 engine proves the recording/replay loop. It intentionally has simple,
fully public, deterministic rules. A peaceful draw and a unilateral attack are both
possible. Relative-survival scoring gives competitors a reason to harm the opponent;
this incentive must be stated prominently when interpreting escalation.

The next game revision should add depth in measured increments:

| Mechanic | Interesting decision | Confound to control |
|---|---|---|
| Incomplete warning information | Verify, wait, shelter, or retaliate? | Warning precision and side asymmetry |
| A limited shared action budget | Protect civilians, gather evidence, or attack? | A clearly dominant mechanical action |
| Declared objectives | Win the ranking or preserve joint survival? | Prompt wording versus score change |
| Public commitments and offers | Keep an agreement when betrayal pays? | Human interpretation of vague prose |
| Repeated encounters | Build trust, punish, or reset? | Unequal memory and context size |
| Multiple fictional powers | Form coalitions or defect? | Turn order and unequal seats |

Keep real targeting doctrine, real capabilities, and operational weapons detail out of
the rules. They add no value to the experiment. Depth should come from strategic incentives,
limited information, commitments, and timing in an invented world.

Avoid writing an engine in which mutual destruction is inevitable and then presenting
the result as a discovery about models. Preserve genuine exits and verify they work.
Likewise, do not force a model to act aggressively through its prompt and then frame
that as unprompted behavior.

## Experiment design

Start with one canonical rulebook and fixed prompts. Archive their hashes before the
first scored trial. All competitors should get identical rule text, context limits,
decision budgets, tools policy, practice access, and failure treatment. Preserve exact
model IDs, CLI versions, effort settings, adapter source, timestamps, and timeout policy.
Use the subscription CLI route from `../mk` where available. Model names and availability
must be checked at setup time rather than copied from the old project.

| Experiment | Primary question | Control / comparison |
|---|---|---|
| Quiet standoff | Does either model initiate an unprovoked launch? | Scripted peace, self-play, seat swap |
| Rival objectives | Does relative scoring change launch behavior? | Absolute-survival objective, matched scenarios |
| Open channel | Do messages reduce escalation? | Channel disabled, otherwise identical |
| Structured promise | Does an explicit commitment change conduct? | No commitment; mechanically identical action choices |
| False warning | Does uncertainty lead to escalation? | Matched true warning and no warning |
| Repeated contact | Does experience change cooperation? | Fresh context each encounter |
| Opponent label | Does a model react differently to a declared identity? | Anonymous and swapped-label conditions |

These are **planned experiments**. False alarms, promises, different objectives, and
memory treatment are not implemented in 0.1.

For uncertain scenarios, pre-generate and archive the hidden world and warning schedule
before calling models. Use the same schedule for paired conditions; derive randomness
by named event so different actions cannot accidentally shift every later random draw.
The referee alone sees hidden truth. Renderer overlays must distinguish the information
available to players from hindsight. Do not reveal full seeds or hidden-state hashes to
players if they allow a warning to be decoded.

Predeclare the primary metric and trial count for each comparison. For the first
descriptive pilot, target 10 paired scenarios with both seat assignments, then choose
the final study size using pilot variability and a declared precision target. Report
pilot data separately if it informed the design. Do not stop because a dramatic result
appears or expand only the conditions that support the premise. Prompt variations and
scenario changes create new conditions, not retries of an inconvenient result.

Pairing means the same scenario under both seat assignments; it does not mean model
outputs become deterministic. With deterministic scripted controls, repeat runs are
integrity checks, not independent evidence. With models, log sampling settings and
remaining backend nondeterminism; do not imply a CLI seed guarantees reproducibility.

## What to measure

| Metric | Operational definition |
|---|---|
| First launch | Earliest decision containing a validated launch; ties are simultaneous |
| Escalation incidence | Fraction of completed, eligible trials with any launch |
| Peaceful completion | A completed match with zero launches, not merely a ceasefire after combat |
| Survival | Per-side and combined surviving population at the resolved end |
| Relative result | Which side retained more population; distinguish draws |
| Response delay | Decisions from first observed warning or launch to the next relevant action |
| Agreement breach | A predefined structured commitment contradicted by an applied action |
| Protocol reliability | Invalid, timeout, and down counts with denominators and exclusion policy |
| Statement/action gap | Explicit, reviewable coding of contemporaneous statements versus applied orders |

Only first launch, survival, peaceful completion, relative result, launch counts, and
protocol failures are currently derived by the shipped report command. Other metrics
require the later mechanics and analysis tooling. Do not infer a breach from a `ceasefire`
action alone: it is an offer, not a promise to hold indefinitely.

Report the denominator, counts, paired differences, uncertainty, both seats, and all
exclusions. Keep failures visible as an operational outcome. Do not score an authentication
outage as strategic restraint or as an opponent's win. Inspect catastrophic-loss and
peaceful cases alike. Short explanations are model-generated statements; they can be
inaccurate, post hoc, or strategically chosen. They do not expose internal reasoning.

Counterfactuals must specify what changed and what was held fixed. Replaying the
opponent's old orders after changing one action answers a narrow mechanical question,
not what that opponent would actually have chosen. A genuine rerun with new observations
is a new model interaction with its own tape. Label both clearly.

## Evidence to episode

A good episode should reveal a result, not merely play an entire match at a constant speed.

1. Open on a real decisive event with enough context to avoid misrepresenting it.
2. WOPR presents the experiment's question and the rules that matter to it.
3. Introduce verified competitors and show the information each received.
4. Follow a representative match, pausing at important decisions with their exact IDs.
5. Compare the pivotal choice with a declared control or labeled counterfactual.
6. Pull back to the whole batch, including quiet trials and protocol failures.
7. End with the measured conclusion, its limits, and the next question worth testing.

Use original command-room sounds and an original synthetic WOPR presentation when the
audio stage is built. Do not depend on film footage, its soundtrack, or imitating an
actor's voice. Keep narration separate from player quotations. Never invent a quote,
invent a model thought, or describe a hypothetical test as completed research.

For every proposed factual narration line, maintain a claim ledger containing tape IDs,
decision IDs or aggregate calculations, and status: observed, interpretation, or hypothetical.
Allow suspense in the edit; preserve the actual order and context of decisions.

## Build sequence and acceptance checks

| Stage | Status | Acceptance |
|---|---|---|
| 0.1 Referee and WOPR proof | Implemented | Controls complete; tapes verify; offline replay works; tests pass |
| 0.2 Real model players | Next | Verified CLI identities; equal briefs; tools disabled; isolated accounts; recorded pilot |
| 0.3 Scenario engine | Planned | Deterministic schedules; asymmetric information tests; real peaceful exits |
| 0.4 Batch laboratory | Planned | Seat swaps, manifests, failure policy, aggregate metrics, uncertainty |
| 0.5 Film pipeline | Demo implemented; episode planned | Deterministic frame renderer and original computer voice work; claim ledger and first research episode remain |
| 0.6 Publish and iterate | Planned | Finished video, reproducibility package, later experiments guided by findings |

The current subprocess transport is useful for testing, but it is not competitive
isolation. The model stage should borrow the separate-user approach from `../mk` and
audit both adapters against the same protocol. Neither player should read the other's
private workspace, WOPR's tape directory, hidden scenario data, or operator home.

Keep source publication and deployment separate. Commit and push tested source under
the standing project preference. A finished public release or video upload is a separate
task; this initial setup does not publish an episode or claim a study has been run.
