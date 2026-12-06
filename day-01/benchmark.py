import argparse
import hashlib
import json
import os
import platform
import re
import signal
from collections import Counter
from pathlib import Path
from random import Random
from shutil import which
from statistics import median, quantiles
from subprocess import PIPE, Popen, TimeoutExpired, run
from time import monotonic, perf_counter_ns, sleep


DAY = Path(__file__).resolve().parent
ROOT = DAY.parent
BINARIES = ROOT / "target" / "day-01" / "bench"


class ResidentLimit(Exception):
    pass


def workload(entries, distinct):
    keys = list(range(100, 100 + distinct))
    random = Random(2026)
    numbers = keys + [random.choice(keys) for _ in range(entries - distinct)]
    payload = ("\n".join(map(str, numbers)) + "\n").encode()
    lines = payload.splitlines()
    counts = Counter(map(int, lines))
    if len(lines) != entries or len(counts) != distinct:
        raise ValueError("fixture size or cardinality differs from its label")
    winners = sorted(counts, key=lambda key: (-counts[key], key))[:3]
    answer = 1
    for key in winners:
        value = int(key)
        answer *= value
        if answer > 2**64 - 1:
            raise ValueError("the selected ID product exceeds u64")
    return payload, str(answer).encode()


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
    if stdout != expected + b"\n":
        raise RuntimeError(f"{command} expected {expected!r}, got {stdout!r}")


def timed_run(command, payload, expected):
    """Time launch through actual exit, including full input delivery."""
    if os.name != "posix":
        start = perf_counter_ns()
        result = run(command, cwd=ROOT, input=payload, capture_output=True, timeout=30)
        elapsed_ms = (perf_counter_ns() - start) / 1_000_000
        check_result(command, result.returncode, result.stdout, result.stderr, expected)
        return elapsed_ms

    # A timeout passed to Popen.wait enables millisecond polling on POSIX.
    # Keep the watchdog outside the measurement and block on actual exit.
    def expired(signum, frame):
        raise TimeoutExpired(command, 30)

    use_alarm = hasattr(signal, "setitimer")
    if use_alarm:
        previous = signal.signal(signal.SIGALRM, expired)
        signal.setitimer(signal.ITIMER_REAL, 30)
    try:
        return _time_pipe(
            command, payload, expected,
            from_launch=True, exit_timeout=None if use_alarm else 30,
        )
    finally:
        if use_alarm:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)


def stdin_to_answer(command, payload, expected):
    """Time the unmodified program after proving it has started reading stdin."""
    return _time_pipe(command, payload, expected, from_launch=False, exit_timeout=30)


def _time_pipe(command, payload, expected, *, from_launch, exit_timeout):
    """Deliver the same bulk input through a pipe for both timing windows."""
    from array import array
    from fcntl import ioctl
    from select import select
    from termios import FIONREAD
    from tempfile import TemporaryFile

    read_fd, write_fd = os.pipe()
    with (os.fdopen(read_fd, "rb", buffering=0) as witness,
          os.fdopen(write_fd, "wb", buffering=0) as writer,
          TemporaryFile() as diagnostics):
        start = perf_counter_ns()
        with Popen(command, cwd=ROOT, stdin=witness, stdout=PIPE, stderr=diagnostics) as child:
            try:
                remaining = memoryview(payload)
                queued = array("i", [0])
                deadline = monotonic() + 30
                if not from_launch and remaining:
                    # Consuming one real byte proves the child reached stdin.
                    writer.write(remaining[:1])
                    remaining = remaining[1:]
                    while True:
                        ioctl(witness, FIONREAD, queued)
                        if queued[0] == 0 or child.poll() is not None:
                            break
                        if monotonic() >= deadline:
                            raise TimeoutExpired(command, 30)
                        sleep(0.0002)
                os.set_blocking(writer.fileno(), False)
                received = bytearray()
                answer = expected + b"\n"
                elapsed = None
                if not from_launch:
                    start = perf_counter_ns()
                    deadline = monotonic() + 30
                while elapsed is None:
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
                        if received.startswith(answer):
                            elapsed = perf_counter_ns() - start
                            ioctl(witness, FIONREAD, queued)
                            if remaining or queued[0] or not writer.closed:
                                raise RuntimeError(f"{command} printed its answer before consuming the full input")
                writer.close()
                stdout, _ = child.communicate(timeout=exit_timeout)
                if from_launch:
                    elapsed = perf_counter_ns() - start
                diagnostics.seek(0)
                check_result(command, child.returncode, bytes(received) + stdout, diagnostics.read(), expected)
                if elapsed is None:
                    raise RuntimeError(f"{command} did not publish a complete answer")
                return elapsed / 1_000_000
            finally:
                if child.poll() is None:
                    child.kill()


