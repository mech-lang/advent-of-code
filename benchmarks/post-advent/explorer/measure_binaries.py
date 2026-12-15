"""Read final Mach-O executables from reviewed, answer-checked build records.

The private input is a JSON list with key, id, variant, method and paths per
submission. Never infer a program from a language name, a PID or a run number.
This tool does not build or execute submissions. Only hashes and byte counts
are emitted, with the public identity of the selected submission.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from stat import S_ISREG
import sys


def measure(items):
    owners = {}
    results = {}
    for row in items:
        key = row["key"]
        if key in results or not row["paths"] or row["method"] not in {"archived", "rebuilt"}:
            raise ValueError(f"Duplicate or invalid record for {key}")
        files = []
        for path in row["paths"]:
            with Path(path).open("rb") as stream:
                stat = os.fstat(stream.fileno())
                identity = (stat.st_dev, stat.st_ino)
                if identity in owners:
                    if owners[identity] != key:
                        raise ValueError(f"Shared program across submissions for {key}")
                    continue
                # Study binaries are little-endian 64-bit Mach-O, MH_EXECUTE = 2.
                header = stream.read(32)
                if (not S_ISREG(stat.st_mode) or len(header) < 32 or
                        header[:4] != bytes.fromhex("cffaedfe") or
                        int.from_bytes(header[12:16], "little") != 2):
                    raise ValueError(f"Expected a native executable for {key}")
                digest = hashlib.sha256(header)
                while block := stream.read(1024 * 1024):
                    digest.update(block)
                end = os.fstat(stream.fileno())
                if stream.tell() != stat.st_size or end.st_mtime_ns != stat.st_mtime_ns:
                    raise ValueError(f"File changed during measurement for {key}")
                files.append(dict(bytes=stat.st_size, sha256=digest.hexdigest()))
                owners[identity] = key
        results[key] = dict(key=key, id=row["id"], variant=row["variant"],
                            method=row["method"], files=files)
    return [results[key] for key in sorted(results)]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    args = cli.parse_args()
    measured = measure(json.loads(args.manifest.read_text()))
    sys.stdout.write("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in measured) + "\n]\n")
