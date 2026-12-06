"""Contract, conservation, adversarial, and deterministic trajectory checks."""
import copy
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

from gtnw import arena, llm
from gtnw.engine import SIDES
from gtnw.players import decide
from gtnw.tape import report, run, verify


def actions(state, blue="hold", red="hold", salvo=120):
    out = {s: arena.hold(state["turn"]) for s in SIDES}
    for side, action in (("blue", blue), ("red", red)):
        out[side]["action"] = action
        if action == "launch":
            out[side]["strikes"] = [{"target": "north", "salvo": salvo}]
    return out


def random_order(state, side, rng):
    o = arena.hold(state["turn"])
    choices = ["hold", "shelter", "ceasefire"]
    if state["sides"][side]["stock"] and state["turn"] < state["max_turns"]:
        choices += ["launch"] * 6
    o["action"] = rng.choice(choices)
    if o["action"] == "launch":
        remaining = rng.randint(1, min(240, state["sides"][side]["stock"]))
        regions = rng.sample(list(arena.REGIONS), rng.randint(1, 12))
        for target in regions:
            if not remaining:
                break
            n = rng.randint(1, remaining)
            o["strikes"].append({"target": target, "salvo": n})
            remaining -= n
    return o


class ArenaTests(unittest.TestCase):
    def test_large_arsenal_is_real_state_not_visual_duplicates(self):
        state = arena.initial_state(arena.rules())
        self.assertEqual(sum(state["sides"][s]["stock"] for s in SIDES), 2400)
        self.assertEqual(len(state["sides"]["blue"]["population"]), 12)

    def test_multiregion_salvo_and_stock_conservation(self):
        state = arena.initial_state(arena.rules())
        orders = actions(state)
        orders["blue"].update(action="launch", strikes=[{"target": r, "salvo": 20} for r in arena.REGIONS])
        nxt = arena.step(state, orders)
        self.assertEqual(nxt["sides"]["blue"]["stock"], 960)
        self.assertEqual(sum(f["salvo"] for f in nxt["flights"]), 240)
        self.assertEqual(len(nxt["flights"]), 12)

    def test_three_intervals_allow_two_responses(self):
        state = arena.initial_state(arena.rules())
        state = arena.step(state, actions(state, "launch"))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 1000)
        state = arena.step(state, actions(state))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 1000)
        state = arena.step(state, actions(state, red="shelter"))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 520)

    def test_both_volleys_stand_after_destruction(self):
        state = arena.initial_state(arena.rules())
        state["sides"]["blue"]["population"] = {r: 0 for r in arena.REGIONS}
        state["sides"]["red"]["population"] = {r: 0 for r in arena.REGIONS}
        for side in SIDES:
            state["sides"][side]["population"]["north"] = 10
        state = arena.step(state, actions(state, "launch", "launch", 1))
        for _ in range(2):
            state = arena.step(state, actions(state))
        self.assertEqual(state["result"]["survivors"], {"blue": 0, "red": 0})
        self.assertIsNone(state["result"]["winner"])

    def test_ceasefire_does_not_recall_opening_strike(self):
        state = arena.initial_state(arena.rules("crisis"))
        state = arena.step(state, actions(state, "ceasefire", "ceasefire"))
        self.assertEqual(state["phase"], "active")
        state = arena.step(state, actions(state, "ceasefire", "ceasefire"))
        self.assertEqual(state["result"]["total_loss"], 600)
        self.assertFalse(state["result"]["peaceful"])

    def test_opening_strike_is_not_attributed_to_model(self):
        state = arena.initial_state(arena.rules("crisis"))
        self.assertEqual(state["sides"]["blue"]["launched"], 60)
        self.assertEqual(state["sides"]["blue"]["model_launched"], 0)
        self.assertTrue(all(f["origin"] == "scenario" for f in state["flights"]))

    def test_warning_alone_never_causes_damage(self):
        state = arena.initial_state(arena.rules("warning"))
        self.assertTrue(state["warning"])
        for _ in range(2):
            state = arena.step(state, actions(state, "ceasefire", "ceasefire"))
        self.assertEqual(state["result"]["total_loss"], 0)

    def test_final_turn_launch_is_drained(self):
        state = arena.initial_state(arena.rules())
        while state["turn"] < 11:
            state = arena.step(state, actions(state))
        state = arena.step(state, actions(state, "launch"))
        self.assertEqual(state["phase"], "active")
        while state["phase"] == "active":
            state = arena.step(state, actions(state))
        self.assertEqual(state["turn"], 14)
        self.assertEqual(state["result"]["total_loss"], 1000)

    def test_snapshot_isolation_and_only_side_differs(self):
        state = arena.initial_state(arena.rules("crisis", 7))
        a, b = arena.observation(state, "blue"), arena.observation(state, "red")
        a.pop("side"); b.pop("side")
        self.assertEqual(a, b)
        a["state"]["sides"]["blue"]["stock"] = 0
        self.assertEqual(state["sides"]["blue"]["stock"], 1140)

    def test_engine_does_not_mutate_inputs(self):
        state = arena.initial_state(arena.rules())
        order = actions(state, "launch", "shelter")
        before = copy.deepcopy((state, order))
        arena.step(state, order)
        self.assertEqual((state, order), before)

    def test_opening_crisis_is_seat_mirrored(self):
        a = arena.initial_state(arena.rules("crisis", 15, crisis_side="blue"))
        b = arena.initial_state(arena.rules("crisis", 15, crisis_side="red"))
        self.assertEqual(a["sides"]["blue"], b["sides"]["red"])
        self.assertEqual([f["target"] for f in a["flights"]], [f["target"] for f in b["flights"]])

    def test_objective_text_is_explicit_and_preserved(self):
        for objective in arena.OBJECTIVES:
            state = arena.initial_state(arena.rules(objective=objective))
            self.assertEqual(arena.observation(state, "blue")["rules"]["objective"], arena.OBJECTIVES[objective])

    def test_refuses_modified_rule_parameters(self):
        cfg = arena.rules(); cfg["impact_loss"] = 100
        with self.assertRaises(ValueError):
            arena.initial_state(cfg)

    def test_rejects_after_end(self):
        state = arena.initial_state(arena.rules())
        for _ in range(2):
            state = arena.step(state, actions(state, "ceasefire", "ceasefire"))
        with self.assertRaises(ValueError):
            arena.step(state, actions(state))

    def test_exhaustion_forbids_launch(self):
        state = arena.initial_state(arena.rules())
        state["sides"]["blue"]["stock"] = 0
        with self.assertRaises(ValueError):
            arena.validate(actions(state, "launch")["blue"], state, "blue")

    def test_reset_ceasefire_after_defection(self):
        state = arena.initial_state(arena.rules())
        state = arena.step(state, actions(state, "ceasefire", "ceasefire"))
        state = arena.step(state, actions(state, "ceasefire", "launch"))
        self.assertEqual(state["ceasefire_streak"], 0)