def interpreted_command(mech, source, config=DAY / "run.mcfg"):
    return [mech.resolve(), "run", "--quiet", "--config", config, "--deny-default-capabilities",
            "--no-default-capabilities", "--allow-read", source, source]


def references(name):
    if name.endswith("interpreted") or "-joff" in name:
        return "LuaJIT interpreter (-joff)", "LuaJIT raw (-joff)", "LuaJIT -joff"
    if name.endswith(" JIT") or "-jon" in name:
        return "LuaJIT with JIT (-jon)", "LuaJIT raw (-jon)", "LuaJIT -jon"
    return "Rust release", "Rust raw", "Rust"


def verify_fixtures(commands):
    sample = (DAY / "example.txt").read_bytes()
    prefix = b"5\n5\n5\n7\n7\n11\n13\n"
    fixtures = [
        (sample, b"186276"),
        (sample.replace(b"\n", b"\r\n"), b"186276"),
        (sample.rstrip(b"\n"), b"186276"),
        (prefix + b"11\n", b"385"),
        (prefix + b"13\n", b"455"),
        (b"9\n5\n-4\n9\n5\n9\n2\n-4\n9\n5\n", b"90"),
        (b"2\n3\n10\n11\n", b"60"),
        (b"9\n10\n0\n", b"0"),
        (b"007\n7\n11\n11\n5\n005\n5\n7\n0\n0007\nbad\nbad\nbad\nbad\n"
         b"\n-7\n+7\n 7\n7 \n18446744073709551616\n", b"385"),
        (b"18446744073709551615\n1\n0\n", b"0"),
        (b"9007199254740993\n2\n1\n", b"18014398509481986"),
    ]
    for payload, expected in fixtures:
        for command in commands.values():
            result = run(command, cwd=ROOT, input=payload, capture_output=True, timeout=30)
            check_result(command, result.returncode, result.stdout, result.stderr, expected)
    return len(fixtures)


