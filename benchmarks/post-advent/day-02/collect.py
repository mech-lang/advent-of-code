"""Build a solution megathread inventory from a frozen comment tree and captured sources."""
import argparse
import base64
from collections import Counter, defaultdict
from hashlib import sha256
from html import unescape
import json
import lzma
from pathlib import Path
import re
import textwrap
from urllib.parse import parse_qs, unquote, urlsplit
import zlib

ROOT=Path(__file__).resolve().parent
LANGS={
 'Ada':'ada','APL':'apl','Assembly':'s','Bash':'sh','Batchfile':'bat','Dart':'dart','C':'c','C#':'cs','C++':'cpp','Clojure':'clj',
 'COBOL':'cob','Common Lisp':'lisp','Crystal':'cr','D':'d','Elixir':'exs','Emacs Lisp':'el',
 'F#':'fs','Factor':'factor','Forth':'fs','Fortran':'f90','Gleam':'gleam','Go':'go','Haskell':'hs',
 'J':'ijs','Java':'java','JavaScript':'js','Julia':'jl','K':'k','Kotlin':'kt','Lean 4':'lean','Lisp':'lisp',
 'Lua':'lua','Nim':'nim','OCaml':'ml','Odin':'odin','Pascal':'pas','Perl':'pl','PHP':'php',
 'PowerShell':'ps1','Prolog':'pl','Python':'py','R':'r','Racket':'rkt','Raku':'raku','Roc':'roc',
 'Ruby':'rb','Rust':'rs','Scala':'scala','Scheme':'scm','Shell':'sh','SQL':'sql','Swift':'swift',
 'TypeScript':'ts','Uiua':'ua','Vim':'vim','Zig':'zig','awk':'awk','dc':'dc','m4':'m4','Verilog':'v',
}
SOURCE_EXT=set(LANGS.values()) | {
 'bash','bashrc','cc','cxx','cljc','cl','dats','erl','fsx','hs','hsc','ipynb','kts','lhs','mjs',
 'ml','nix','nim','nims','nb','m','obj','pyw','rkt','sls','ss','sc','sml','sbt','ps','wat','wl',
 'xlsx','xlsm','ods','roc','st','f','f95','lgt','sld','ll','m4','bqn','ijs','lhs','ijs','goal','expr',
 'le','el','mec','mech','sqlrpgle','rpg','rpgile','ivy','sb','tinsel','chatter','mfour',
}
TAG=re.compile(r'\[\s*language(?:s)?\s*:\s*([^]\n]+?)\s*\\?\]',re.I)
URL=re.compile(r'https?://[^\s<>\]"'+chr(96)+r']+')

