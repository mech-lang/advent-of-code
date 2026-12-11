import base64, collections, hashlib, json, lzma, re, textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent
THREAD = "https://www.reddit.com/r/adventofcode/comments/1y9uelt/"
EXT = dict(Python="py", Ruby="rb", Rust="rs", C="c", Nim="nim", Perl="pl", Shell="sh",
           TypeScript="ts", JavaScript="js", Java="java", Kotlin="kt", Excel="txt",
           PHP="php", Clojure="clj", Julia="jl", Scala="scala", Scheme="sls",
           PowerShell="ps1", **{"F#":"fs","C#":"cs","Andy C++":"txt"})
def language(body):
    match = re.search(r'\[language:\s*([^\]]+)\]', body.replace(r'\]', ']'), re.I)
    value = match[1].strip() if match else "Unknown"
    for prefix, name in [('python','Python'),('javascript','JavaScript'),('unix','Shell'),
                         ('powershell','PowerShell'),('scheme','Scheme')]:
        if value.lower().startswith(prefix):
            return name
    return next((name for name in EXT if name.lower()==value.lower()),value)

def inline(body):
    fenced = re.findall(r'^\s*\x60{3}[^\n]*\n(.*?)^\s*\x60{3}', body, re.M|re.S)
    if fenced:
        return fenced
    return [textwrap.dedent('\n'.join(g)) for g in re.findall(
        r'(?m)(?:^(?: {4}|\t)[^\n]*\n?)+(?:^\n(?= {4}|\t)(?:^(?: {4}|\t)[^\n]*\n?)+)*',body)
        for g in [g.splitlines()]]

def main():
    archive=json.loads((ROOT/'arctic').read_text())['data']
    remote=collections.defaultdict(list)
    for item in json.loads((ROOT/'github.json').read_text()):
        remote[item['id']].append(item)
    source_dir=ROOT/'sources'
    source_dir.mkdir(exist_ok=True)
    def save(record,name,source,url,kind,sha=None):
        p=source_dir / (record['id']+'--'+name)
        data=source.encode()
        p.write_bytes(data)
        record['files'].append(dict(name=p.name, origin=kind, url=url, blob_sha=sha,
                                    sha256=hashlib.sha256(data).hexdigest(),
                                    nonblank_loc=sum(bool(l.strip()) for l in source.splitlines()),
                                    bytes=len(data)))
    rows=[]
    for node in archive:
        d=node['data']
        if node['kind']!='t1' or d.get('parent_id')!='t3_1y9uelt':
            continue
        body=d.get('body','')
        lang=language(body)
        identifier=d['id']
        row=dict(id=identifier,author=d.get('author'),language=lang,comment=THREAD+'comment/'+identifier+'/',
                 urls=list(dict.fromkeys(re.findall(r'https?://[^\s)\]>]+',body))),
                 files=[], status="unreviewed")
        rows.append(row)
        for i,source in enumerate(inline(body)):
            save(row,f"inline-{i+1}.{EXT.get(lang,'txt')}",source,row['comment'],'inline')
        for i,url in enumerate(row['urls']):
            if url.startswith('https://topaz.github.io/paste/#'):
                try:
                    token=url.split('#',1)[1]
                    packed=base64.b64decode(token+'='*(-len(token)%4), validate=True)
                    source=lzma.decompress(packed,memlimit=64*1024*1024).decode()
                    save(row,f"paste-{i+1}.{EXT.get(lang,'txt')}",source,url,'paste')
                except (ValueError,lzma.LZMAError) as e:
                    row.setdefault('errors',[]).append(f"paste {i+1} {e}")
        for i,file in enumerate(remote[identifier]):
            if file.get('file'):
                save(row,f"github-{i+1}-"+Path(file['path']).name,file['file'],file['url'],'github',file.get('sha'))
        for match,name,ext in [('hextree','hextree','py'),('Old-Dinner4434','gitlab-ts','ts'),
                               ('onrustigescheikundig','gitlab-scheme','sls')]:
            if row['author']==match and (ROOT/name).exists():
                value=(ROOT/name).read_text()
                url=next(u for u in row['urls'] if 'gist.github.com' in u or 'gitlab.com' in u)
                if name=='hextree':
                    for file in json.loads(value)['files'].values():
                        save(row, 'gist-'+Path(file['filename']).name,file['content'],url,'gist')
                else:
                    save(row,'gitlab.'+ext,value,url,'gitlab')
    more=[n['data'] for n in archive if n['kind']=='more']
    for identifier in dict.fromkeys(i for m in more for i in m['children']):
        rows.append(dict(id=identifier,author=None,language=None,comment=THREAD+'comment/'+identifier+'/',
                         urls=[],files=[],status='body_unavailable'))
    controls=[]
    for key in ('prior-ednl','prior-nim','prior-terje','prior-parse','prior-int'):
        for file in remote[key]:
            row=dict(id=key,author=key.removeprefix('prior-'),language={'c':'C','nim':'Nim','rs':'Rust'}[file['path'].split('.')[-1]],files=[],urls=[file['url']],status='unreviewed')
            if file.get('file'):
                save(row,Path(file['path']).name,file['file'],file['url'],'github',file.get('sha'))
            controls.append(row)
    output=dict(thread=THREAD, archive_url='https://arctic-shift.photon-reddit.com/api/comments/tree?link_id=t3_1y9uelt&limit=100',
                archive_more_count=sum(m['count'] for m in more), comments=rows, prior_controls=controls)
    (ROOT/'inventory.json').write_text(json.dumps(output,indent=2)+'\n')
    print('Comments with bodies, body placeholders, files',len(rows)-sum(len(m['children']) for m in more),
          sum(len(m['children']) for m in more),sum(len(r['files']) for r in rows+controls))
if __name__=='__main__':
    main()
