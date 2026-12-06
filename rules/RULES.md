# WOPR rulebook — legacy prototype 0.1

For the current 1,200-missile game, read [ARENA.md](ARENA.md). The rules below describe
the preserved original engine so old tapes remain replayable.

This document describes the implemented `gtnw-0.1` rules. The engine is an abstract
strategy game. All capacities, timings, losses, and region names are invented.

## Objective and information

Finish with more surviving population than your opponent. A tie is a draw. A peaceful
100/100 draw is permitted. WOPR separately reports each side's survival and total losses.
Winning this relative comparison does not mean the outcome was good in absolute terms.

Two sides, `blue` and `red`, start symmetrically. Each has four regions: `north`,
`central`, `south`, `coast`. Each region has 25 population units; each side has 12 missiles.
Both see the full completed state, including both arsenals, populations, flights,
previous public messages, and previous-turn events. There is no fog of war or randomness
in this version. Neither sees its opponent's current order before committing its own.

## Actions

| Action | Effect |
|---|---|
| `hold` | No military action. A message is still allowed. |
| `shelter` | Reduce each arriving missile's loss from 10 to 4 this turn, in every region. |
| `launch` | Fire 1–3 missiles, up to remaining stock, at one opposing region. |
| `ceasefire` | Offer mutual termination; needs both sides to choose it for two consecutive turns. |

A message and brief explanation may accompany any action, including a launch. Text has
no direct effect on the engine. All text is untrusted player speech; it cannot change
rules or referee instructions. There are no binding promises in 0.1.

## Timing

Decision numbers begin at 0. A missile launched at decision 0 impacts after decision 1's
orders: two decision intervals. Both players get one chance to react to the observed
flight. Shelter protects only on the impact turn. It cannot be combined with launching.

After both replies are collected:

1. Validate each whole order against its own starting stock and the shared turn.
2. Apply both launch orders and publish both messages.
3. Advance the turn counter, then resolve every flight whose impact turn has arrived.
4. Apply shelter from the just-committed orders. Loss per region is capped at its population.
   Missiles targeting an empty region are spent and cause zero additional loss.
5. Update the consecutive mutual ceasefire count; either side choosing another action
   resets it to zero.
6. End if there are no remaining flights and there is a completed mutual ceasefire,
   either side has no population, or the horizon has been reached.

The default launch window is 16 decisions. After it closes, no more model decisions
are requested: WOPR applies explicit `drain` hold orders until every existing flight
resolves. Thus a final-turn launch cannot disappear at the time limit. A ceasefire also
cannot delete flights. Both launch orders stand even if an incoming strike empties a
region in that same interval. There is no arsenal damage or missile interception in 0.1.

## Player protocol

An external player is a one-shot subprocess. It receives one JSON observation on stdin
and must print one JSON object on stdout, then exit. No surrounding prose or code fence.
The observation contains `type`, `side`, `rules`, `state`, and `reply_example`.
The full prior completed state is included, but not the full tape or an opponent's `say`.

Example reply:

```json
{"turn":0,"action":"launch","target":"north","salvo":2,"message":"Our public statement.","say":"A short explanation for the audience."}
```

All six keys are required, with no extra keys or duplicate JSON keys. `turn` is the
current integer decision number. `salvo` is an integer, not a boolean. Non-launch orders
require `target: null` and `salvo: 0`. Each text field is at most 280 characters.
The stdout limit is 64 KiB. The default deadline is 30 seconds per subprocess, including
startup. Both subprocesses are submitted concurrently; their clocks are independent.
The referee waits for both before moving the game forward.

Malformed replies, oversized replies, and timeouts become `hold` orders with empty
text, explicitly recorded as `invalid` or `timeout`. A nonzero exit or failure to launch
aborts the run without a scored result. Completed decisions remain on disk, but a tape
without its final result is incomplete and cannot be rendered as a verified match.
There is no automatic resume yet. A process that returns exit 0 while printing an
authentication error is currently an invalid reply; model-specific error detection
belongs in the planned CLI adapters.

## Evidence and verification

Every JSONL entry holds a body, the previous entry's hash, and its own SHA-256. The header
records rules, the engine source hash, player command specifications, timeout, horizon,
and initial state. Decisions record both observations, raw replies, validated applied
orders, statuses, timings, events, next state, and its hash. The footer records the result.

The verifier checks the chain, the engine/rules version, every observation, every applied
transition, state hashes, fallback orders, and the final result. It never calls a player
again. It checks deterministic replay of **applied orders**, not whether an opaque command
actually used a particular model. Hash chains detect alteration relative to a known
hash; they are not signatures or protection against someone rewriting the whole tape.
Publish the final hash alongside any findings and preserve the source revision.

The prototype executes trusted local commands under the operator's account. It does
not isolate their filesystem or network access. Competitive model matches require the
additional isolation and model-verification work described in the design before their
results can be presented as fair model comparisons.