def norm(s):
    raw=s.replace(r'\_', '_').strip(' \\*_')
    n=raw.casefold()
    if re.fullmatch(r'lean(?:[ -]*v?4(?:\.\d+)*)?', n):
        return 'Lean 4'
    if re.fullmatch(r'(?:x86_64|aarch64|arm64|risc[- ]?v)\s+(?:asm|assembly)', n):
        return 'Assembly'
    if re.fullmatch(r'dc\s*\((?:gnu\s+)?v?\d+(?:\.\d+)*\)', n):
        return 'dc'
    if n in {'js', 'csharp/c#', 'c#/csharp', 'f#/fsharp', 'shell, bash', 'golfed m4', 'mfour', '(cursed) haskell'}:
        return {
            'js': 'JavaScript', 'csharp/c#': 'C#', 'c#/csharp': 'C#', 'f#/fsharp': 'F#',
            'shell, bash': 'Bash', 'golfed m4': 'm4', 'mfour': 'm4',
            '(cursed) haskell': 'Haskell',
        }[n]
    for starts,l in [
        (('python','cpython','pypy'),'Python'),(('javascript','node js'),'JavaScript'),
        (('typescript','typescriot','ts'),'TypeScript'),(('dyalog','apl'),'APL'),
        (('c++','cpp'),'C++'),(('csharp','c sharp'),'C#'),(('kotlin',),'Kotlin'),(('ocaml',),'OCaml'),
        (('scheme','guile scheme'),'Scheme'),(('swift',),'Swift'),(('scala',),'Scala'),
        (('emacs lisp','elisp'),'Emacs Lisp'),(('common lisp',),'Common Lisp'),
        (('bash',),'Bash'),(('unix/linux','shell','posix shell'),'Shell'),
        (('smalltalk',),'Smalltalk'),(('ngn/k',),'K'),
        (('wolfram','the wolfram','mathematica'),'Wolfram Language'),(('powershell','pwsh'),'PowerShell'),
        (('rust',),'Rust'),(('nim',),'Nim'),(('pascal','free pascal'),'Pascal'),
        (('perl',),'Perl'),(('go/','golang'),'Go'),(('vim',),'Vim'),(('lua',),'Lua'),
        (('swiprolog','swi-prolog','swi prolog','prolog'),'Prolog'),
        (('postgresql','oracle sql','mysql','databricks sql','duckdb sql','sqlite','sql','single-statement sql'),'SQL'),
        (('libre office calc','libreoffice calc'),'Excel'),
        (('google sheets',),'Excel'),(('excel','microsoft excel','ms excel'),'Excel'),
    ]:
        if n.startswith(starts):
            return l
    return next((l for l in LANGS if n==l.casefold()),raw)

def posted_tags(body):
    # Accept a closing brace typo on a standalone language tag.
    body=re.sub(r'(?im)^([ \t]*\\?\[[ \t]*languages?[ \t]*:[^]{}\r\n]+?)\\?\}[ \t]*$', r'\1]', body)
    body=re.sub(r'(\[\s*language(?:s)?\s*:\s*)\[([^\]\n]+)\]\([^()\n]*\)', r'\1\2', body, flags=re.I)
    return [tag.strip(' \\') for tag in TAG.findall(body)]


def tag_languages(tag):
    tag=re.sub(r'\s*\+\s*manual effort$', '', tag, flags=re.I)
    lower=tag.casefold()
    if lower == 'go/arm64 asm':
        return ['Go', 'Assembly']
    if lower in {'paper + pen', 'while riding my bike'}:
        return []
    parts=re.split(r'\s*(?<!\+)\+(?!\+)\s*|\s*&\s*|\s+(?:and|/)\s+',tag,flags=re.I)
    parts=[re.sub(r'^part\s+[12]\s*:\s*', '', part, flags=re.I) for part in parts]
    labels=[norm(part) for part in parts if not part.casefold().startswith('whatever you used')]
    return [label for label in labels if label.casefold() not in {'','none','unknown','n/a'}]


def language_aliases(tree):
    spellings=Counter(tag for kind,row in flatten(tree) if kind=='t1'
                      for tag in posted_tags(row.get('body','')))
    # For unlisted languages, keep the most used spelling as the display name.
    preferred={}
    normalized={}
    for tag in sorted(spellings,key=lambda tag:(-spellings[tag],tag.casefold(),tag)):
        languages=tag_languages(tag)
        for label in languages:
            preferred.setdefault(label.casefold(),label)
        normalized[tag]=[preferred[label.casefold()] for label in languages]
    return normalized


def links(body):
    urls=[]
    for match in URL.finditer(body):
        label_start=body[max(0,match.start()-4):match.start()]
        if label_start.endswith(('[','[*','[**','[***')) and body.startswith(('](https://','](http://'),match.end()):
            continue
        s=unescape(match[0]).replace(r'\_', '_').rstrip('.,;!:')
        depth=0
        for i,ch in enumerate(s):
            if ch=='(':
                depth+=1
            elif ch==')':
                if depth==0:
                    s=s[:i]
                    break
                depth-=1
        u=urlsplit(s)
        if u.hostname and s not in urls:
            urls.append(s)
    return urls

