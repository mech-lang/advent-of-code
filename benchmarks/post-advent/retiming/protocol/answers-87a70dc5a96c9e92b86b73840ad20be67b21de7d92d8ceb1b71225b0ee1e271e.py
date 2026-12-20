"""Recognize declared answer formats without searching output for expected substrings.

The parser never receives expected results. Diagnostics have complete typed
formats, and any unrecognized line or duplicate answer is rejected.
"""
import re

PART = r"(?:part[ _-]*|pt|p|q)([12])"
TIME = r"[0-9]+(?:\.[0-9]+)?\s*(?:ns|us|µs|μs|ms|s|seconds?)"
INTEGER = r"-?\d+(?:\.0+|n)?"
LABEL = re.compile(r"(?i)(?:(?:solution for|answer)\s+)?"+PART+r"\s*(?:answer|result)?\s*[:=]\s*(.+)")
BRACKET_LABEL = re.compile(r"(?i)\[part_([12])\]\s*(?:result|answer)\s*:\s*(.+)")
DIAG = [
    re.compile(r"(?i)(?:(?:execution|elapsed|running|run)\s+time|runtime|parse time)\s*:\s*"+TIME),
    re.compile(r"(?i)"+PART+r"\s+(?:time\s*:|took)\s*"+TIME),
    re.compile(r"(?i)\[part_[12]\]\s*time\s*:\s*"+TIME),
    re.compile(r"(?i)parsed input\s*\("+TIME+r"\)"),
    re.compile(r"(?i)peak memory\s*:\s*[0-9]+(?:\.[0-9]+)?\s*(?:KiB|MiB|GiB|bytes)"),
]


def value_of_integer(value):
    if not re.fullmatch(INTEGER,value):
        raise ValueError("not an integer")
    if value.endswith("n"):value=value[:-1]
    return int(value.split(".",1)[0])


def coordinate(text):
    if text.startswith("(") and text.endswith(")"):
        text=text[1:-1].strip()
    elif "(" in text or ")" in text:
        return None
    pair=re.fullmatch(r"(-?\d+)\s*(?:,|\s)\s*(-?\d+)",text)
    complex_pair=re.fullmatch(r"(-?\d+)([+-]\d+)[ij]",text)
    m=pair or complex_pair
    if m:return f"{int(m[1])},{int(m[2])}"
    return None


def parse(text, day):
    values=[]
    labels=[]
    clock_table=False
    seen_clocks=set()
    for raw in text.strip().splitlines():
        line=raw.strip()
        if not line:continue
        if any(p.fullmatch(line) for p in DIAG):continue
        if re.fullmatch(r"(?i)execution times\s*\(sec\)",line):
            if clock_table or not values:return ()
            clock_table=True
            continue
        if clock_table:
            clock=re.fullmatch(r"(?i)(parse|part\s*[12]|total)\s*:\s*\d+\.\d+",line)
            if not clock:return ()
            key=clock[1].casefold().replace(" ","")
            if key in seen_clocks:return ()
            seen_clocks.add(key)
            continue
        label=LABEL.fullmatch(line) or BRACKET_LABEL.fullmatch(line)
        if not label:
            named=re.fullmatch(r"(?i)(?:answer for|solution for)\s+part\s*([12])\s*:\s*(.+)",line)
            if named:label=named
            word=re.fullmatch(r"(?i)part\s+(one|two)\s*:\s*(.+)",line)
            if word:label=(None,1 if word[1].lower()=='one' else 2,word[2])
            dated=re.fullmatch(r"(?i)day\s+(\d+)\s+part\s*([12])\s*:\s*(.+)",line)
            if dated and int(dated[1])==day:label=(None,int(dated[2]),dated[3])
            elapsed=re.fullmatch(r"(?i)part\s*([12])\s*\(\s*"+TIME+r"\s*\)\s*:\s*(.+)",line)
            if elapsed:label=elapsed
            if day==3:
                squares=re.fullmatch(r"(?i)total squares part\s*([12])\s*:\s*(.+)",line)
                if squares:label=squares
            if day==5:
                limited=re.fullmatch(r"(?i)sum of unique numbers after 3 button presses:\s*(.+)",line)
                all_reachable=re.fullmatch(r"(?i)sum of every possible number:\s*(.+)",line)
                if limited:label=(None,1,limited[1])
                if all_reachable:label=(None,2,all_reachable[1])
            if day==11:
                forward=re.fullmatch(r"(?i)output for 2026:\s*(.+)",line)
                inverse=re.fullmatch(r"(?i)reverse lookup count for 2026:\s*(.+)",line)
                if forward:label=(None,1,forward[1])
                if inverse:label=(None,2,inverse[1])
        if not label:
            result=re.fullmatch(r"(?i)result:\s*(.+)",line)
            if result:line=result[1]
        if day==6 and not label:
            grid=re.fullmatch(r'(?i)grid: \d+x\d+ \(\d+ lights\), center eccentricity \d+',line)
            if grid:continue
            middle=re.fullmatch(r'(?i)part 1 - middle light: (.+)',line)
            query=re.fullmatch(r'(?i)part 2 - light 2026 coordinates: (.+)',line)
            if middle:label=(None,1,middle[1])
            elif query:label=(None,2,query[1])
        if not label:
            answer=re.fullmatch(r'(?i)answer\s*[:=]\s*(.+)',line)
            if answer:line=answer[1]
        if day==7 and not label:
            named=re.fullmatch(r"(SHOVEL|X)(?: is at |\s*:\s*)(.+)",line)
            if named:label=(None,1 if named[1]=="SHOVEL" else 2,named[2])
        if day==4 and not label:
            named=re.fullmatch(r"(Total instructions|Fewest instructions)\s*:\s*(.+)",line)
            if named:label=(None,1 if named[1]=="Total instructions" else 2,named[2])
        if day==12 and re.fullmatch(r"(?i)(?:part\s*2\s*:\s*)?merry christmas!?",line):
            continue
        if label:
            labels.append(int(label[1]))
            line=re.sub(r"\s+\("+TIME+r"\)$","",label[2].strip())
        elif day==2:
            distance=re.fullmatch(r"Robot traveled ("+INTEGER+r") distance",line)
            if distance:line=distance[1]
        if day==8:
            if not re.fullmatch("[a-z]+",line):return ()
            values.append(line)
            continue
        if day in (6,7):
            quoted=re.fullmatch(r'"(-?\d+\s*,\s*-?\d+)"',line)
            xy=coordinate(quoted[1] if quoted else line)
            if xy is not None:
                values.append(xy)
                continue
            two=re.fullmatch(r"\((-?\d+)([+-]\d+)[ij]\)\s+\((-?\d+)([+-]\d+)[ij]\)",line)
            if two and day==7 and not label:
                values.extend(f"{int(two[i])},{int(two[i+1])}" for i in (1,3))
                continue
            if day==7:return ()
        try:
            values.append(value_of_integer(re.sub(r"^\[1\]\s+","",line)))
            continue
        except ValueError:pass
        if label:return ()
        for pattern in (rf"\(({INTEGER})\s*,\s*({INTEGER})\)",rf"\[({INTEGER})\s*,\s*({INTEGER})\]",rf"({INTEGER})[, \t]+({INTEGER})"):
            pair=re.fullmatch(pattern,line)
            if pair:
                values.extend(value_of_integer(v) for v in pair.groups())
                break
        else:return ()
    if labels and (len(labels)!=len(values) or len(set(labels))!=len(labels)):return ()
    return tuple(values)