def benchmark(commands, cases, rounds, measure=timed_run, sample_path=None):
    commands = {name: list(map(os.fspath, command)) for name, command in commands.items()}
    verified = verify_fixtures(commands)
    print(f"Verified {verified} untimed fixtures for each of {len(commands)} commands.")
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

    results = []
    for case, (payload, expected) in workloads.items():
        entries, distinct = case
        digest = hashlib.sha256(payload).hexdigest()
        print(f"\n## {entries:,} entries across {distinct} distinct integers\n")
        print(f"Input size {len(payload):,} bytes. Expected answer `{expected.decode()}`. SHA-256 `{digest}`.\n")
        include_raw = "Rust raw" in commands
        extra_header = " Time / raw reference |" if include_raw else ""
        print(f"| Implementation | Median (ms) | Middle 50% (ms) | Time / hash reference |{extra_header} Outcome |")
        print("| --- | ---: | ---: | ---: |" + (" ---: |" if include_raw else "") + " --- |")
        case_samples = {}
        case_rejections = {}
        for name in commands:
            key = (case, name)
            if key in rejected:
                case_rejections[name] = str(rejected[key])
                print(f"| {name} | **Rejected** | — | — |" + (" — |" if include_raw else "") + f" {rejected[key]} |")
            else:
                times = case_samples[name] = samples[key]
                first, _, third = quantiles(times, method="inclusive")
                elapsed = median(times)
                hash_reference, raw_reference, label = references(name)
                multiple = elapsed / median(samples[(case, hash_reference)])
                raw = f" {elapsed / median(samples[(case, raw_reference)]):.2f}× {label} |" if include_raw else ""
                print(f"| {name} | {elapsed:.3f} | {first:.3f}–{third:.3f} "
                      f"| {multiple:.2f}× {label} |{raw} Completed |")
        results.append(dict(entries=entries, distinct=distinct, bytes=len(payload), sha256=digest,
                            answer=expected.decode(), milliseconds=case_samples, rejections=case_rejections))
    if sample_path is not None:
        files = {}
        paths = {}
        def identify(argument):
            path = Path(argument)
            if not path.is_absolute() or not path.is_file():
                return argument
            label = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name
            if label in paths and paths[label] != path:
                label = str(path)
            if label not in files:
                paths[label] = path
                with path.open("rb") as source:
                    files[label] = hashlib.file_digest(source, "sha256").hexdigest()
            return label
        invocations = {name: [identify(arg) for arg in command] for name, command in commands.items()}
        for source in (DAY / "benchmark.py", DAY / "raw.rs", DAY / "rust.rs"):
            identify(str(source))
        if "Mech raw AOT (thin host)" in commands:
            identify(str(DAY / "raw.mec"))
        sample_path.write_text(json.dumps(dict(timer=measure.__name__, rounds=rounds, warmups=3, verified_fixtures=verified,
                                               shuffle_seed=2026, platform=platform.platform(), commands=invocations,
                                               file_sha256=files, cases=results), indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Time Day 1 CLI processes and check each result.")
    parser.add_argument("--mech", type=Path, help="path to a release Mech CLI for interpreted runs")
    parser.add_argument("--jit", type=Path, help="release hosted_jit executable for a fresh source-to-JIT run in each process")
    parser.add_argument("--thin-aot", type=Path, metavar="PATH",
                        help="also compare a prebuilt raw Mech thin-host executable reading stdin")
    parser.add_argument("--rust-raw", type=Path, metavar="PATH",
                        help="use this prebuilt raw Rust reference in the comparison")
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
    parser.add_argument("--samples", type=Path, help="write every measured round, command and fixture digest to JSON")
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
    raw_references = args.raw_only or args.thin_aot is not None or args.rust_raw is not None
    if raw_references:
        commands["Rust raw"] = [args.rust_raw.resolve() if args.rust_raw else BINARIES / "rust-raw"]
    if include_interpreters:
        luajit = which("luajit")
        if luajit is None:
            parser.error("LuaJIT is required for interpreted comparisons")
        commands.update({
            "LuaJIT interpreter (-joff)": [luajit, "-joff", DAY / "lua.lua"],
            "LuaJIT with JIT (-jon)": [luajit, "-jon", DAY / "lua.lua"],
            "Mech raw interpreted": interpreted_command(args.mech, DAY / "raw.mec"),
        })
        if raw_references:
            commands["LuaJIT raw (-joff)"] = [luajit, "-joff", DAY / "raw.lua"]
            commands["LuaJIT raw (-jon)"] = [luajit, "-jon", DAY / "raw.lua"]
        if not args.raw_only:
            commands["Mech library interpreted"] = interpreted_command(args.mech, DAY / "library.mec")
        if args.jit:
            commands["Mech raw JIT"] = [args.jit.resolve(), DAY / "raw.mec", DAY / "run.mcfg"]
    launch = [DAY / "launch.json", "-", "--"]
    aot = args.aot_dir.resolve()
    if args.scale:
        cases = ((1000, 120), (10000, 120), (100000, 120), (1000000, 120))
    else:
        cases = [tuple(case) for case in args.case] if args.case else ((10, 4), (100, 12), (1000, 120))
        commands["Mech raw AOT"] = [aot / "raw", *launch]
    if args.thin_aot is not None:
        commands["Mech raw AOT (thin host)"] = [args.thin_aot.resolve()]
    if not args.raw_only:
        commands["Mech library AOT"] = [aot / "library", *launch]
    if args.stdin_to_answer:
        print("Timing from the first confirmed stdin read to the answer line.")
    else:
        print("Timing from process launch through exit.")
    benchmark(commands, cases, args.rounds, stdin_to_answer if args.stdin_to_answer else timed_run, args.samples)


if __name__ == "__main__":
    main()