def blocks(body):
    """Preserve fenced and four-space code, including interior blank lines."""
    found=[]
    indented=[]
    open_fence=None
    code=[]
    def close_indent():
        if indented and any(x.strip() for x in indented):
            found.append(('', '\n'.join(indented).rstrip()+'\n'))
        indented.clear()
    escaped_fence=re.compile(r'^ {0,3}(?:\\'+chr(96)+r'){3,}[^\n]*$',re.M)
    if escaped_fence.search(body):
        # Old markdown sometimes escapes fenced blocks when pasted in new Reddit.
        body=re.sub(r'\\([*_'+chr(96)+r'])',r'\1',body)
    for line in body.expandtabs(4).splitlines():
        match=re.match(r'^ {0,3}('+chr(96)+r'{3,}|~{3,})(.*)$',line)
        if open_fence:
            if match and match[1][0]==open_fence[0] and len(match[1])>=len(open_fence) and not match[2].strip():
                found.append((fence_hint,'\n'.join(code).strip('\n')+'\n'))
                code=[];open_fence=None
            else:
                code.append(line)
        elif match:
            close_indent()
            open_fence=match[1]
            fence_hint=match[2].strip()
        elif line.startswith('    '):
            indented.append(line[4:])
        elif not line.strip() and indented:
            indented.append('')
        else:
            close_indent()
    if code:
        found.append((fence_hint,'\n'.join(code).strip('\n')+'\n'))
    close_indent()
    if not found:
        # A standalone code span and a labelled part are both common for one-liners.
        for line in body.splitlines():
            plain=line.strip()
            match=re.fullmatch(r'(?:\*{0,2}(?:part\s*[12]|p[12]|both parts)\*{0,2}\s*:\s*)?' +
                               chr(96)+r'([^'+chr(96)+r']+)'+chr(96),plain,re.I)
            if match and not TAG.fullmatch(match[1].strip()) and not re.match(r'https?://',match[1]):
                found.append(('',match[1]+'\n'))
    return [(hint,source) for hint,source in found if source.strip()]


def kind(url):
    u=urlsplit(url)
    host=u.hostname
    parts=u.path.strip('/').split('/')
    if host in {'uiua.org','www.uiua.org'} and u.path=='/pad' and 'src=' in u.query:
        return 'uiua_paste'
    if host=='morpholon.github.io' and 'c=' in u.fragment:
        return 'color_paste'
    if host=='topaz.github.io' and u.path.startswith('/paste') and u.fragment:
        return 'topaz'
    if host=='github.com' and len(parts)>=2:
        if len(parts)>=5 and parts[2]=='blob':
            if is_input(parts[-1]):
                return 'input_skip'
            suffix=Path(parts[-1]).suffix.lower()
            if suffix in {'.png','.jpg','.jpeg','.gif','.webp'}:
                return 'other_link'
            if suffix in {'.md','.svg','.pdf'}:
                return 'github_document'
            return 'github_file'
        if len(parts)>=4 and parts[2]=='tree':
            return 'github_directory'
        if len(parts)==2:
            return 'github_repo'
        if parts[2] in {'wiki','commit','pull'}:
            return 'github_document'
    if host in {'raw.githubusercontent.com','gist.githubusercontent.com'}:
        return 'input_skip' if is_input(parts[-1]) else 'github_raw'
    if host=='gist.github.com':
        return 'gist'
    if host=='git.bjornp.com' and ('/src/branch/' in u.path or '/src/commit/' in u.path):
        return 'input_skip' if is_input(parts[-1].rstrip('~*')) else 'other_forge'
    if host in {'codeberg.org','gitlab.com','gitlab.fi.muni.cz','git.sr.ht','repo.or.cz','git.creativesolutionsoffice.de','code.hopium.club','forge.axfive.net'}:
        return 'other_forge'
    if host=='pastebin.com':
        return 'pastebin'
    if host in {'docs.google.com','stanosphere.github.io','bhugo.dev','paste.rs','hastebin.com','rentry.co','ivanr3d.com',
                'aoc.csokavar.hu','brianobot.tech','wooledge.org','easylang.online','easylang.com',
                'adamcrussell.livejournal.com','blog.rroessler.io','pietroppeter.github.io',
                'work.njae.me.uk','kbielefe.github.io','aoc2026.knollfear.com','josiah.win',
                'advent-of-code.xavd.id','pastey.gg','scratch.mit.edu',
                'p.0w.is','pastes.io','spongebin.dev','timfennis.github.io','ideone.com','zigbin.io'}:
        return 'source_page'
    if host and host.endswith('reddit.com') and '/comments/' in u.path:
        return 'related_comment'
    return 'other_link'

