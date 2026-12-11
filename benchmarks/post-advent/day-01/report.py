"""Generate reproducible Day 1 charts and tables from the frozen measurements."""
from collections import Counter, defaultdict
from html import escape
from math import log10
from pathlib import Path
from statistics import mean, median
import csv, json

ROOT=Path(__file__).resolve().parent
def open_svg(title,sub,width,height):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
        f'<rect width="{width}" height="{height}" fill="#f8faf9"/>',
        '<style>text{font:14px system-ui,sans-serif;fill:#243639}.title{font-size:26px;font-weight:650}.sub{fill:#52676b}.small{font-size:12px}</style>',
        label(30,40,title,style='title'),label(30,65,sub,style='sub')]
def label(x,y,value,style='',anchor='start'):
    return f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" class="{style}">{escape(str(value))}</text>'
def write(name,image):
    (ROOT/name).write_text('\n'.join([*image,'</svg>'])+'\n')
def frequency(all_posts, verified):
    counts=sorted(all_posts.items(),key=lambda p:(-p[1],p[0]))
    p=open_svg('Day 1 language frequency','One count per recovered post. Alternate implementations count once here.',760,134+27*len(counts))
    scale=440/max(all_posts.values())
    p.extend([label(165,94,'Recovered posts',style='small'),label(440,94,'Dark segment = timed on both inputs',style='small')])
    for i,(lang,n) in enumerate(counts):
        v=verified[lang]
        y=111+i*27
        p.extend([label(148,y+13,lang,anchor='end'),
                  f'<rect x="165" y="{y}" width="{n*scale:.2f}" height="17" rx="3" fill="#bbd9df"/>',
                  f'<rect x="165" y="{y}" width="{v*scale:.2f}" height="17" rx="3" fill="#126678"/>',
                  label(175+n*scale,y+13,f'{v} / {n}',style='small')])
    write('languages.svg',p)
def scatter(rows):
    palette=['#087e81','#bb4d26','#4c4eac','#8d3372','#65783c','#0082b7','#7d5534','#2d4554']
    colors=dict(zip(sorted(set(r['language'] for r in rows)),palette))
    p=open_svg('Day 1 LOC vs launch time','Puzzle input. Medians include process startup, parsing, both answers and exit.',850,535)
    x0,y0,x1,y1=78,410,803,105
    largest=max(r['loc'] for r in rows)
    upper=max(100,10**(int(log10(max(r['median_ms']['puzzle'] for r in rows)))+1))
    def x(n): return x0+(x1-x0)*n/(largest+5)
    def y(v): return y0-(y0-y1)*log10(v)/log10(upper)
    for n in range(0,largest+6,10):
        v=x(n)
        p.extend([f'<path d="M{v} {y1}V{y0}" stroke="#e0e7e7"/>',label(v,y0+21,n,anchor='middle')])
    for v in (1,2,5,10,20,50,100,200,500,1000):
        if v>upper:
            break
        b=y(v)
        p.extend([f'<path d="M{x0} {b}H{x1}" stroke="#d3e1e1"/>',label(x0-10,b+4,v,anchor='end')])
    p.extend([label(32,94,'ms · log scale'),label(434,458,'Nonblank source lines',anchor='middle')])
    for lang,c in colors.items():
        i=list(colors).index(lang)
        u=78+i*95
        p.extend([f'<circle cx="{u}" cy="490" r="5" fill="{c}"/>',label(u+9,495,lang,style='small')])
    for r in rows:
        a,b=x(r['loc']),y(r['median_ms']['puzzle'])
        desc=f"{r['author']} · {r['variant']} · {r['loc']} LOC · {r['median_ms']['puzzle']:.3f} ms · {r['invocations']} invocation(s)"
        p.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="6" fill="{colors[r["language"]]}" fill-opacity=".76" stroke="white"><title>{escape(desc)}</title></circle>')
    write('loc-vs-speed.svg',p)

