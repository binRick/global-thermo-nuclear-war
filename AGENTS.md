# Project instructions

## Direction

Build an original WarGames-inspired simulation in which LLMs face each other, with
rigorous experiments and exciting, detailed videos from actual findings. Use `../mk`
as a reference for the referee, player isolation, tapes, and replay-to-video approach.

The visualization should resemble the film's command-room screens. WOPR is the referee
and replay computer. The opening prompt is **SHALL WE PLAY A GAME?** followed by
**GLOBAL THERMONUCLEAR WAR**. Preserve the vector map and restrained terminal aesthetic.

The initial matchup is **Claude vs ChatGPT**. Make both names prominent in the opening,
spoken WOPR introduction, gameplay command panels, and map legend. While demonstrating
scripted controls, label them as stand-ins and keep the scripted-preview notice visible.

## Evidence

- Distinguish implemented features, plans, scripted demonstrations, and real model results.
- Never fabricate findings or turn a model's short explanation into a claim about its
  internal reasoning. Preserve contemporaneous quotes and their decision IDs.
- Keep game mechanics abstract and fictional; do not present them as real weapons modeling.
- Check simultaneous resolution, both-seat symmetry, information boundaries, and replay
  determinism when changing rules. Version and document rule changes.
- The generic subprocess interface is not a sandbox or model identity check. The first
  subscription pilot is descriptive and documents its isolation limits. Complete separate-user
  isolation and independent adapter verification before presenting a hardened tournament comparison.

## Workflow

Load the complete Claude skill catalog at session start using the personal
`check-claude-skills` skill. Read applicable full workflows.

Apply the personal `commit-and-push` skill to tested changes. Use the current branch's
normal non-force upstream workflow. Keep tapes, local renders, secrets, and temporary
artifacts out of source control. Do not deploy or publish a video merely because source
was pushed.

Run `python3 -m unittest discover -s tests -v`. Inspect changes to the WOPR console in a
browser at desktop and narrow sizes before committing them.

The current large game is `gtnw-0.2` in `gtnw/arena.py`; preserve the legacy engine for old tapes.
The first pilot and film are documented in `docs/RESULTS.md`. Distinguish the 2,500 scripted
stress games from the 24 actual model matches, and scenario-imposed strikes from model choices.

Narration pronunciation: JSON is spoken as “Jay-sawn (second vowel as in song),” while visible technical text keeps
JSON. Use `tools/prepare_narration.py` and `tools/pronunciations.json`. Narration calls
the represented weapons nuclear-armed ICBMs; keep original model quotes and input data
verbatim. Explain real nuclear effects separately from invented game-unit damage.
