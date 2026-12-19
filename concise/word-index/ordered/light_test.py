"""Run the compiler's own dense counting tests against cached release crates."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

src = Path(sys.argv[1]).resolve() / "hosts/gpu/src/native_artifact/program/thin/dense.rs"
deps = Path(sys.argv[2]).resolve() / "release/deps"
names = ["cranelift_" + s for s in ["codegen", "frontend", "jit", "module"]]
libs = [sorted(deps.glob(f"lib{name}-*.rlib"), key=lambda p: -p.stat().st_mtime_ns)
        for name in names]
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "counts.rs"
    path.write_text(f"#[path={json.dumps(str(src))}] mod dense;\n")
    print(subprocess.check_output(["rustc", "-V"], text=True).strip())
    for group in product(*libs):
        flags = ["rustc", "--edition=2024", "--test", "-Copt-level=1",
                 "-L", f"dependency={deps}", str(path)]
        for name, p in zip(names, group, strict=True):
            flags.extend(["--extern", f"{name}={p}"])
        result = subprocess.run([*flags, "--emit=metadata"], cwd=tmp, capture_output=True)
        if result.returncode == 0:
            break
    else:
        raise RuntimeError("No compatible cached Cranelift crates")
    for p in [src, src.with_name("dense_tests.rs"), *group]:
        print(p.name, sha256(p.read_bytes()).hexdigest())
    binary = Path(tmp) / "counts"
    subprocess.run([*flags, "-o", binary], cwd=tmp, check=True)
    tests = subprocess.check_output([binary, "--test-threads=1"], text=True)
    print(tests.rstrip())
    if "2 passed; 0 failed; 0 ignored" not in tests:
        raise ValueError("incomplete dense tests")
