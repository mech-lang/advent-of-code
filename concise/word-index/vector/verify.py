"""Verify the release builds against the pinned on/off study. No executable is needed."""
import csv
from pathlib import Path
import sys

import oracle

ROOT = Path(__file__).resolve().parent
for module in ("stages","joins","cuts","dispatch/tools"):
    sys.path.insert(0,str(ROOT.parent/module))
from paired import checks, compare, inventory, pt, read, require
import boundaries

OLD = ROOT.parent/"records"
TRIAL = ROOT.parent/"packs"


def public(compilers):
    with (TRIAL/"images.csv").open() as f:
        images = {(row["name"],row["arm"]):row for row in csv.DictReader(f)}
    data = ROOT/"classifier"
    builds = read(data/"builds.json")
    require(list(builds)==[a+"/"+s for a in boundaries.ARMS for s in boundaries.FORMS], "public programs")
    with (data/"cases.csv").open() as f:
        log = csv.reader(f)
        require(next(log)=="variant image case payload code stdout stderr".split(), "case header")
        for key,build in builds.items():
            side,form = key.split("/")
            variant = "stock" if side=="prior" else "packed"
            record = images[form,variant]
            require(build == dict(compiler=compilers[variant], source=pt.file_digest(ROOT.parent/"cuts"/(form+".mec")),
                       host=read(TRIAL/"transfer/ids.json")[variant]["host.o"], obj=record["object"],
                       exe=record["exe"]), "unmatched transfer program")
            for case in boundaries.stream():
                require(next(log)==[key,build["exe"],*boundaries.identity(*case)], "boundary")
        require(next(log,None) is None and read(data/"errors.json")==[], "extra rows or failures")


def fresh(compilers):
    receipts = read(ROOT/"identities.json")
    require(list(receipts)==[f"{arm}-{d}" for d in oracle.DIVISORS for arm in ("scalar","release")],
            "missing generated program")
    seed = int((ROOT/"seed.txt").read_text())
    patch = (ROOT/"source.patch").read_text()
    code = "\n".join(line[1:] for line in patch.splitlines() if line.startswith("+"))
    template = code.split("fn public_thin_host_checks_independent_cursor_pairs()",1)[1].split('r#"',1)[1].split('"#;',1)[0]
    with (ROOT/"generated.csv").open() as f:
        log = csv.reader(f)
        require(next(log)==oracle.FIELDS, "generated header")
        for div in oracle.DIVISORS:
            a,b = (receipts[f"{arm}-{div}"] for arm in ("scalar","release"))
            vector = div & (div-1) == 0
            require(a["vector_sqrt"] == 0 and b["vector_sqrt"] == (2 if vector else 0),
                    "missing SIMD or unexpected fallback")
            require(a["source"]==b["source"]==pt.digest(template.replace("DIVISOR",str(div)).encode()),
                    "changed generated source")
            require(a["compiler"]==compilers["stock"] and b["compiler"]==compilers["packed"],
                    "compiler identity")
            require((a["obj"]!=b["obj"])==vector and (a["exe"]!=b["exe"])==vector, "generated code mismatch")
            for data,(status,out,err) in oracle.workload(seed,div):
                for arm,exe in (("scalar",a["exe"]),("release",b["exe"])):
                    require(next(log)==[str(div),arm,exe,pt.digest(data),str(status),pt.digest(out),pt.digest(err)],
                            "wrong generated output")
        require(next(log,None) is None, "extra case")


def verify():
    if not __debug__:
        raise RuntimeError("assertions required")
    prior, now = inventory(OLD), inventory(ROOT)
    checks(ROOT,now)
    require(pt.file_digest(ROOT/"source.patch")=="59c6e8e06306fe7b8e2e15a7dbe1a486181ba8412e1d5f1bb6e8ec5138520455",
            "changed compiler patch")
    require((ROOT/"additional.txt").read_bytes()==(OLD/"additional.txt").read_bytes(), "audit changed")
    run = (ROOT/"cli.txt").read_text().splitlines()
    names = [s for s in run if s.startswith("test public_thin_host_")]
    require(len(names)==len(set(names))==98 and all(s.endswith(" ... ok") for s in names)
            and "test public_thin_host_checks_independent_cursor_pairs ... ok" in names and
            any(s.startswith("test result: ok. 98 passed; 0 failed; 0 ignored") for s in run), "test discovery")
    require(sum(case["loc"] for case in now.values())==424,"different sources")
    for key,case in now.items():
        require(case==prior[key] if key!="08-short" else
                case==read(TRIAL/"packed/builds.json")["cases"][key], "changed additional build")
    compilers = {arm:read(path/"builds.json")["compiler"] for arm,path in (("stock",OLD),("packed",ROOT))}
    require(compilers["stock"] != compilers["packed"],"same compiler")
    public(compilers)
    fresh(compilers)
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    writer.writerows(compare(TRIAL/"paired",8,{"base":prior["08-short"],"packed":now["08-short"]}))


if __name__=="__main__":
    verify()
