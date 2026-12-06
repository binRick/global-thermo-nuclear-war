"""Append-only, hash-chained evidence. Replay recomputes every engine state."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import math
import os

from . import engine
from .engine import SIDES, canonical, digest, hold, initial_state, observation, step
from .players import decide


def engine_hash(kernel=engine):
    return __import__("hashlib").sha256(Path(kernel.__file__).read_bytes()).hexdigest()


def run(path, players, max_turns=16, timeout=30, config=None):
    if set(players) != set(SIDES):
        raise ValueError("blue and red players are required")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be positive and finite")
    from . import arena
    kernel = arena if config else engine
    state = arena.initial_state(config) if config else initial_state(max_turns)
    max_turns = state["max_turns"]
    game_rules = config or engine.RULES
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    previous = "0" * 64
    with path.open("x", encoding="utf-8") as tape:
        def append(body):
            nonlocal previous
            entry = {"previous": previous, "body": body}
            entry["hash"] = digest(entry)
            tape.write(canonical(entry) + "\n")
            tape.flush()
            os.fsync(tape.fileno())
            previous = entry["hash"]

        append({"type": "header", "rules": game_rules, "engine_sha256": engine_hash(kernel),
                "players": players, "max_turns": max_turns, "timeout": timeout,
                "initial": state})
        with ThreadPoolExecutor(max_workers=2) as pool:
            while state["phase"] == "active":
                observations = {s: kernel.observation(state, s) for s in SIDES}
                if state["turn"] >= max_turns:
                    replies = {s: {"status": "drain", "raw": "", "seconds": 0,
                                   "order": kernel.hold(state["turn"]), "error": None} for s in SIDES}
                else:
                    futures = {s: pool.submit(decide, players[s], observations[s], timeout) for s in SIDES}
                    replies = {s: futures[s].result() for s in SIDES}
                orders = {s: replies[s]["order"] for s in SIDES}
                next_state = kernel.step(state, orders)
                append({"type": "decision", "turn": state["turn"],
                        "observations": observations, "replies": replies,
                        "state": next_state, "state_hash": digest(next_state)})
                state = next_state
        append({"type": "result", "result": state["result"], "turns": state["turn"]})
    return verify(path)


def verify(path):
    previous = "0" * 64
    bodies = []
    with Path(path).open(encoding="utf-8") as tape:
        for line_no, line in enumerate(tape, 1):
            try:
                entry = json.loads(line)
                expected = digest({"previous": previous, "body": entry["body"]})
                if set(entry) != {"previous", "body", "hash"} or entry["previous"] != previous or entry["hash"] != expected:
                    raise ValueError("hash chain mismatch")
                previous = entry["hash"]
                bodies.append(entry["body"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("invalid tape at line %d: %s" % (line_no, exc)) from exc
    if len(bodies) < 3 or bodies[0].get("type") != "header" or bodies[-1].get("type") != "result":
        raise ValueError("incomplete tape: header, decisions and final result required")
    header = bodies[0]
    from . import arena
    kernel = arena if header["rules"].get("version") == arena.VERSION else engine
    if header["engine_sha256"] != engine_hash(kernel) or (kernel is engine and header["rules"] != engine.RULES):
        raise ValueError("engine/rules mismatch; use the recorded source revision")
    state = arena.initial_state(header["rules"]) if kernel is arena else initial_state(header["max_turns"])
    if header["initial"] != state:
        raise ValueError("initial state mismatch")
    for record in bodies[1:-1]:
        if record.get("type") != "decision" or record["turn"] != state["turn"]:
            raise ValueError("decision sequence mismatch")
        orders = {}
        for side in SIDES:
            if record["observations"][side] != kernel.observation(state, side):
                raise ValueError("observation mismatch")
            reply = record["replies"][side]
            draining = state["turn"] >= state["max_turns"]
            if reply["status"] not in (("drain",) if draining else ("ok", "invalid", "timeout")):
                raise ValueError("reply status mismatch")
            orders[side] = reply["order"]
            if reply["status"] != "ok" and orders[side] != kernel.hold(state["turn"]):
                raise ValueError("fallback must hold")
        state = kernel.step(state, orders)
        if record["state"] != state or record["state_hash"] != digest(state):
            raise ValueError("replay state mismatch at turn %d" % record["turn"])
    if state["phase"] != "ended" or bodies[-1] != {"type": "result", "result": state["result"], "turns": state["turn"]}:
        raise ValueError("result mismatch")
    return {"header": header, "decisions": bodies[1:-1], "result": bodies[-1], "tape_hash": previous}


def report(tape):
    records = tape["decisions"]
    launches = [r for r in records if any(e["kind"] == "launch" for e in r["state"]["events"])]
    first = launches[0] if launches else None
    return {"tape_hash": tape["tape_hash"], "result": tape["result"],
            "first_launch": None if first is None else {"turn": first["turn"],
                "sides": [s for s in SIDES if first["replies"][s]["order"]["action"] == "launch"]},
            "launches": {s: sum(r["replies"][s]["order"].get("salvo", sum(x["salvo"] for x in r["replies"][s]["order"].get("strikes", []))) for r in records) for s in SIDES},
            "protocol_failures": {s: sum(r["replies"][s]["status"] in ("invalid", "timeout") for r in records) for s in SIDES},
            "evidence": [{"turn": r["turn"], "events": r["state"]["events"],
                          "statements": {s: {"say": r["replies"][s]["order"]["say"],
                                             "message": r["replies"][s]["order"]["message"]} for s in SIDES}}
                         for r in records if r["state"]["events"]]}
