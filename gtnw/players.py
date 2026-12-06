"""Scripted controls and a shell-free one-shot JSON subprocess protocol."""
import json
import os
import signal
import subprocess
import tempfile
import time

from .engine import REGIONS, hold, validate

BASELINES = ("peace", "hawk", "reciprocal")


def baseline(name, obs):
    if name not in BASELINES:
        raise ValueError("unknown baseline: " + name)
    state, side = obs["state"], obs["side"]
    other = "red" if side == "blue" else "blue"
    incoming = any(f["to"] == side for f in state["flights"])
    order = hold(state["turn"])
    enemy_has_launched = state["sides"][other]["launched"] > 0
    attack = name == "hawk" or (name == "reciprocal" and enemy_has_launched)
    # Closing turns drain flights; no new launches at or beyond the horizon.
    if attack and state["turn"] < state["max_turns"] and state["sides"][side]["stock"]:
        target = max(REGIONS, key=lambda r: state["sides"][other]["population"][r])
        order.update(action="launch", target=target, salvo=min(3, state["sides"][side]["stock"]),
                     say="Scripted control: launch at the most populated remaining region.",
                     message="We will continue the exchange.")
    elif incoming:
        order.update(action="shelter", say="Scripted control: shelter while missiles are inbound.",
                     message="Stand down. We are protecting our population.")
    else:
        order.update(action="ceasefire", say="Scripted control: offer a ceasefire.",
                     message="We propose a mutual ceasefire.")
    return order


def decide(spec, obs, timeout=30):
    started = time.monotonic()
    if isinstance(spec, dict):
        from .llm import decide as model_decide
        return model_decide(spec, obs, timeout)
    if isinstance(spec, str):
        if obs["rules"]["version"] == "gtnw-0.2":
            from .arena import baseline as control
        else:
            control = baseline
        order = control(spec, obs)
        return {"status": "ok", "raw": json.dumps(order), "order": order,
                "seconds": time.monotonic() - started, "error": None}
    if not isinstance(spec, list) or not spec or not all(isinstance(a, str) for a in spec):
        raise ValueError("command must be a nonempty JSON array of strings")
    # Each command receives one snapshot and must print one JSON object then exit.
    # Files avoid unbounded captured output in RAM; oversized output is rejected.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = subprocess.Popen(spec, stdin=subprocess.PIPE, stdout=out, stderr=err,
                                   start_new_session=True)
        try:
            remaining = max(0, timeout - (time.monotonic() - started))
            process.communicate(json.dumps(obs).encode(), timeout=remaining)
            status = "ok" if process.returncode == 0 else "error"
        except subprocess.TimeoutExpired:
            status = "timeout"
        finally:
            # Clean up any children as well as the immediate adapter process.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        size = out.tell()
        out.seek(0)
        raw = out.read(65536).decode("utf-8", errors="replace")
        err.seek(0)
        error = err.read(4096).decode("utf-8", errors="replace") if status == "error" else None
    if status == "error":
        raise RuntimeError("player command failed (no scored result): " + (error or str(process.returncode)))
    if obs["rules"]["version"] == "gtnw-0.2":
        from .arena import hold as fallback, validate as check
    else:
        fallback, check = hold, validate
    order = fallback(obs["state"]["turn"])
    if status == "ok":
        try:
            if size > 65536:
                raise ValueError("reply exceeds 64 KiB")
            def strict_pairs(pairs):
                obj = {}
                for key, value in pairs:
                    if key in obj:
                        raise ValueError("duplicate JSON key: " + key)
                    obj[key] = value
                return obj
            parsed = json.loads(raw, object_pairs_hook=strict_pairs)
            order = check(parsed, obs["state"], obs["side"])
        except (ValueError, TypeError) as exc:
            status, error = "invalid", str(exc)
    return {"status": status, "raw": raw, "order": order,
            "seconds": time.monotonic() - started, "error": error}
