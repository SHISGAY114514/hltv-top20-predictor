"""Single current-model entry point."""
import argparse
import sys
from .pipeline import build, load, prepare
from .aggregate import score, validate
from .frozen_4_4 import BASELINE
from .forecast_4_6 import VERSION

def main(argv=None):
    parser = argparse.ArgumentParser(description=f"HTPM {VERSION} · 双 Major 年度预测")
    parser.add_argument("command", choices=("build", "validate", "refresh", "replay"))
    parser.add_argument("--model", choices=(VERSION, "4.5", *BASELINE, "4.3", "4.2", "4.1.1"),
                        default=VERSION, help=f"默认 {VERSION}")
    parser.add_argument("--input", help="可导入赛后数据包的旧版本使用，例如 --model 4.5 --input DIR")
    args = parser.parse_args(argv)
    if args.model in BASELINE and (args.input or args.command not in ("build", "validate")):
        parser.error(f"{args.model} uses the frozen 2026-11-17 snapshot for build and validate")
    try:
        if args.model == VERSION:
            if args.input or args.command=="refresh":
                parser.error("4.6 使用固定统计表。单独导入赛后包请用 --model 4.5 build --input DIR")
            if args.command=="replay":
                from .replay_4_6 import replay
                print(replay())
                return 0
            from .forecast_4_6 import calculate
            from .report_4_6 import publish
            result = calculate()
            path = publish(result, verify=args.command=="validate")
            print(result["version"], result["cutoff"], result["audit"]["eligible"], "players", path)
        elif args.model == "4.5":
            if args.command == "replay" and not args.input:
                from .replay_4_5 import replay
                print(replay())
                return 0
            if args.command not in ("build", "validate"):
                parser.error("4.5 supports build, validate and replay. For updated awards use build --input DIR")
            from .forecast_4_5 import calculate, RELEASE_SNAPSHOT
            from .forecast_4_2 import publish, STATES
            result = calculate(args.input)
            path = publish(result, verify=args.command=="validate")
            if args.command == "validate" and not args.input and path.parent.name != RELEASE_SNAPSHOT:
                raise ValueError(f"4.5 release differs from {RELEASE_SNAPSHOT}")
            print(result["version"], STATES[result["state"]], result["cutoff"], path)
        elif args.command == "replay":
            if args.model == "4.1.1" or args.input:
                parser.error("replay uses the fixed 2025 archive for 4.2/4.3")
            if args.model=="4.3":
                from .forecast_4_3 import replay
            else:
                from .forecast_4_2 import replay
            print(replay())
        elif args.command in ("build","validate","refresh") and args.model in ("4.2", "4.3", *BASELINE):
            from .forecast_4_2 import calculate, publish, refresh, STATES
            result = refresh(args.input,model=args.model) if args.command=="refresh" else calculate(args.input,model=args.model)
            print(STATES[result["state"]], result["cutoff"], publish(result, verify=args.command=="validate"))
        elif args.input or args.command=="refresh":
            parser.error("For this model --input and refresh are unavailable")
        elif args.command == "build":
            build()
        else:
            data, config, _ = prepare()
            validate(data, config)
            from .season_forecast import run
            base = score(data, config)
            if base != load("output/current/scores.json") or run(base,write=False) != load("output/forecast_4_1_1/scores.json"):
                raise ValueError("Forecast differs from saved result; run build")
            print("Validated 3.5 reference and all 4.1.1 rankings")
        return 0
    except (ValueError, KeyError, TypeError, OSError) as error:
        print("Error: " + str(error), file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