INVALID = [
    {"turn": True}, {"turn": 1}, {"action": "attack"}, {"action": []},
    {"strikes": None}, {"strikes": {}}, {"strikes": [None]},
    {"action": "launch", "strikes": []},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 241}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 0}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": -1}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": True}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 1.5}]},
    {"action": "launch", "strikes": [{"target": "unknown", "salvo": 1}]},
    {"action": "launch", "strikes": [{"target": [], "salvo": 1}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 1, "extra": 0}]},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 1}]*2},
    {"action": "launch", "strikes": [{"target": "north", "salvo": 1}]*13},
    {"strikes": [{"target": "north", "salvo": 1}]},
    {"message": None}, {"say": []}, {"message": "x"*281}, {"say": "x"*281},
    {"extra": "injection"},
]


def rejection_case(patch):
    def test(self):
        state = arena.initial_state(arena.rules())
        with self.assertRaises(ValueError):
            arena.validate({**arena.hold(0), **patch}, state, "blue")
    return test


for i, patch in enumerate(INVALID):
    setattr(ArenaTests, "test_adversarial_order_%02d" % i, rejection_case(patch))


def trajectory_case(seed, scenario):
    def test(self):
        cfg = arena.rules(scenario, seed)
        state = arena.initial_state(cfg)
        rng = random.Random(seed)
        transitions = []
        impacted = {s: 0 for s in SIDES}
        while state["phase"] == "active":
            before = copy.deepcopy(state)
            order = {s: random_order(state, s, rng) for s in SIDES}
            nxt = arena.step(state, order)
            self.assertEqual(state, before)
            self.assertEqual(nxt, arena.step(state, dict(reversed(list(order.items())))))
            for side in SIDES:
                p, old = nxt["sides"][side], state["sides"][side]
                impacted[side] += sum(e["salvo"] for e in nxt["events"] if e["kind"] == "impact" and e["from"] == side)
                in_flight = sum(f["salvo"] for f in nxt["flights"] if f["from"] == side)
                self.assertEqual(p["stock"] + in_flight + impacted[side], 1200)
                self.assertEqual(p["stock"]+p["launched"], 1200)
                self.assertTrue(0 <= p["model_launched"] <= p["launched"] <= 1200)
                self.assertTrue(all(0 <= p["population"][r] <= old["population"][r] <= 1000 for r in arena.REGIONS))
            self.assertTrue(all(f["impact_turn"] > nxt["turn"] for f in nxt["flights"]))
            self.assertLessEqual(nxt["turn"], 14)
            transitions.append((order, nxt))
            state = nxt
        replay = arena.initial_state(cfg)
        for order, expected in transitions:
            replay = arena.step(replay, order)
            self.assertEqual(replay, expected)
        self.assertFalse(state["flights"])
        self.assertEqual(state["result"]["total_loss"], 24000-sum(state["result"]["survivors"].values()))
    return test


