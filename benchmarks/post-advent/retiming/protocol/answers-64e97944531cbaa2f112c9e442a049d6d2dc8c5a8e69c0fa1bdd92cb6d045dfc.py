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
    pair=re.fullmatch(r"(-?\d+(?:\.0+)?)\s*(?:,|\s)\s*(-?\d+(?:\.0+)?)",text)
    complex_pair=re.fullmatch(r"(-?\d+)([+-]\d+)[ij]",text)
    if pair:return f"{value_of_integer(pair[1])},{value_of_integer(pair[2])}"
    if complex_pair:return f"{int(complex_pair[1])},{int(complex_pair[2])}"
    return None


def _parse_existing(text, day):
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


def parse(text, day):
    """Recognize additional complete, typed console record formats."""
    direct = _parse_existing(text, day)
    if direct:
        return direct
    if day==7:
        matrix=re.fullmatch(r'\(\s*(-?\d+)\s+(-?\d+)[ \t]*\n\s*(-?\d+)\s+(-?\d+)\s*\)',text.strip())
        if matrix:
            return tuple(f'{int(matrix[i])},{int(matrix[i+1])}' for i in (1,3))
    if day==8:
        passwords=re.fullmatch(r'\(\s*"([a-z]+)"[ \t]*\n\s*"([a-z]+)"\s*\)',text.strip())
        if passwords:
            return passwords.groups()
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    if not lines:
        return ()
    # A heading is permitted only at the beginning, and must name the current day.
    if re.fullmatch(r"(?:--- )?Day \d+(?:: [\w /'!-]+)?(?: ---|:)?", lines[0], re.I):
        day_match = re.search(r'\d+', lines[0])
        if int(day_match[0]) != day:
            return ()
        lines = lines[1:]
    if len(lines) >= 2 and lines[0] == "Using 'input.txt' as input file:":
        heading = re.fullmatch(r'Running day Day (\d+): [\w /\'-]+:', lines[1])
        if not heading or int(heading[1]) != day:
            return ()
        lines = lines[2:]
    # Some programs put both labeled answers on one line.
    if len(lines) == 1:
        pair = re.fullmatch(r'(?i)(?:part\s*1|p1)\s*:\s*(.+?)\s*,?\s+(?:part\s*2|p2)\s*:?\s+(.+?)(?:,?\s+in '+TIME+r')?',lines[0])
        if pair:
            return _parse_existing(f'Part 1: {pair[1]}\nPart 2: {pair[2]}',day)
    normalized = []
    pending_label = None
    for line in lines:
        # These are typed timing diagnostics, and carry no answer labels.
        clock = re.fullmatch(r'(?i)(?:time|duration|solved in)\s*:?\s*'+TIME+r'\.?',line)
        day_clock = re.fullmatch(r'(?i)day(\d+)\s*:\s*'+TIME,line)
        if clock or day_clock and int(day_clock[1]) == day:
            if not normalized or pending_label:
                return ()
            continue
        empty_label = re.fullmatch(r'(?i)part\s*([12])\s*:?\s*',line)
        if empty_label:
            if pending_label:
                return ()
            pending_label = empty_label[1]
            continue
        if pending_label:
            if not re.fullmatch(r'[-\w., ()]+',line):
                return ()
            normalized.append(f'Part {pending_label}: {line}')
            pending_label = None
            continue
        label = re.fullmatch(r'(?i)(?:assignment\s*|(?:part\s*)?)([12])\s*:\s*(.+)',line)
        if label:
            normalized.append(f'Part {label[1]}: {label[2]}')
            continue
        ab = re.fullmatch(r'([AB]):\s*(.+)',line)
        if ab and day in (4,6):
            normalized.append(f'Part {1 if ab[1]=="A" else 2}: {ab[2]}')
            continue
        if day==2:
            patterns = (
                (r'(?i)total distance in phase (one|two):\s*(.+)', {'one':1,'two':2}),
                (r'(?i)(first|second) answer:\s*(.+)', {'first':1,'second':2}),
                (r'(?i)part\s*([12]) distance:\s*(-?\d+)\.?', {'1':1,'2':2}),
                (r'(?i)the answer for part\s*([12]) is\s*(.+)', {'1':1,'2':2}),
                (r'(?i)part\s*([12]) \((?:program as written|optimally long distance)\):\s*(.+)', {'1':1,'2':2}),
            )
            converted=False
            for pattern,parts in patterns:
                m=re.fullmatch(pattern,line)
                if m:
                    normalized.append(f'Part {parts[m[1].lower()]}: {m[2]}');converted=True;break
            if converted:continue
            simple = re.fullmatch(r'(?i)total distance( rearranged)?:\s*(.+)',line)
            if simple:
                normalized.append(f'Part {2 if simple[1] else 1}: {simple[2]}');continue
        if day==5:
            first=re.fullmatch(r'Part 1: \d+ sequences, \d+ distinct values, sum = (-?\d+)',line)
            second=re.fullmatch(r'Part 2: \d+ numbers in \d+\.\.\d+ reachable, sum = (-?\d+) \(search ended after \d+ rounds\)',line)
            if first or second:
                normalized.append(f'Part {1 if first else 2}: {(first or second)[1]}');continue
        if day==6:
            coord=re.fullmatch(r'<(-?\d+)\s*,\s*(-?\d+)>|\(x:\s*(-?\d+),\s*y:\s*(-?\d+)\)|\[(-?\d+)\.\s+(-?\d+)\.\]',line)
            if coord:
                parts=[part for part in coord.groups() if part is not None];normalized.append(','.join(parts));continue
            light=re.fullmatch(r'Light 2026 is at (\(-?\d+,\s*-?\d+\))',line)
            if light:
                normalized.append(f'Part 2: {light[1]}');continue
        if day==7:
            coord=re.fullmatch(r'\((-?\d+)L,\s*(-?\d+)L\)|\(Fraction\((-?\d+), 1\), Fraction\((-?\d+), 1\)\)|\(\((-?\d+)/1\)\+\((-?\d+)/1\)\*i\)',line)
            if coord:
                parts=[part for part in coord.groups() if part is not None];normalized.append(','.join(parts));continue
            location=re.fullmatch(r'Location of (SHOVEL|X): location\{x = (-?\d+), y = (-?\d+)\}',line)
            if location:
                normalized.append(f'{location[1]}: {location[2]},{location[3]}');continue
            location=re.fullmatch(r'The (shovel|quantum uncertainty) from input\.txt is at (-?\d+),\s*(-?\d+)',line)
            if location:
                normalized.append(f'{"SHOVEL" if location[1]=="shovel" else "X"}: {location[2]},{location[3]}');continue
        if day==8:
            password=re.fullmatch(r'Password(?: of LONG string)?: ([a-z]+)|"([a-z]+)"',line)
            if password:
                normalized.append(password[1] or password[2]);continue
        normalized.append(line)
    if pending_label:
        return ()
    # Day 6 has different answer types, so an explicitly labeled first value
    # and a bare coordinate on the following line are unambiguous.
    if day==6 and len(normalized)==2:
        first=re.fullmatch(r'(?i)part\s*1\s*:\s*(-?\d+)',normalized[0])
        pair=coordinate(normalized[1])
        if first and pair:
            return int(first[1]),pair
    return _parse_existing('\n'.join(normalized),day)
