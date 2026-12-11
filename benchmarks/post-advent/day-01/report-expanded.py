"""Generate the Day 1 archive coverage and tag-only benchmark report."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from math import ceil, floor, log10
from pathlib import Path
from statistics import mean, median
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from submission_reviews import load_reviews, reviewed_submissions, write_submissions

ACCENT='#126678'
PALETTE=['#126678','#a44824','#6156a0','#86721e','#913575','#096588','#466536',
         '#bb5d67','#76543a','#4c6573','#338465','#2b41a2','#676953','#ca6532']

def csv_file(p,keys,items):
    with p.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore')
        out.writeheader()
        out.writerows(items)

def t(x,y,s,align='start',css=''):
    return f'<text x="{x:.2f}" y="{y:.2f}" class="{css}" text-anchor="{align}">{escape(str(s))}</text>'

def begin(width,height,title,sub):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
            '<style>text{font:14px Helvetica,Arial,sans-serif;fill:#203436}.title{font-size:25px;font-weight:700}.sub{font-size:13px;fill:#52666a}.small{font-size:12px}</style>',
            f'<rect width="{width}" height="{height}" fill="#f8faf9"/>',t(28,39,title,css='title'),t(28,63,sub,css='sub')]

def svg(path,parts):
    path.write_text('\n'.join(parts+['</svg>'])+'\n')

def frequency(path,totals,verified,lang_count):
    data=totals
    title='Day 1 language tags'
    subt=f'All {lang_count} grouped labels. Each independent language in a top-level post counts once.'
    a=begin(810,136+24*len(data),title,subt)
    a.append(t(170,91,'Language-tagged comments',css='small'))
    a.append(t(535,91,'Dark = verified and timed',css='small'))
    for i,(l,n) in enumerate(data):
        y=111+i*24
        unit=520/totals[0][1]
        v=verified[l]
        a.append(t(157,y+12,l,'end'))
        a.append(f'<rect x="170" y="{y}" width="{unit*n:.2f}" height="15" rx="3" fill="#bddbe0"/>')
        if v:
            a.append(f'<rect x="170" y="{y}" width="{unit*v:.2f}" height="15" rx="3" fill="{ACCENT}"/>')
        a.append(t(179+unit*n,y+12,f'{v} / {n}',css='small'))
    svg(path,a)

def scatter(path,all_rows):
    languages=sorted({r['language'] for r in all_rows})
    by=dict((l,PALETTE[i%len(PALETTE)]) for i,l in enumerate(languages))
    lo=10**floor(log10(min(r['median_ms']['puzzle'] for r in all_rows)))
    hi=10**ceil(log10(max(r['median_ms']['puzzle'] for r in all_rows)))
    xmax=max(r['loc'] for r in all_rows)
    xmax=10*ceil(xmax/10)
    p=begin(870,535+21*ceil(len(languages)/7),'Day 1 source size vs. launch time',
            f'{len(all_rows)} verified variants on the shared puzzle input, including the local Mech comparison.')
    x0,x1,y0,y1=70,825,435,106
    def x(n): return x0+(x1-x0)*n/xmax
    def y(ms): return y0-(y0-y1)*log10(ms/lo)/log10(hi/lo)
    tick_step=10*max(1,ceil(xmax/100))
    for n in range(0,xmax+1,tick_step):
        ax=x(n)
        p.extend([f'<path d="M{ax:.2f} {y0}V{y1}" stroke="#dce6e6"/>',t(ax,y0+21,n,'middle')])
    for decade in range(floor(log10(lo)),ceil(log10(hi))+1):
        for factor in (1,2,5):
            ms=factor*10**decade
            if lo<=ms<=hi:
                ay=y(ms)
                p.extend([f'<path d="M{x0} {ay:.2f}H{x1}" stroke="#d3dfdf"/>',t(x0-8,ay+4,f'{ms:g}','end')])
    p.extend([t(30,95,'ms · log scale',css='small'),t(450,484,'Nonblank source lines','middle')])
    for r in all_rows:
        title=f"{r['author']} · {r['variant']} · {r['loc']} LOC · {r['median_ms']['puzzle']:.3f} ms · {r['invocations']} invocation(s)"
        p.append(f'<circle cx="{x(r["loc"]):.2f}" cy="{y(r["median_ms"]["puzzle"]):.2f}" r="5.5" '
                 f'fill="{by[r["language"]]}" fill-opacity=".76" stroke="white"><title>{escape(title)}</title></circle>')
    for i,l in enumerate(languages):
        ax=72+(i%7)*112
        ay=514+(i//7)*22
        p.extend([f'<circle cx="{ax}" cy="{ay}" r="5" fill="{by[l]}"/>',t(ax+9,ay+4,l,css='small')])
    svg(path,p)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory',type=Path,default=ROOT/'archive-inventory.json')
    parser.add_argument('--timings',type=Path,default=ROOT/'execution'/'expanded-timings-reviewed.json')
    parser.add_argument('--out',type=Path,default=ROOT/'artifacts')
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    inv=json.loads(a.inventory.read_text());timing=json.loads(a.timings.read_text())
    c=inv['coverage']
    by_id={r['id']:r for r in inv['comments']}
    top=[r for r in inv['comments'] if r['top_level']]
    reviews=load_reviews()
    submissions=list(reviewed_submissions(inv['comments'], reviews))
    by_post=defaultdict(list)
    for group in submissions:
        by_post[group['post']['id']].append(group)
    eligible=[r for r in top if by_post[r['id']]]
    keys={(g['post']['id'],g['language']) for g in submissions}
    rows=[r for r in timing['variants'] if r['id']=='local-mech'
          or (r['id'],r['language']) in keys]
    write_submissions(a.out/'submission-ledger.csv', submissions)
    timed=[r for r in rows if r['status']=='verified']
    assert timing['rounds']>0 and timed
    for r in timed:
        assert set(r['samples_ms'])==set(r['median_ms']) and 'puzzle' in r['median_ms']
        assert all(len(v)==timing['rounds'] for v in r['samples_ms'].values())
        assert all(v=='pass' for v in r['validation'].values())
    timing['variants']=rows
    (a.out/'expanded-timings.json').write_text(json.dumps(timing,indent=2,ensure_ascii=False)+'\n')
    tagged=Counter(r['language'] for r in submissions)
    source=Counter(r['language'] for r in submissions if r['files'])
    literal=Counter(tag for r in eligible for tag in set(r['language_tags']))
    grouped=defaultdict(list)
    by_comment=defaultdict(list)
    for r in rows:
        by_comment[r['id']].append(r)
        post=by_id.get(r['id'])
        if r['status']=='verified' and post and post['top_level']:
            grouped[r['language']].append(r)
    posts=Counter({lang:len({r['id'] for r in entries}) for lang,entries in grouped.items()})
    ordered=sorted(tagged.items(),key=lambda pair:(-pair[1],pair[0].casefold()))
    def launch(r): return r['median_ms']['puzzle']
    def stats(lang,n):
        g=grouped[lang]
        summary=dict(language=lang,tagged_posts=n,posts_with_source_candidates=source[lang],
                     timed_top_level_posts=posts[lang],timed_variants=len(g))
        if g:
            loc=[r['loc'] for r in g];ms=[launch(r) for r in g]
            m=min(g,key=launch);s=max(g,key=launch)
            summary.update(mean_loc=round(mean(loc),2),min_loc=min(loc),
              mean_ms=round(mean(ms),6),median_ms=round(median(ms),6),
              fastest_ms=launch(m),fastest_author=m['author'],slowest_ms=launch(s),slowest_author=s['author'])
        return summary
    table=[stats(lang,n) for lang,n in ordered]
    fields=['language','tagged_posts','posts_with_source_candidates','timed_top_level_posts','timed_variants',
            'mean_loc','min_loc','mean_ms','median_ms','fastest_ms','fastest_author','slowest_ms','slowest_author']
    csv_file(a.out/'language-counts.csv',fields,table)
    literal_order=sorted(literal.items(),key=lambda v:(-v[1],v[0].casefold(),v[0]))
    aliases=inv['language_aliases']
    csv_file(a.out/'literal-tag-counts.csv',['tag_as_written','top_level_posts','grouped_languages'],
             [dict(tag_as_written=l,top_level_posts=n,grouped_languages=', '.join(aliases[l]))
              for l,n in literal_order])
    literal_md=['# Day 1 language tag mapping','',
                f'{len(literal)} distinct tags across {len(eligible)} eligible top-level comments. '
                'Each row counts a tag at most once per comment.','',
                '| Tag as posted | Tagged posts | Grouped under |','| --- | ---: | --- |']
    for tag,n in literal_order:
        groups=', '.join(aliases[tag]) or '—'
        literal_md.append(f'| `{tag}` | {n} | {groups} |')
    literal_md.extend(['','[CSV](literal-tag-counts.csv) · [Grouped program counts](language-counts.md)'])
    (a.out/'literal-tag-counts.md').write_text('\n'.join(literal_md)+'\n')
    langs=['# Day 1 counts by explicit language tag','',
           'Each independent language implementation in a top-level post counts once. Case variants, '
           'language versions, and tooling labels share a language group.',
           'The submission ledger records separate implementations and follow-up source.',
           'Variants count verified implementations from those posts. A post can contribute more than one variant.',
           'Source candidates include snippets, helpers, and linked files awaiting a runnable setup.','',
           '| Language | Tagged submissions | With source | Timed posts | Timed variants | Mean LOC | Smallest LOC | Mean ms | Fastest ms | Slowest ms |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    def fm(x):return f'{x:.3f}' if x is not None else '—'
    for d in table:
        langs.append(f"| {d['language']} | {d['tagged_posts']} | {d['posts_with_source_candidates']} | {d['timed_top_level_posts']} | {d['timed_variants']} | {d.get('mean_loc','—')} | {d.get('min_loc','—')} | {fm(d.get('mean_ms'))} | {fm(d.get('fastest_ms'))} | {fm(d.get('slowest_ms'))} |")
    langs.extend(['','[Original tag spellings](literal-tag-counts.md) · [Complete CSV](language-counts.csv)'])
    (a.out/'language-counts.md').write_text('\n'.join(langs)+'\n')
    post_rows=[]
    for r in inv['comments']:
        vs=by_comment[r['id']]
        states=Counter(v['status'] for v in vs)
        if r['top_level'] and len(r['languages'])>1 and not by_post[r['id']]:
            status='excluded_after_review'
        elif states['verified']:
            status='verified'
        elif states['one_answer']:
            status='one_answer_verified'
        elif not r['files']:
            status=r.get('source_state','no_code_in_reply')
        elif vs:
            status='needs_adapter_or_validation'
        elif r['languages']:
            status='source_collected_not_run'
        else:
            status='without_language_tag'
        post_rows.append(dict(id=r['id'],author=r['author'],parent=r['parent'],top_level=r['top_level'],
            permalink=r['permalink'],tag_as_written='; '.join(r['language_tags']),
            languages='; '.join(r['languages']),files=len(r['files']),status=status,
            counted_languages=' | '.join(group['language'] for group in by_post[r['id']]),
            attempted_variants=len(vs),timed_variants=states['verified']))
    csv_file(a.out/'archived-comments.csv',['id','author','parent','top_level','permalink','tag_as_written','languages',
             'files','status','attempted_variants','timed_variants','counted_languages'],post_rows)
    arow=[]
    for r in rows:
        d=dict(r,files='; '.join(r['files']),example_ms=r.get('median_ms',{}).get('example'),
               puzzle_ms=r.get('median_ms',{}).get('puzzle'))
        if r.get('validation_fixture_overrides'):
            d['fixture_note']=json.dumps(r['validation_fixture_overrides'])
        if 'reason' not in d and r['status']!='verified':
            d['reason']=json.dumps(r.get('validation',{}))
        arow.append(d)
    csv_file(a.out/'expanded-submissions.csv',['id','author','language','variant','permalink','files','status',
             'loc','bytes','adapter','invocations','verified_part','puzzle_ms','example_ms','fixture_note','reason'],arow)
    frequency(a.out/'expanded-languages.svg',ordered,posts,len(ordered))
    scatter(a.out/'expanded-loc-vs-speed.svg',timed)
    missing=c['live_observed_count']-c['archived_comments']
    latest=datetime.fromtimestamp(c['latest_archived_created_utc'],timezone.utc).strftime('%B %-d, %Y')
    code=sum(bool(r['files']) for r in top)
    timed_community=[r for r in timed if r['id']!='local-mech']
    ids={r['id'] for r in timed_community}
    codes={r['language'] for r in timed_community}
    winner=min(timed_community,key=launch)
    mech=next((r for r in timed if r['id']=='local-mech'),None)
    slowest=max(timed,key=launch)
    shortest=min(timed,key=lambda r:(r['loc'],r['bytes']))
    h=grouped['Haskell']
    attempts=[r for r in rows if r['id']!='local-mech']
    partial=sum(r['top_level'] and r['status']=='one_answer_verified' for r in post_rows)
    variant_states=Counter(r['status'] for r in attempts)
    info=f"""# Day 1 community benchmark