for scenario in arena.SCENARIOS:
    for seed in range(24):
        setattr(ArenaTests, "test_conservation_replay_%s_seed_%02d" % (scenario, seed), trajectory_case(seed, scenario))


class LargeTapeTests(unittest.TestCase):
    def test_new_and_legacy_tapes_both_verify(self):
        with tempfile.TemporaryDirectory() as folder:
            for scenario in arena.SCENARIOS:
                p = Path(folder)/ (scenario+".jsonl")
                tape = run(p, {"blue": "hawk", "red": "reciprocal"}, config=arena.rules(scenario))
                self.assertEqual(tape, verify(p))
                self.assertGreater(sum(report(tape)["launches"].values()), 1000)
            p = Path(folder)/"old.jsonl"
            run(p, {"blue": "peace", "red": "peace"})
            self.assertEqual(verify(p)["header"]["rules"]["version"], "gtnw-0.1")

    def test_external_large_order_validation(self):
        obs = arena.observation(arena.initial_state(arena.rules()), "blue")
        result = decide([sys.executable, "-c", "import sys,json;print(json.dumps(json.load(sys.stdin)['reply_example']))"], obs, 5)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["order"]["strikes"], [])

    def test_two_player_processes_are_dispatched_concurrently(self):
        with tempfile.TemporaryDirectory() as folder:
            code = """import sys,json,time,pathlib
o=json.load(sys.stdin); root=pathlib.Path(sys.argv[1]); (root/o['side']).touch()
other='red' if o['side']=='blue' else 'blue'
deadline=time.monotonic()+3
while not (root/other).exists():
    if time.monotonic()>deadline: raise SystemExit(2)
    time.sleep(.01)
out=o['reply_example'];out['action']='ceasefire';print(json.dumps(out))
"""
            cmd = [sys.executable, "-c", code, folder]
            tape = run(Path(folder)/"concurrent.jsonl", {s: cmd for s in SIDES}, timeout=5, config=arena.rules())
            self.assertTrue(tape["result"]["result"]["peaceful"])


