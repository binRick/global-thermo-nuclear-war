# Background explained in the film

The background section distinguishes real-world concepts from the invented simulator.
It does not supply real weapon performance profiles or predict actual casualties.

- **Thermonuclear energy:** the [US Department of Energy glossary](https://ehss.energy.gov/ohre/roadmap/achre/glossary.html)
  describes fusion in thermonuclear weapons. The film uses only the high-level statement
  that thermonuclear weapons use fusion as well as fission; no construction details.
- **Strategic delivery categories:** [UNTERM's strategic nuclear weapon entry](https://unterm.un.org/unterm2/view/UNHQ/f930e8c0-d90a-491b-8f5a-b7ad23e8b33c)
  distinguishes intercontinental ballistic missiles, submarine-launched ballistic
  missiles, and aircraft-carried weapons. The film distinguishes the delivery vehicle
  from the nuclear warhead payload. Only an abstract ICBM token is represented here.
- **Real effects:** the [ICRC's humanitarian impacts and risks report](https://www.icrc.org/en/document/humanitarian-impacts-and-risks-use-nuclear-weapons)
  supports the qualitative description of blast, heat, ionizing radiation, and fallout.
  The film makes no quantitative real-world damage, protection, or casualty estimate.
- **Movie context:** [HP 9845 Project's WarGames screen-art history](https://www.hp9845.net/9845_backup/software/screenart/wargames/)
  discusses WOPR's fictional simulation and the movie's graphics.

The game's 10-unit unsheltered and 4-unit sheltered losses are arbitrary mechanics.
They are not real blast physics or an estimate of what shelter would do in a nuclear
attack. An 80-token strike therefore loses 800 game units without shelter or 320 with
shelter, capped by a region's remaining units. The recorded three-region sheltered
salvo lost 960 units. These values are verified from the unchanged `gtnw-0.2` rules
and competitive crisis-01-swap, decisions 5–7.

The recorded model inputs and quotes are preserved verbatim, including where the
models said "missiles." The narrator and explanatory labels call the represented
weapon tokens nuclear-armed ICBMs; no real weapon characteristics were added to the
original pilot inputs and no new model trials are implied by the terminology change.

Speech preparation uses `tools/pronunciations.json`: JSON → Jay-sawn (second vowel as in song) and WOPR → Whopper.
Visible captions retain JSON and WOPR. Use `tools/prepare_narration.py` before generating
speech so spoken spelling never leaks into the on-screen technical text.