The archive contains **{c['archived_comments']} comments** from the Day 1 megathread, including **{c['top_level']} top-level comments** and **{c['replies']} replies**. Its newest comment was created on {latest} UTC. The live count reported by the user was **{c['live_observed_count']}**, a gap of **{missing} comments**. The archive exposes no more collapsed branches, and direct access to the full live listing returned HTTP 403 during collection. [Day 1 megathread]({inv['thread']}) · [Arctic Shift archive]({inv['archive']})

## Language counts

**{len(eligible)}** top-level posts contributed **{len(submissions)}** tagged submissions. Each independent language implementation in a post contributes one count. The table groups `c++`, `C++23`, and `C++23-ish` under C++, Bash with Unix utilities under Bash, and both Google Sheets and LibreOffice Calc under Excel. The submission ledger links any source supplied in an author reply.

| Language | Tagged submissions | Submissions with source | Timed posts | Timed variants |
| --- | ---: | ---: | ---: | ---: |
"""
    for l,n in ordered:
        info+=f'| {l} | {n} | {source[l]} | {posts[l]} | {len(grouped[l])} |\n'
    info+=f"""
[All {len(tagged)} grouped language labels and program counts](language-counts.md) · [Literal tag counts](literal-tag-counts.md) · [Frequency chart](expanded-languages.svg)

