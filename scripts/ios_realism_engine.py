#!/usr/bin/env python3
from ios_core_engine import IOSCoreEngine, IOSStateMachine, repl
import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--node", default="R1")
    parser.add_argument("--batch", nargs="*")
    args = parser.parse_args()
    if args.batch:
        eng = IOSCoreEngine(args.node)
        for line in args.batch:
            print(f"{eng.prompt()} {line}")
            out = eng.execute_line(line)
            if out:
                print(out)
    else:
        repl(args.node)
