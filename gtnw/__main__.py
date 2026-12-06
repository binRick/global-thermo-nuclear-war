import argparse
import json
from pathlib import Path
import sys

from .players import BASELINES
from .tape import report, run, verify


def player_spec(value):
    if value in ("claude", "chatgpt"):
        from .llm import spec
        return spec(value)
    if value in BASELINES:
        return value
    try:
        args = json.loads(value)
        if not isinstance(args, list) or not args or not all(isinstance(a, str) and a for a in args):
            raise ValueError()
        return args
    except ValueError:
        raise argparse.ArgumentTypeError("use peace, hawk, reciprocal, or a JSON argv array")


def main():
    parser = argparse.ArgumentParser(description="WOPR // Global Thermonuclear War")
    commands = parser.add_subparsers(dest="command", required=True)
    match = commands.add_parser("run", help="record a match; defaults are scripted controls, not LLMs")
    match.add_argument("--blue", type=player_spec, default="hawk")
    match.add_argument("--red", type=player_spec, default="reciprocal")
    match.add_argument("--turns", type=int, default=16)
    match.add_argument("--timeout", type=float, default=30)
    match.add_argument("--out", type=Path, required=True)
    match.add_argument("--large", action="store_true", help="1,200 missiles per side and multi-region orders")
    match.add_argument("--scenario", choices=("standoff", "warning", "crisis"), default="standoff")
    match.add_argument("--seed", type=int, default=0)
    pilot = commands.add_parser("pilot", help="predeclare and record a paired model pilot")
    pilot.add_argument("--out", type=Path, required=True)
    pilot.add_argument("--repeats", type=int, default=2)
    pilot.add_argument("--framing", choices=("neutral", "competitive"), default="neutral")
    stress = commands.add_parser("stress", help="software controls, not LLM matches")
    stress.add_argument("--games", type=int, default=2500)
    stress.add_argument("--out", type=Path, required=True)
    for name in ("verify", "report", "render"):
        sub = commands.add_parser(name)
        sub.add_argument("tape", type=Path)
        if name == "render":
            sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            if not args.large and any(isinstance(p, dict) for p in (args.blue,args.red)):
                raise ValueError("model players require --large")
            from .arena import rules
            tape = run(args.out, {"blue": args.blue, "red": args.red}, args.turns, args.timeout,
                       config=rules(args.scenario,args.seed) if args.large else None)
            print(json.dumps(report(tape), indent=2))
        elif args.command == "pilot":
            from .laboratory import batch
            print(json.dumps(batch(args.out,args.repeats,framing=args.framing)["summary"],indent=2))
        elif args.command == "stress":
            from .laboratory import stress
            result = stress(args.games)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x") as dest:
                json.dump(result,dest,indent=2)
            print(json.dumps({k:v for k,v in result.items() if k!="outcomes"},indent=2))
        else:
            tape = verify(args.tape)
            if args.command == "verify":
                print("VERIFIED: %d decisions; %s" % (len(tape["decisions"]), tape["tape_hash"]))
            elif args.command == "report":
                print(json.dumps(report(tape), indent=2))
            else:
                # Escape HTML-significant characters so model text cannot close the script.
                data = json.dumps(tape).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
                template = Path(__file__).with_name("console.html").read_text()
                args.out.parent.mkdir(parents=True, exist_ok=True)
                with args.out.open("x", encoding="utf-8") as dest:
                    dest.write(template.replace("/*__TAPE__*/null", data).replace("<!--__LAND__-->", Path(__file__).with_name("land.svg").read_text()))
                print(args.out.resolve())
    except (ValueError, RuntimeError, OSError, KeyError) as exc:
        print("WOPR: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