def is_input(name):
    n=unquote(name).lower()
    return bool(re.fullmatch(r'(?:.*[_-])?(?:input|inputs|puzzle[_-]?input|secret|credentials)(?:[_-]?\d*)?(?:\..*)?',n)) or n.endswith(('.zip','.tar','.exe','.app'))

def natural_name(name):
    return re.sub(r'[^-._0-9a-zA-Z]','_',unquote(name))[-105:] or 'source.txt'

def flatten(tree):
    for node in tree:
        data=node['data']
        yield node['kind'],data
        replies=data.get('replies')
        if isinstance(replies,dict):
            yield from flatten(replies.get('data',{}).get('children',[]))

def load_json(file,default):
    return json.loads(file.read_text()) if file.exists() else default

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace',type=Path,default=ROOT)
    ap.add_argument('--tree',type=Path)
    ap.add_argument('--post',type=Path)
    ap.add_argument('--live-count',type=int)
    a=ap.parse_args()
    workspace=a.workspace.resolve()
    tree=json.loads((a.tree or workspace/'archive-tree.json').read_text())['data']
    post=json.loads((a.post or workspace/'archive-post.json').read_text())['data'][0]
    parent='t3_'+post['id']
    thread='https://www.reddit.com'+post['permalink'].rstrip('/')+'/'
    archive=f'https://arctic-shift.photon-reddit.com/api/comments/tree?link_id={parent}&limit=2000'
    aliases=language_aliases(tree)
    downloadable=load_json(workspace/'source-fetch.json',[])
    for entry in load_json(workspace/'manual-sources.json',[]):
        path=(workspace/entry['file']).resolve()
        if not path.is_relative_to(workspace):
            raise ValueError('A manual source file must be inside the day cache')
        item=dict(url=entry['url'],origin='manual',name=path.name,
                  file_url=entry.get('source_url',entry['url']),review=entry.get('note','Manually recovered source'),
                  structured=entry.get('structured',False))
        if entry.get('binary'):
            item['content_b64']=base64.b64encode(path.read_bytes()).decode()
        else:
            item['content']=path.read_text(encoding='utf-8')
        downloadable.append(item)
    by_url=defaultdict(list)
    for f in downloadable:
        by_url[f['url']].append(f)
    rows=[]
    ids=set()
    sources=workspace/'sources'
    sources.mkdir(exist_ok=True)

    def save(row,origin,name,source,url,sha=None,review=None,format='text'):
        if not source or (format=='text' and not source.strip()):
            return
        if isinstance(source,str):
            data=source.encode()
        else:
            data=source
        fingerprint=sha256(data).hexdigest()
        if any(f['sha256']==fingerprint for f in row['files']):
            return
        filename=f"{row['id']}--{origin}-{natural_name(name)}"
        if any(f['file']==filename for f in row['files']):
            stem=Path(filename).stem
            filename=f'{stem}-{fingerprint[:8]}{Path(filename).suffix}'
        (sources/filename).write_bytes(data)
        row['files'].append(dict(file=filename,origin=origin,url=url,sha256=fingerprint,
              blob_sha=sha,bytes=len(data),format=format,
              nonblank_loc=sum(bool(l.strip()) for l in data.splitlines()) if format=='text' else None,
              review=review))

    missing=[]
    for node,d in flatten(tree):
        if node=='more':
            missing.append(dict(parent=d.get('parent_id'),count=d.get('count'),ids=d.get('children',[])))
            continue
        if node!='t1' or d['id'] in ids:
            continue
        ids.add(d['id'])
        body=d.get('body','')
        tags=posted_tags(body)
        lang=list(dict.fromkeys(language for tag in tags for language in aliases[tag]))
        origin='tag' if tags else 'untagged'
        top=d['parent_id']==parent
        row=dict(id=d['id'],parent=d['parent_id'],author=d.get('author'),created_utc=d.get('created_utc'),
                 score=d.get('score'),top_level=top,permalink=thread+d['id']+'/',
                 language_tags=tags,languages=lang,language_origin=origin,
                 classification='unavailable_body' if body.strip() in {'','[deleted]','[removed]'}
                  else 'tagged_submission' if top and lang else 'untagged_top_level' if top
                  else 'tagged_reply' if lang else 'reply',
                 files=[],links=[])
        rows.append(row)
        # Keep reply snippets for review. Explanatory snippets are candidates.
        if body.strip() not in {'','[deleted]','[removed]'}:
            pieces=blocks(body)
            if not pieces and lang==['awk']:
                for line in body.splitlines():
                    clean=line.replace(r'\*','*').strip()
                    if clean.startswith(('awk ', 'gawk ', 'mawk ')):
                        pieces.append(('awk',clean+'\n'))
            if not pieces and lang==['Excel']:
                pieces.extend(('', line.replace(r'\*','*').strip()+'\n') for line in body.splitlines()
                              if re.match(r'^\s*=[^=\s]', line))
            for index,(hint,data) in enumerate(pieces,1):
                ext=LANGS.get(norm(hint),LANGS.get(lang[0],'txt') if lang else 'txt')
                save(row,'inline',f'{index}.{ext}',data,row['permalink'],review='snippet')
        posted_links=links(body)
        if row['permalink'] in by_url and row['permalink'] not in posted_links:
            posted_links.append(row['permalink'])
        for ix,url in enumerate(posted_links,1):
            k=kind(url)
            outcome={'url':url,'kind':k}
            row['links'].append(outcome)
            if k=='color_paste' and url not in by_url:
                try:
                    token=parse_qs(urlsplit(url).fragment)['c'][0]
                    packed=base64.urlsafe_b64decode(token+'='*(-len(token)%4))
                    dec=zlib.decompressobj(31)
                    data=dec.decompress(packed,1024*1024+1)
                    if not dec.eof or len(data)>1024*1024:
                        raise ValueError('incomplete or oversized paste')
                    data.decode('utf-8')
                    save(row,'paste',f'{ix}.{LANGS.get(lang[0],"txt") if lang else "txt"}',data,url)
                    outcome['status']='available'
                except (ValueError,KeyError,zlib.error) as error:
                    outcome.update(status='decode_failure',detail=str(error))
            elif k=='topaz' and url not in by_url:
                try:
                    fragment=urlsplit(url).fragment
                    token=base64.b64decode(fragment+'='*(-len(fragment)%4),validate=True)
                    decomp=lzma.LZMADecompressor(memlimit=64*1024*1024)
                    data=decomp.decompress(token,max_length=1024*1024+1)
                    if not decomp.eof or len(data)>1024*1024:
                        raise ValueError('incomplete or oversized paste')
                    data.decode('utf-8')
                    save(row,'paste',f'{ix}.{LANGS.get(lang[0],"txt") if lang else "txt"}',data,url)
                    outcome['status']='available'
                except (ValueError,lzma.LZMAError) as error:
                    outcome.update(status='decode_failure',detail=str(error))
            elif k=='uiua_paste' and url not in by_url:
                try:
                    version, token=parse_qs(urlsplit(url).query)['src'][0].split('__',1)
                    if not version:
                        raise ValueError('Uiua pad language version missing')
                    data=base64.urlsafe_b64decode(token+'='*(-len(token)%4))
                    try:
                        data.decode('utf-8')
                    except UnicodeDecodeError:
                        decoder=zlib.decompressobj()
                        data=decoder.decompress(data,1024*1024+1)
                        if not decoder.eof:
                            raise ValueError('Incomplete or oversized Uiua pad source')
                        data.decode('utf-8')
                    if len(data)>1024*1024:
                        raise ValueError('Oversized Uiua pad source')
                    save(row,'paste',f'{ix}.ua',data,url)
                    outcome['status']='available'
                except (ValueError,KeyError,zlib.error) as error:
                    outcome.update(status='decode_failure',detail=str(error))
            elif url in by_url:
                for item in by_url[url]:
                    content=item.get('content')
                    source_format='text'
                    if item.get('content_b64'):
                        content=base64.b64decode(item['content_b64'],validate=True)
                        source_format='binary project'
                    elif item.get('origin') in {'scratch_project','spreadsheet_formulas'} or item.get('structured'):
                        source_format='structured source'
                    if content:
                        save(row,item['origin'],item['name'],content,item.get('file_url',url),
                             item.get('blob_sha'),item.get('review'),source_format)
                outcome['status']='available' if any(f.get('content') or f.get('content_b64') for f in by_url[url]) else 'unresolved'
                issues=[x['error'] for x in by_url[url] if x.get('error')]
                if issues:
                    outcome['details']=list(dict.fromkeys(issues))
            elif k not in {'related_comment','other_link','input_skip'}:
                outcome['status']='pending'
    for row in rows:
        if row['top_level']:
            row['source_state']=('collected_candidate' if row['files'] else
                 'linked_source_unresolved' if any(l.get('status') for l in row['links']) else
                 'no_source_detected')
        coverage=dict(archived_comments=len(rows),
                  top_level=sum(r['top_level'] for r in rows),
                  replies=sum(not r['top_level'] for r in rows),
                  language_classified_top_level=sum(r['top_level'] and bool(r['languages']) for r in rows),
                  tagged_top_level=sum(r['top_level'] and r['language_origin']=='tag' for r in rows),
                  untagged_top_level=sum(r['top_level'] and not r['language_tags'] for r in rows),
                  single_language_top_level=sum(r['top_level'] and len(r['languages'])==1 for r in rows),
                  multiple_language_top_level=sum(r['top_level'] and len(r['languages'])>1 for r in rows),
                  archived_parent_count=post.get('num_comments'),
                  live_observed_count=a.live_count,live_count_source='live Reddit' if a.live_count is not None else None,
                  latest_archived_created_utc=max((r['created_utc'] or 0) for r in rows),
                  source_files=sum(len(r['files']) for r in rows),collapsed_archive_nodes=missing)
    out=dict(thread=thread, archive=archive, post_title=post['title'], coverage=coverage, language_aliases=aliases, comments=rows)
    (workspace/'archive-inventory.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    queue=defaultdict(list)
    for row in rows:
        for l in row['links']:
            if l.get('status')=='pending':
                queue[(l['kind'],l['url'])].append(row['id'])
    (workspace/'source-queue.json').write_text(json.dumps([dict(kind=k,url=u,comments=ids)
                     for (k,u),ids in queue.items()],indent=2)+'\n')
    print(json.dumps(coverage))
    print('Links pending',Counter(k for k,u in queue))
    print('Top-level by source status',Counter(r['source_state'] for r in rows if r['top_level']))
    print('Language memberships',Counter(l for r in rows if r['top_level'] for l in r['languages']).most_common(15))

if __name__=='__main__':
    main()