## Program coverage

Downloaded code or extracted snippets are available for **{code}/{len(top)} top-level comments**. The local source cache contains **{c['source_files']} files and snippets** across top-level comments and replies. A single program may use several files. A source candidate can also be a partial solution or an excerpt.

The runner checked **{len(attempts)} tagged candidates or assembled variants** and timed **{len(timed_community)} variants from {len(ids)} comment IDs in {len(codes)} languages**, plus the separate Mech comparison. **{len(h)} Haskell entries** validated both parts and were timed. The archive inventory records the source or the specific collection failure for all {c['top_level']} top-level comments.

| Result among attempted variants | Count |
| --- | ---: |
"""
    for status,n in variant_states.most_common():
        info+=f'| {status.replace("_"," ")} | {n} |\n'
    info+=f"""
**{partial} top-level posts** had exactly one part independently verified and no timed two-part variant. Two separately published, verified parts can enter as one variant with both invocation times counted. Sources that need a missing runtime, a private helper, or further porting remain in the ledger.

[Submission ledger](submission-ledger.csv) · [All archived comments](archived-comments.csv) · [Source and link inventory](archive-inventory.json) · [Variant and exclusion ledger](expanded-submissions.csv)

## Shared puzzle input results

| Measure | Result |
| --- | --- |
| Fastest community variant by median | {winner['author']} ({winner['language']}) · {launch(winner):.3f} ms |
| Slowest by median | {slowest['author']} ({slowest['language']}) · {launch(slowest):.3f} ms |
| Smallest verified | {shortest['author']} ({shortest['language']}) · {shortest['loc']} nonblank lines |
| Median across timed variants | {median(launch(r) for r in timed):.3f} ms · {median(r['loc'] for r in timed):g} nonblank lines |
| Mean across timed variants | {mean(launch(r) for r in timed):.3f} ms · {mean(r['loc'] for r in timed):.2f} nonblank lines |
"""
    if mech:
        info+=f"| Mech thin AOT comparison | {launch(mech):.3f} ms |\n"
    if h:
        hs_min=min(h,key=launch)
        info+=f"| Fastest Haskell median | {hs_min['author']} · {launch(hs_min):.3f} ms |\n"
    info+=f"""
