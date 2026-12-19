"""Confirm all executable identities and regenerate the 48 paired intervals."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/d) for d in ("stages","dispatch/tools")]
import screen,checks
from paired import checks as private_checks,inventory,pt,read,require


def pinned(folder):
    manifest=folder/"plan.sha256"
    require(pt.file_digest(manifest)=="d2bad7c6c0469b53c3bb94045f5b2fca7e3aaa8c33ceb7c9185b1761dc2bbccc",
            "changed schedule or controls")
    for line in manifest.read_text().splitlines():
        pin,name=line.split("  ")
        require(pt.file_digest(folder/name)==pin,"changed "+name)


def verify():
    if not __debug__: raise RuntimeError("assertions required")
    pinned(HERE)
    prev=HERE.parent/"records"
    old=inventory(prev)
    private_checks(prev,old)
    images=read(HERE/"images.json")
    require(images["base"]=={f"{d:02}-short":old[f"{d:02}-short"] for d in screen.DAYS},"changed baseline")
    require(len({v["exe"] for arm in images.values() for v in arm.values()})==30,"duplicate images")
    checks.verify(HERE)
    screen.report(HERE)


if __name__=="__main__":
    verify()
