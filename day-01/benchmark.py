import argparse
import os
import re
from collections import Counter
from math import prod
from pathlib import Path
from random import Random
from statistics import median, quantiles
from subprocess import PIPE, Popen, TimeoutExpired, run
from time import monotonic, perf_counter_ns, sleep


DAY = Path(__file__).resolve().parent
ROOT = DAY.parent
BINARIES = ROOT / "target" / "day-01" / "bench"


class ResidentLimit(Exception):
    pass


def workload(entries, distinct):
    first_key = -(distinct // 2)
    keys = list(range(first_key, first_key + distinct))
    random = Random(2026)
    numbers = keys + [random.choice(keys) for _ in range(entries - distinct)]
    counts = sorted(Counter(numbers).values(), reverse=True)
    payload = ("\n".join(map(str, numbers)) + "\n").encode()
    return payload, str(prod(counts[:3])).encode()


def check_result(command, returncode, stdout, stderr, expected):
    if returncode:
        error = stderr.decode(errors="replace")
        limit = re.search(r"dimension: (\w+), required: (\d+), limit: (\d+)", error)
        if limit:
            dimension, required, allowed = limit.groups()
            raise ResidentLimit(f"{dimension} requires {int(required):,}, with {int(allowed):,} allowed")
        ledger = re.search(
            r"ledger ([a-z ]+) capacity exceeded: retained (\d+), reserved (\d+), requested (\d+), maximum (\d+)",
            error,
        )
        if ledger:
            resource, retained, reserved, requested, maximum = ledger.groups()
            raise ResidentLimit(
                f"Ledger {resource} requires {int(requested):,}, with {int(maximum):,} allowed "
                f"({int(retained):,} retained and {int(reserved):,} reserved)"
            )
        raise RuntimeError(f"{command} exited {returncode}\n{error}")
    if stdout.splitlines()[-1:] != [expected]:
        raise RuntimeError(f"{command} expected {expected!r}, got {stdout!r}")


def timed_run(command, payload, expected):
    start = perf_counter_ns()
    result = run(command, cwd=ROOT, input=payload, capture_output=True, timeout=30)
    elapsed_ms = (perf_counter_ns() - start) / 1_000_000
    check_result(command, result.returncode, result.stdout, result.stderr, expected)
    return elapsed_ms


def stdin_to_answer(command, payload, expected):
    """Time the unmodified program after proving it has started reading stdin."""
    from array import array
    from fcntl import ioctl
    from select import select
    from termios import FIONREAD
    from tempfile import TemporaryFile

    read_fd, write_fd = os.pipe()
    with (os.fdopen(read_fd, "rb", buffering=0) as witness,
          os.fdopen(write_fd, "wb", buffering=0) as writer,
          TemporaryFile() as diagnostics):
        with Popen(command, cwd=ROOT, stdin=witness, stdout=PIPE, stderr=diagnostics) as child:
            try:
                # Every solver reads through EOF. Removing one real input byte
                # proves the child reached stdin, while the open pipe holds EOF.
                writer.write(payload[:1])
                queued = array("i", [1])
                deadline = monotonic() + 30
                while True:
                    ioctl(witness, FIONREAD, queued)
                    if queued[0] == 0 or child.poll() is not None:
                        break
                    if monotonic() >= deadline:
                        raise TimeoutExpired(command, 30)
                    sleep(0.0002)
                witness.close()
                os.set_blocking(writer.fileno(), False)
                remaining = memoryview(payload)[1:]
                received = bytearray()
                partial = b""
                elapsed_ms = None
                start = perf_counter_ns()
                deadline = monotonic() + 30
                while elapsed_ms is None:
                    timeout = deadline - monotonic()
                    if timeout <= 0:
                        raise TimeoutExpired(command, 30)
                    if not remaining and not writer.closed:
                        writer.close()
                    readers, writers, _ = select([child.stdout], [] if writer.closed else [writer], [], timeout)
                    if writers:
                        try:
                            sent = os.write(writer.fileno(), remaining)
                            remaining = remaining[sent:]
                        except BrokenPipeError:
                            writer.close()
                    if readers:
                        chunk = os.read(child.stdout.fileno(), 65536)
                        if not chunk:
                            break
                        received.extend(chunk)
                        *lines, partial = (partial + chunk).split(b"\n")
                        if any(line.removesuffix(b"\r") == expected for line in lines):
                            elapsed_ms = (perf_counter_ns() - start) / 1_000_000
                writer.close()
                stdout, _ = child.communicate(timeout=30)
                diagnostics.seek(0)
                check_result(command, child.returncode, bytes(received) + stdout, diagnostics.read(), expected)
                if elapsed_ms is None:
                    raise RuntimeError(f"{command} did not publish a complete answer line")
                return elapsed_ms
            finally:
                if child.poll() is None:
                    child.kill()


def benchmark(commands, cases, rounds, measure=timed_run):
    workloads = {case: workload(*case) for case in cases}
    samples = {}
    rejected = {}
    for case, (payload, expected) in workloads.items():
        for name, command in commands.items():
            key = (case, name)
            try:
                for _ in range(3):
                    measure(command, payload, expected)
            except ResidentLimit as error:
                if not name.startswith("Mech") or not name.endswith("interpreted"):
                    raise
                rejected[key] = error
            else:
                samples[key] = []

    random = Random(2026)
    order = list(samples)
    for _ in range(rounds):
        random.shuffle(order)
        for case, name in order:
            payload, expected = workloads[case]
            samples[(case, name)].append(measure(commands[name], payload, expected))

    for case, (payload, expected) in workloads.items():
        entries, distinct = case
        print(f"\n## {entries:,} entries across {distinct} distinct integers\n")
        print(f"Input size {len(payload):,} bytes. Expected answer `{expected.decode()}`.\n")
        print("| Implementation | Median (ms) | Middle 50% (ms) | Time / reference | Outcome |")
        print("| --- | ---: | ---: | ---: | --- |")
        for name in commands:
            key = (case, name)
            if key in rejected:
                print(f"| {name} | **Rejected** | — | — | {rejected[key]} |")
            else:
                times = samples[key]
                first, _, third = quantiles(times, method="inclusive")
                if name.endswith("interpreted") or name == "LuaJIT interpreter (-joff)":
                    reference, label = "LuaJIT interpreter (-joff)", "LuaJIT -joff"
                elif name.endswith(" JIT") or name == "LuaJIT with JIT (-jon)":
                    reference, label = "LuaJIT with JIT (-jon)", "LuaJIT -jon"
                else:
                    reference, label = "Rust release", "Rust"
                elapsed = median(times)
                multiple = elapsed / median(samples[(case, reference)])
                print(f"| {name} | {elapsed:.3f} | {first:.3f}–{third:.3f} "
                      f"| {multiple:.2f}× {label} | Completed |")


def main():
    parser = argparse.ArgumentParser(description="Time Day 1 CLI processes and check each result.")
    parser.add_argument("--mech", type=Path, help="path to a release Mech CLI for interpreted runs")
    parser.add_argument("--jit", type=Path, help="release hosted_jit executable for a fresh source-to-JIT run in each process")
    parser.add_argument("--raw-only", action="store_true", help="compare the raw program alone against Rust and LuaJIT")
    parser.add_argument("--stdin-to-answer", action="store_true",
                        help="on Unix, time from a confirmed first stdin read to the printed answer")
    parser.add_argument("--case", action="append", nargs=2, type=int, metavar=("ENTRIES", "DISTINCT"),
                        help="benchmark this input size and distinct-key count (repeatable)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--aot-only", action="store_true", help="benchmark the Mech AOT and Rust executables")
    modes.add_argument("--scale", action="store_true", help="scale Rust and Mech library AOT to one million entries")
    parser.add_argument(
        "--aot-dir", type=Path, default=BINARIES,
        help="directory containing the raw and library AOT executables",
    )
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    if args.rounds < 4:
        parser.error("--rounds must be at least 4")
    if args.scale and (args.case or args.raw_only):
        parser.error("--scale measures the library workload and supplies its own cases")
    if args.case and any(distinct < 3 or entries < distinct for entries, distinct in args.case):
        parser.error("each case needs at least three distinct keys and at least one entry per key")
    include_interpreters = not (args.aot_only or args.scale)
    if include_interpreters and args.mech is None:
        parser.error("--mech is required for interpreted runs")

    commands = {"Rust release": [BINARIES / "rust"]}
    if include_interpreters:
        interpreted = [args.mech.resolve(), "run", "--config", DAY / "run.mcfg", "--deny-default-capabilities"]
        commands.update({
            "LuaJIT interpreter (-joff)": ["luajit", "-joff", DAY / "lua.lua"],
            "LuaJIT with JIT (-jon)": ["luajit", "-jon", DAY / "lua.lua"],
            "Mech raw interpreted": [*interpreted, DAY / "raw.mec"],
        })
        if not args.raw_only:
            commands["Mech library interpreted"] = [*interpreted, DAY / "library.mec"]
        if args.jit:
            commands["Mech raw JIT"] = [args.jit.resolve(), DAY / "raw.mec", DAY / "run.mcfg"]
    launch = [DAY / "launch.json", "-", "--"]
    aot = args.aot_dir.resolve()
    if args.scale:
        cases = ((1000, 120), (10000, 120), (100000, 120), (1000000, 120))
    else:
        cases = [tuple(case) for case in args.case] if args.case else ((100, 12), (1000, 120))
        commands["Mech raw AOT"] = [aot / "raw", *launch]
    if not args.raw_only:
        commands["Mech library AOT"] = [aot / "library", *launch]
    if args.stdin_to_answer:
        print("Timing from the first confirmed stdin read to the answer line.")
    else:
        print("Timing from process launch through exit.")
    benchmark(commands, cases, args.rounds, stdin_to_answer if args.stdin_to_answer else timed_run)


if __name__ == "__main__":
    main()