The main task is frequency aggregation and rank selection. Startup, input handling, and whether an entry launches twice can dominate the launch times. LOC counts nonblank lines in the original files assigned to the variant, including any comments or tests in those files. Adapter lines are excluded. The measured host was {timing['host']}. Each timed input has {timing['rounds']} shuffled samples after two warmups with both outputs checked. The timer includes process launch, input and output, and a blocking wait for child exit. A separate deadline bounds each launch. The Bash and Shell submissions in the timing table used `/bin/sh` on this host. Compilation is outside the time window.

[LOC vs. speed](expanded-loc-vs-speed.svg) · [Raw samples and validation](expanded-timings.json) · [Collector](collect-expanded.py) · [Benchmark runner](benchmark-expanded.py) · [Reproduction notes](reproduce-expanded.md)

[43-post pilot report](pilot-43.md) · [Paired Mech vs. Nim](nim-parity.md)
"""
    (a.out/'README.md').write_text(info)
    (a.out/'archive-inventory.json').write_bytes(a.inventory.read_bytes())
    print('coverage', c)
    print('tag groups',len(tagged),'literal tags',len(literal),'timed community',len(timed_community),'unique comment ids',len(ids),'languages',len(codes),'Haskell',len(h))
    print('Haskell medians',[(r['author'],r['median_ms']['puzzle']) for r in h])
    print('Fastest',winner['author'],launch(winner),'slowest',slowest['author'],launch(slowest),'smallest',shortest['author'],shortest['loc'])
    print('Counts',[(l,n,posts[l],len(grouped[l])) for l,n in ordered[:10]])
if __name__=='__main__':
    main()