def main():
    inventory=json.loads((ROOT/'inventory.json').read_text())
    data=json.loads((ROOT/'timings.json').read_text())
    comments=[r for r in inventory['comments'] if r['status']!='body_unavailable']
    rows=data['variants']
    timed=[r for r in rows if r['status']=='verified']
    frequencies=Counter(r['language'] for r in comments)
    timed_ids={r['id'] for r in timed}
    verified=Counter(r['language'] for r in comments if r['id'] in timed_ids)
    frequency(frequencies,verified)
    scatter(timed)
    fields=['author','variant','language','status','loc','bytes','invocations','algorithm','adapter',
            'puzzle_ms','example_ms','puzzle_min_ms','puzzle_max_ms','reason','comment','sources']
    sources={r['id']:r for r in inventory['comments']+inventory['prior_controls']}
    with (ROOT/'submissions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        w.writeheader()
        for r in rows:
            line=dict(r)
            line.update(comment=sources.get(r['id'],{}).get('comment',''),sources='; '.join(r['sources']))
            if r['status']=='verified':
                line.update(puzzle_ms=r['median_ms']['puzzle'],example_ms=r['median_ms']['example'],
                            puzzle_min_ms=min(r['samples_ms']['puzzle']),puzzle_max_ms=max(r['samples_ms']['puzzle']))
            elif r.get('validation'):
                line['reason']=json.dumps(r['validation'])
            w.writerow(line)
    groups=defaultdict(list)
    for r in timed:
        groups[r['language']].append(r)
    ordered=sorted(timed,key=lambda r:r['median_ms']['puzzle'])
    launch=lambda r:r['median_ms']['puzzle']
    smallest=min(timed,key=lambda r:(r['loc'],r['bytes']))
    top=ordered[0]; bottom=ordered[-1]
    community=sum(r['id'] not in ('local-mech','prior-nim','prior-terje','prior-ednl') for r in timed)
    frontier=[]
    best=float('inf')
    for r in sorted(timed,key=lambda r:(r['loc'],launch(r))):
        if launch(r)<best:
            frontier.append(r)
            best=launch(r)
    frontier_labels=', '.join(f"{r['author']} ({r['loc']} LOC, {launch(r):.3f} ms)" for r in frontier)
    status=Counter(r['status'] for r in rows if r['status']!='verified')
    exclusions=', '.join(f"{n} {k.replace('_',' ')}" for k,n in sorted(status.items()))
    report=f"""# Advent of Code 2026 Day 1 study

The pilot recovered **{len(comments)} top-level comments** in **{len(frequencies)} language categories** and timed **{community} community variants** plus **{len(timed)-community} comparison entries**. Python appeared in **{frequencies["Python"]}** recovered posts. The archive exposed {sum(r['status']=='body_unavailable' for r in inventory['comments'])} additional comment IDs without bodies and advertised {inventory['archive_more_count']} further comments, which can include replies. Reddit returned a block page and the archive's follow-up endpoints returned HTTP 403. These are sample statistics for the recovered posts. [Day 1 megathread]({inventory['thread']})

## Results

- Fastest on the puzzle by median was **{top['author']} ({top['language']}) at {launch(top):.3f} ms**.
- Slowest by median was **{bottom['author']} ({bottom['language']}) at {launch(bottom):.3f} ms**.
- Smallest by nonblank source lines was **{smallest['author']} ({smallest['language']}) at {smallest['loc']} LOC** and {smallest['bytes']} source bytes.
- Across the timed entries the median was **{median(map(launch,timed)):.3f} ms** and **{median(r['loc'] for r in timed):g} LOC**. Means were **{mean(map(launch,timed)):.3f} ms** and **{mean(r['loc'] for r in timed):.2f} LOC**.

[Language frequency](languages.svg) · [LOC vs launch time](loc-vs-speed.svg) · [All classifications and medians](submissions.csv) · [Raw samples and validation](timings.json) · [Source inventory](inventory.json)

The **speed–size frontier** contains {frontier_labels}. Each entry improves on the launch time of every verified submission with fewer lines.

**Tracked exclusions.** {exclusions}. The archive placeholders are counted separately.

## Results by language

| Language | Posts recovered | Posts timed | Variants timed incl. controls | Mean LOC | Smallest LOC | Mean ms | Fastest ms | Slowest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
"""
    for lang in sorted(set(frequencies)|set(groups),key=lambda l:(-frequencies[l],l)):
        group=groups[lang]
        if not group:
            stats=' — | — | — | — | —'
        else:
            locs=[r['loc'] for r in group]; ms=list(map(launch,group))
            stats=f' {mean(locs):.1f} | {min(locs)} | {mean(ms):.3f} | {min(ms):.3f} | {max(ms):.3f}'
        report+=f'| {lang} | {frequencies[lang]} | {verified[lang]} | {len(group)} |{stats} |\n'
    report+="""
## Puzzle and algorithm categories

Day 1 is a frequency aggregation and rank-selection task over integer labels. It produces two products, one from each end of the frequency ranking. Algorithm labels describe the submitted code, including hashing followed by sorting, sorting the raw input followed by run counting, direct histograms, and repeated scans. Both a language's available abstractions and the author's algorithm and scaffolding affect LOC.

| Algorithm | Timed variants | Median LOC | Median puzzle ms |
| --- | ---: | ---: | ---: |
"""
    alg=defaultdict(list)
    for r in timed:
        alg[r['algorithm']].append(r)
    for name,g in sorted(alg.items()):
        report+=f'| {name} | {len(g)} | {median(r["loc"] for r in g):g} | {median(map(launch,g)):.3f} |\n'
    report+=f"""
The cross-day study can also track distinct authors per language, source bytes alongside LOC, median absolute deviation, and performance as input size grows. Cross-day claims about which language expresses a puzzle family well need several puzzles and enough submissions per group.

## Measurement

- A post can supply multiple variants or both parts in separate files. A timed variant must produce both answers for the same {data['inputs']['example']['count']}-line example and {data['inputs']['puzzle']['count']:,}-line puzzle input. The reference histogram checks ties at selection boundaries before timing.
- Each cell is a median of {data['rounds']} shuffled runs after two warmups. Launch-to-exit includes startup, reading input, solving, printing and exit. Separate-part executables incur both launches. Builds are outside the measurement. Runtime startup and adapter costs contribute to these results.
- LOC counts nonblank lines in the original solution files, including comments and tests contained in those files. Adapters and external dependencies have zero weight in LOC. The source manifest records file hashes, URLs and available Git blob IDs.
- Incomplete submissions, unavailable runtimes, input-specific programs and failed validations have explicit statuses. Prior comparison entries and Mech contribute timing points and are excluded from the Reddit language-frequency counts.
- Puzzle input is private. The timing file records input fingerprints and expected outputs. Downloaded source snapshots are kept in the local corpus directory.
"""
    (ROOT/'README.md').write_text(report)
    print(len(comments),len(frequencies),len(timed),community,[(r['author'],r['loc'],launch(r)) for r in (top,bottom,smallest)])
if __name__=='__main__':
    main()
