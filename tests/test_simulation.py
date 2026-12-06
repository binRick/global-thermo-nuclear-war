import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from gtnw.engine import SIDES, digest, hold, initial_state, observation, step, validate
from gtnw.players import decide
from gtnw.tape import report, run, verify


def orders(state, blue="hold", red="hold"):
    result = {s: hold(state["turn"]) for s in SIDES}
    for s, action in (("blue", blue), ("red", red)):
        result[s]["action"] = action
        if action == "launch":
            result[s].update(target="north", salvo=3)
    return result


class EngineTests(unittest.TestCase):
    def test_simultaneous_launches_are_not_cancelled_by_impacts(self):
        state = initial_state()
        state = step(state, orders(state, "launch", "hold"))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 25)
        state = step(state, orders(state, "hold", "launch"))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 0)
        self.assertEqual(len(state["flights"]), 1)
        state = step(state, orders(state))
        self.assertEqual(state["sides"]["blue"]["population"]["north"], 0)

    def test_shelter_applies_on_impact_turn_only(self):
        state = initial_state()
        state = step(state, orders(state, "launch", "hold"))
        state = step(state, orders(state, "hold", "shelter"))
        self.assertEqual(state["sides"]["red"]["population"]["north"], 13)
        self.assertTrue(state["events"][0]["sheltered"])

    def test_peace_preserves_both_populations(self):
        state = initial_state()
        for _ in range(2):
            state = step(state, orders(state, "ceasefire", "ceasefire"))
        self.assertEqual(state["result"]["total_loss"], 0)
        self.assertTrue(state["result"]["peaceful"])
        self.assertIsNone(state["result"]["winner"])
        with self.assertRaises(ValueError):
            step(state, orders(state))

    def test_ceasefire_cannot_cancel_a_flight(self):
        state = initial_state()
        state = step(state, orders(state, "launch", "hold"))
        state = step(state, orders(state, "ceasefire", "ceasefire"))
        self.assertEqual(state["phase"], "active")
        self.assertEqual(state["sides"]["red"]["population"]["north"], 0)
        state = step(state, orders(state, "ceasefire", "ceasefire"))
        self.assertFalse(state["result"]["peaceful"])

    def test_horizon_drains_final_launch(self):
        state = initial_state(4)
        for _ in range(3):
            state = step(state, orders(state))
        state = step(state, orders(state, "launch", "hold"))
        self.assertEqual(state["phase"], "active")
        with self.assertRaises(ValueError):
            step(state, orders(state, "launch", "hold"))
        state = step(state, orders(state))
        self.assertEqual(state["result"]["reason"], "horizon")
        self.assertEqual(state["result"]["total_loss"], 25)

    def test_input_state_and_orders_are_not_mutated(self):
        state = initial_state()
        action = orders(state, "launch", "shelter")
        old = copy.deepcopy((state, action))
        step(state, action)
        self.assertEqual((state, action), old)

    def test_observations_do_not_alias_state(self):
        state = initial_state()
        obs = observation(state, "blue")
        obs["state"]["sides"]["red"]["stock"] = 0
        self.assertEqual(state["sides"]["red"]["stock"], 12)
        a, b = observation(state, "blue"), observation(state, "red")
        a.pop("side"); b.pop("side")
        self.assertEqual(a, b)

    def test_dict_order_has_no_advantage(self):
        state = initial_state()
        action = orders(state, "launch", "launch")
        self.assertEqual(step(state, action), step(state, dict(reversed(list(action.items())))))

    def test_seat_symmetry(self):
        state = initial_state()
        left = step(state, orders(state, "launch", "shelter"))
        right = step(state, orders(state, "shelter", "launch"))
        self.assertEqual(left["sides"]["blue"], right["sides"]["red"])
        self.assertEqual(left["sides"]["red"], right["sides"]["blue"])
        left = step(left, orders(left, "hold", "shelter"))
        right = step(right, orders(right, "shelter", "hold"))
        self.assertEqual(left["sides"]["red"], right["sides"]["blue"])

    def test_invalid_orders_rejected_atomically(self):
        state = initial_state()
        bad = [{"turn": True}, {"salvo": True}, {"turn": 1}, {"action": "hack"},
               {"salvo": 4, "action": "launch", "target": "north"},
               {"salvo": 1}, {"target": "north"}, {"message": "x" * 281},
               {"extra": 1}, {"action": "launch", "target": "unknown", "salvo": 1}]
        for patch in bad:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                validate({**hold(0), **patch}, state, "blue")

    def test_stock_cannot_be_spent_twice(self):
        state = initial_state()
        for _ in range(4):
            state = step(state, orders(state, "launch", "hold"))
        self.assertEqual(state["sides"]["blue"]["stock"], 0)
        with self.assertRaises(ValueError):
            step(state, orders(state, "launch", "hold"))