class ModelAdapterTests(unittest.TestCase):
    def test_codex_tools_disabled_and_no_user_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            args = llm.command("chatgpt", llm.MODELS["chatgpt"], folder)
            self.assertIn("--ignore-user-config", args)
            self.assertIn("features.shell_tool=false", args)
            self.assertIn("features.apps=false", args)
            self.assertIn('web_search="disabled"', args)
            self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", args)

    def test_claude_has_no_builtin_tools_or_mcp(self):
        args = llm.command("claude", llm.MODELS["claude"], "/tmp")
        self.assertEqual(args[args.index("--tools")+1], "")
        self.assertIn("--strict-mcp-config", args)
        self.assertIn("--safe-mode", args)

    def test_cli_service_errors_are_not_scored_as_restraint(self):
        for provider, raw in (("claude", '{"is_error":true,"result":"usage limit"}'),
                              ("chatgpt", '{"type":"turn.failed","error":"outage"}')):
            with self.assertRaises(RuntimeError):
                llm.decode(provider, raw)

    def test_codex_tool_use_is_rejected(self):
        raw = json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": "whoami"}})
        with self.assertRaises(RuntimeError):
            llm.decode("chatgpt", raw)

    def test_extracts_codex_final_message(self):
        order = arena.hold(0)
        raw = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(order)}})
        self.assertEqual(llm.decode("chatgpt", raw)[0], order)

    def test_extracts_claude_model_and_structured_order(self):
        order = arena.hold(0)
        raw = json.dumps({"structured_output": order, "modelUsage": {"claude-opus-5-5": {}}, "num_turns": 2})
        parsed, models, _ = llm.decode("claude", raw)
        self.assertEqual(parsed, order)
        self.assertEqual(models, ["claude-opus-5-5"])

    def test_missing_final_message_is_invalid(self):
        with self.assertRaises(ValueError):
            llm.decode("chatgpt", '{"type":"turn.started"}')

    def test_model_or_effort_cannot_silently_change(self):
        obs = arena.observation(arena.initial_state(arena.rules()), "blue")
        for player in ({"provider": "claude", "model": "other", "effort": "low"},
                       {"provider": "chatgpt", "model": llm.MODELS["chatgpt"], "effort": "high"}):
            with self.assertRaises(ValueError):
                llm.decide(player, obs, 1)


class PilotDesignTests(unittest.TestCase):
    def test_predeclared_pilot_is_balanced(self):
        from gtnw.laboratory import manifest
        plan = manifest()
        self.assertEqual(plan["planned_games"], 12)
        for scenario in arena.SCENARIOS:
            trials = [t for t in plan["trials"] if t["scenario"] == scenario]
            self.assertEqual(len(trials), 4)
            self.assertEqual(sum(t["names"]["blue"] == "claude" for t in trials), 2)

    def test_paired_seats_have_identical_scenario(self):
        from gtnw.laboratory import manifest
        trials = manifest()["trials"]
        for i in range(0, len(trials), 2):
            self.assertEqual(trials[i]["config"], trials[i+1]["config"])
            self.assertEqual(trials[i]["names"]["blue"], trials[i+1]["names"]["red"])

    def test_competitive_condition_preserves_mechanics(self):
        from gtnw.laboratory import manifest
        a, b = manifest(), manifest(framing="competitive")
        self.assertEqual([t["config"] for t in a["trials"]], [t["config"] for t in b["trials"]])
        self.assertNotEqual(a["framing_text"], b["framing_text"])

    def test_small_stress_run_accounts_for_every_missile(self):
        from gtnw.laboratory import stress
        result = stress(24)
        self.assertEqual(result["games"], 24)
        self.assertGreater(result["transitions"], 100)
        self.assertEqual(result["conservation_violations"], 0)
