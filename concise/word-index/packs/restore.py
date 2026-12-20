"""Stage exact local copies from a previous visit if the original temporary root expired."""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"stages"))
from paired import baseline, inputs, require, ROOT_DIR, pt


def restore(visit, target):
    os.umask(0o077)
    target.mkdir(mode=0o700)
    expected = inputs()
    for label, group in expected.items():
        for source, dest, tag in [("input/8","input/8","input"), ("answers/base","answers/08-short","stdout")]:
            data = (visit/label/source).read_bytes()
            require(pt.digest(data) == group["08-short"][tag], "mismatched "+label+" "+tag)
            out = target/"private/daily"/label/dest
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    tools = baseline(ROOT_DIR)["tools"]
    (target/"trial").mkdir()
    for name, digest in tools.items():
        if name == "protocol.py":
            continue  # The pilot regenerates and pins this per day.
        data = (visit/"original"/name).read_bytes()
        require(pt.digest(data) == digest, "mismatched "+name)
        (target/"trial"/name).write_bytes(data)
    print(len(expected), "input/answer pairs and", len(tools)-1, "tools verified")


if __name__=="__main__":
    restore(*(Path(arg) for arg in sys.argv[1:]))