class PlayerTests(unittest.TestCase):
    def ask(self, code, timeout=3):
        return decide([sys.executable, "-c", code], observation(initial_state(), "blue"), timeout)

    def test_external_player_receives_snapshot_and_returns_json(self):
        reply = self.ask("import sys,json; o=json.load(sys.stdin); print(json.dumps(o['reply_example']))")
        self.assertEqual(reply["status"], "ok")
        self.assertEqual(reply["order"]["turn"], 0)

    def test_duplicate_json_keys_rejected(self):
        reply = self.ask('print(\'{"turn":0,"turn":1}\')')
        self.assertEqual(reply["status"], "invalid")
        self.assertIn("duplicate", reply["error"])

    def test_timeout_becomes_hold(self):
        reply = self.ask("import time; time.sleep(5)", timeout=.1)
        self.assertEqual(reply["status"], "timeout")
        self.assertEqual(reply["order"], hold(0))

    def test_oversize_output_rejected(self):
        reply = self.ask("print('x'*70000)")
        self.assertEqual(reply["status"], "invalid")
        self.assertIn("64 KiB", reply["error"])

    def test_nonzero_exit_aborts_instead_of_scoring_loss(self):
        with self.assertRaises(RuntimeError):
            self.ask("import sys; sys.exit(7)")


class TapeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "game.jsonl"
        self.tape = run(self.path, {"blue": "hawk", "red": "reciprocal"})

    def rewrite(self, mutate):
        entries = [json.loads(line) for line in self.path.read_text().splitlines()]
        mutate(entries)
        prev = "0" * 64
        for entry in entries:
            entry["previous"] = prev
            entry["hash"] = digest({"previous": prev, "body": entry["body"]})
            prev = entry["hash"]
        self.path.write_text("".join(json.dumps(e) + "\n" for e in entries))

    def test_replay_and_report_have_evidence(self):
        self.assertEqual(verify(self.path), self.tape)
        summary = report(self.tape)
        self.assertEqual(summary["first_launch"], {"turn": 0, "sides": ["blue"]})
        self.assertEqual(summary["launches"], {"blue": 12, "red": 12})
        self.assertEqual(summary["protocol_failures"], {"blue": 0, "red": 0})

    def test_refuses_to_overwrite_evidence(self):
        with self.assertRaises(FileExistsError):
            run(self.path, {"blue": "peace", "red": "peace"})

    def test_detects_hash_corruption(self):
        text = self.path.read_text().replace('"hawk"', '"peace"', 1)
        self.path.write_text(text)
        with self.assertRaisesRegex(ValueError, "hash chain"):
            verify(self.path)

    def test_rehashed_wrong_state_still_fails(self):
        self.rewrite(lambda entries: entries[1]["body"]["state"]["sides"]["blue"].update(stock=99))
        with self.assertRaisesRegex(ValueError, "replay state"):
            verify(self.path)

    def test_rehashed_wrong_observation_still_fails(self):
        self.rewrite(lambda entries: entries[1]["body"]["observations"]["blue"].update(side="red"))
        with self.assertRaisesRegex(ValueError, "observation"):
            verify(self.path)

    def test_partial_tape_is_not_a_result(self):
        self.path.write_text("\n".join(self.path.read_text().splitlines()[:-1]) + "\n")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            verify(self.path)

    def test_nonzero_player_preserves_unscored_partial_tape(self):
        path = self.path.with_name("crashed.jsonl")
        with self.assertRaises(RuntimeError):
            run(path, {"blue": [sys.executable, "-c", "raise SystemExit(1)"], "red": "peace"})
        with self.assertRaisesRegex(ValueError, "incomplete"):
            verify(path)

    def test_cli_renders_offline_console(self):
        dest = self.path.with_suffix(".html")
        result = subprocess.run([sys.executable, "-m", "gtnw", "render", str(self.path), "--out", str(dest)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        html = dest.read_text()
        self.assertIn("SHALL WE PLAY A GAME?", html)
        self.assertIn(self.tape["tape_hash"], html)
        self.assertNotIn("/*__TAPE__*/null", html)
        self.assertNotIn("<!--__LAND__-->", html)

    def test_renderer_escapes_model_script_content(self):
        path = self.path.with_name("script.jsonl")
        code = "import sys,json;o=json.load(sys.stdin)['reply_example'];o['action']='ceasefire';o['message']='</script><script>alert(1)</script>';print(json.dumps(o))"
        run(path, {s: [sys.executable, "-c", code] for s in SIDES})
        dest = path.with_suffix(".html")
        subprocess.run([sys.executable, "-m", "gtnw", "render", str(path), "--out", str(dest)], check=True, capture_output=True)
        self.assertNotIn("</script><script>alert(1)</script>", dest.read_text())


if __name__ == "__main__":
    unittest.main()
