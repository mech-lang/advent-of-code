"""Order, exact text, equality joins, collisions, fallbacks and invalid UTF-8."""
from collections import Counter
from pathlib import Path
import csv
import random
import subprocess as sp
import sys

from link import ARMS, NAMES, ROOT
from paired import inputs, inventory, read, pt, require

HEADER = "test program arm exe input status stdout stderr".split()


def wires(rows,crlf=False):
    end = b"\r\n" if crlf else b"\n"
    return b"".join(word.encode()+end for word in rows)


def reference(name,raw):
    try:
        text=raw.decode()
    except UnicodeDecodeError:
        return 1,b"",b"stdin is not valid UTF-8\n"
    rows=text.replace("\r\n","\n").split("\n")
    if rows[-1]=="": rows.pop()
    count=Counter(rows)
    if name=="labels":
        value=str(sum(v**4 for k,v in count.items() if k!="?"))
    else:
        tags=set(count)
        if rows: tags.add("unit" if name=="census" else "")
        value="|".join(sorted(tags))
        if name=="census":
            value=str(sum(v**2 for v in count.values()))+"\n"+value
    return 0,(value+"\n").encode(),b""


def collisions():
    # Different packed keys mapping to one cache position. Include
    # repeats separated by other keys to force eviction and final dedup.
    words=[]
    for i in range(200000):
        s = f"{i:06x}"
        word=int.from_bytes(s.encode(),"little") | (6<<56)
        if ((word*0x9e3779b97f4a7c15) & ((1<<64)-1))>>54 == 0:
            words.append(s)
            if len(words)==32:
                return words
    raise ValueError("collision generation")


def examples(root):
    fixed=[b"", b"\n", b"\r\n\r\n", b"\xff", b"x\n\x80", b"x\xed\xa0\x80\n",
           b"foo\nfoo\n\xef", b"?\n?\n?", b"\n?\n\nx\n\n", b"a\x00b\na\x00\na\n\x00b\n",
           wires(["é","éé","é","😃","🐶🐶","a","aa","é"],True),
           wires(["a"*i for i in range(14)]),
           wires(collisions()*3),wires([f"pivot{i:02}" for i in range(50)]),
           wires(["q"]*96+["12345678"]),wires([""]*48),wires(["?","x","x","unit"]*20)]
    yield from fixed
    r=random.Random(int((root/"seed.txt").read_text(),16))
    alpha="abcdxyzΩé😃?\x00"
    for i in range(128):
        pool=["".join(r.choices(alpha,k=r.randrange(14 if i%2 else 6))) for _ in range(45)]
        rows=r.choices(pool,k=r.randrange(120))
        yield wires(rows,bool(i%3))


def records(root,execute):
    base=inventory(ROOT.parent/"bounds")["07-short"]
    for arm in ARMS:
        images=read(root/(arm+".json"))
        for name in NAMES:
            build=images[name]
            require(build["source"]==pt.file_digest(ROOT/(name+".mec")),"changed source")
            want=read(root/"base.json")[name]
            require(build==dict(want,exe=build["exe"],prebuilt_host_sha256=build["prebuilt_host_sha256"]),
                    "changed object or compiler")
            require(build["compiler"]==read(ROOT.parent/"bounds/builds.json")["compiler"] and
                    build["config"]==base["config"],"compiler or grants changed")
            app=root/arm/name
            for i,raw in enumerate(examples(root)):
                want=reference(name,raw)
                if execute:
                    require(build["exe"]==pt.file_digest(app),"changed image")
                    p=sp.run([app],input=raw,capture_output=True,timeout=10,
                             env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
                    got=p.returncode,p.stdout,p.stderr
                    require(got==want,f"case {i} {arm} {name} {got!r} versus {want!r}")
                    require(build["exe"]==pt.file_digest(app),"changed image after")
                yield [str(i),name,arm,build["exe"],pt.digest(raw),str(want[0]),pt.digest(want[1]),pt.digest(want[2])]


def test(root):
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(records(root,True))


def check(root):
    count=0
    with (root/"cases.csv").open() as source:
        rows=csv.reader(source)
        require(next(rows)==HEADER,"case header")
        for actual,want in zip(rows,records(root,False),strict=True):
            require(actual==want,"answer disagreement")
            count+=1
    require(count==3*3*145,"case count")
    print(count,"verified public cases")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    {"test":test,"check":check}[sys.argv[1]](Path(sys.argv[2]).resolve())
