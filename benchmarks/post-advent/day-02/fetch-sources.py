"""Fetch the public files and pastes referenced by a solution megathread."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, quote, unquote, urlencode, urljoin, urlsplit, urlunsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from collect import SOURCE_EXT, blocks, is_input

ROOT = Path(__file__).resolve().parent
SOURCE_LIMIT = 2 * 1024 * 1024
TREE_LIMIT = 12 * 1024 * 1024


class PreformattedText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.current = []
        self.snippets = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'pre':
            self.depth += 1
        if tag == 'br' and self.depth:
            self.current.append('\n')
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag == 'pre' and self.depth:
            self.depth -= 1
            if not self.depth:
                self.snippets.append(''.join(self.current).strip('\n'))
                self.current.clear()

    def handle_data(self, data):
        if self.depth:
            self.current.append(data)


def get(url, limit=SOURCE_LIMIT):
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': '*/*'})
    with urlopen(request, timeout=12) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f'Response exceeds {limit} bytes')
        return data, response.headers.get_content_type(), response.geturl()


def get_json(url, limit=SOURCE_LIMIT):
    return json.loads(get(url, limit)[0])


def text_source(data):
    text = data.decode('utf-8')
    chars = text.strip()
    if not chars or '\0' in chars or chars.startswith('version https://git-lfs.github.com/spec/v1'):
        raise ValueError('Empty source, binary data or Git LFS pointer')
    return text


def record(link, url, name, data, review=None, blob=False):
    text = text_source(data)
    if re.fullmatch(r'[roygbv\s]{20,}|[.#\s]{20,}', text):
        raise ValueError('Payload consists of puzzle instructions or grid input')
    blob_sha = sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() if blob else None
    return dict(url=link['url'], origin=link['kind'], name=name, content=text,
                file_url=url, review=review, blob_sha=blob_sha)


def snippets(link, text, url):
    if urlsplit(url).path.lower().endswith(('.md', '.rst')):
        candidates = [code for _, code in blocks(text)]
    else:
        parser = PreformattedText()
        parser.feed(text)
        candidates = parser.snippets
    results = []
    for i, code in enumerate(candidates, 1):
        if not code.strip():
            continue
        try:
            results.append(record(link, url, f'excerpt-{i}.txt', (code.rstrip() + '\n').encode(), 'page excerpt'))
        except ValueError:
            continue
    return results


def gh_raw(repo, path):
    return 'https://raw.githubusercontent.com/' + repo + '/' + quote(path, safe='/@:')


def gh_file(link, repo, path):
    url = gh_raw(repo, path)
    data, ctype, final_url = get(url)
    name = PurePosixPath(path).name
    if ctype == 'text/html' or name.lower().endswith(('.md', '.rst')):
        result = snippets(link, text_source(data), final_url)
        if not result:
            raise ValueError('Document contains no extractable code')
        return result
    return [record(link, final_url, name, data, blob=True)]


def source_paths(paths, prefix, year, day):
    corner = re.compile(rf'(?<![a-z0-9])(?:day[-_ ]*|[dq][-_ ]*|aoc[-_ ]*|puzzle[-_ ]*)?0*{day}(?!\d)', re.I)
    year_pattern = re.compile(r'(?<!\d)(20\d{2})(?!\d)')
    scoped = []
    for path in paths:
        if prefix and path != prefix and not path.startswith(prefix + '/'):
            continue
        file = PurePosixPath(path)
        if is_input(file.name) or file.stem.lower() in {'input', 'example', 'sample', 'test_input'}:
            continue
        if file.suffix.lower().lstrip('.') not in SOURCE_EXT and file.suffix.lower() not in {'.md', '.rs', '.mech', '.mec', '.xlsx', '.yml'}:
            continue
        years = {int(value) for value in year_pattern.findall(path)}
        if years and year not in years:
            continue
        parts = file.with_suffix('').parts
        if not any(corner.search(part) for part in parts):
            continue
        scoped.append((bool(years), path))
    if any(has_year for has_year, _ in scoped):
        scoped = [(has_year, path) for has_year, path in scoped if has_year]
    found = [path for _, path in scoped]
    code = [path for path in found if not path.lower().endswith('.md')]
    return sorted(code or found)


def git_sources(link, repository, ref, select_paths, source_url, *, documents=False):
    # A partial bare fetch reads the linked revision without checking out any files.
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
    results = []
    with TemporaryDirectory(prefix='aoc-source-') as directory:
        git = ['git', '-C', directory, '-c', 'core.hooksPath=/dev/null', '-c', 'credential.helper=']

        def run(*args, timeout=12):
            return subprocess.run([*git, *args], env=env, check=True, capture_output=True,
                                  timeout=timeout).stdout

        run('init', '--bare', '--quiet')
        run('remote', 'add', 'origin', repository)
        run('config', 'remote.origin.promisor', 'true')
        run('config', 'remote.origin.partialclonefilter', 'blob:none')
        run('fetch', '--quiet', '--depth=1', '--no-tags', '--filter=blob:none', '--', 'origin', ref, timeout=25)
        revision = run('rev-parse', 'FETCH_HEAD').decode().strip()
        names = run('ls-tree', '-rz', '--name-only', revision)
        if len(names) > TREE_LIMIT:
            raise ValueError('Git tree exceeds the source listing size limit')
        paths = select_paths(names.decode().rstrip('\0').split('\0'))
        if not paths:
            raise ValueError('No matching source file in the linked Git revision')
        for path in paths:
            name = PurePosixPath(path).name
            url = source_url(revision, path)
            spec = revision + ':' + path
            try:
                if int(run('cat-file', '-s', spec)) > SOURCE_LIMIT:
                    raise ValueError('Source exceeds the file size limit')
                data = run('show', spec)
                if documents and name.lower().endswith(('.md', '.rst')):
                    excerpts = snippets(link, text_source(data), url)
                    if not excerpts:
                        raise ValueError('Document contains no extractable code')
                    results.extend(excerpts)
                else:
                    results.append(record(link, url, name, data, blob=True))
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                results.append(dict(url=link['url'], error=f'{path}: {error}'))
    return results


def github_tree(link, repo, ref, prefix, year, day, suffix=None):
    url = f'https://api.github.com/repos/{repo}/git/trees/{quote(ref, safe="")}?recursive=1'
    def choose(paths):
        candidates = source_paths(paths, prefix, year, day)
        if suffix:
            return [path for path in candidates if PurePosixPath(path).suffix.lower() == suffix]
        return candidates

    try:
        tree = get_json(url, TREE_LIMIT)
    except HTTPError as error:
        if error.code not in {403, 429}:
            raise
        error.close()
        return git_sources(link, f'https://github.com/{repo}.git', ref, choose,
                           lambda revision, path: gh_raw(repo, revision + '/' + path), documents=True)
    candidates = choose([node['path'] for node in tree['tree'] if node['type'] == 'blob'])
    if not candidates:
        raise ValueError(f'No matching Day {day} source file identified in repository tree')
    results = []
    for path in candidates:
        try:
            results.extend(gh_file(link, repo, ref + '/' + path))
        except (OSError, ValueError) as error:
            results.append(dict(url=link['url'], error=f'{path}: {error}'))
    if tree.get('truncated'):
        results.append(dict(url=link['url'], error='GitHub returned a truncated repository tree'))
    return results


def get_github(link, year, day):
    u = urlsplit(link['url'])
    parts = unquote(u.path.strip('/')).split('/')
    repo = '/'.join(parts[:2])
    if len(parts) >= 5 and parts[2] == 'blob':
        if is_input(parts[-1]):
            raise ValueError('Path names a puzzle input')
        try:
            return gh_file(link, repo, '/'.join(parts[3:]))
        except HTTPError as error:
            if error.code != 404:
                raise
            suffix = PurePosixPath(parts[-1]).suffix.lower()
            candidates = github_tree(link, repo, 'HEAD', '', year, day, suffix)
            for source in candidates:
                if source.get('content'):
                    source['review'] = 'Day source located in the linked repository after the posted path returned 404'
            return candidates
    if len(parts) == 2 or (len(parts) >= 4 and parts[2] == 'tree'):
        ref, prefix = (parts[3], '/'.join(parts[4:])) if len(parts) >= 4 else ('HEAD', '')
        return github_tree(link, repo, ref, prefix, year, day)
    if len(parts) >= 4 and parts[2] == 'pull' and parts[3].isdigit():
        endpoint = f'https://api.github.com/repos/{repo}/pulls/{parts[3]}'
        files = get_json(endpoint + '/files?per_page=100')
        paths = source_paths([file['filename'] for file in files if file['status'] != 'removed'], '', year, day)
        if paths:
            head = get_json(endpoint)['head']
            return [entry for path in paths
                    for entry in gh_file(link, head['repo']['full_name'], head['sha'] + '/' + path)]
    if len(parts) >= 4 and parts[2] == 'commit':
        commit = get_json(f'https://api.github.com/repos/{repo}/commits/{quote(parts[3], safe="")}')
        paths = source_paths([f['filename'] for f in commit.get('files', []) if f['status'] != 'removed'], '', year, day)
        if paths:
            return [entry for path in paths for entry in gh_file(link, repo, parts[3] + '/' + path)]
    raise ValueError('GitHub link has no source file or identifiable Day solution')


def get_gist(link):
    gist_id = unquote(urlsplit(link['url']).path.strip('/')).split('/')[-1]
    try:
        gist = get_json('https://api.github.com/gists/' + quote(gist_id, safe=''))
    except HTTPError as error:
        if error.code not in {403, 429}:
            raise
        error.close()
        return git_sources(link, f'https://gist.github.com/{gist_id}.git', 'HEAD',
                           lambda paths: [path for path in paths if path and not is_input(PurePosixPath(path).name)],
                           lambda revision, path: f'https://gist.github.com/{gist_id}/raw/{revision}/{quote(path, safe="")}')
    result = []
    for name, file in gist['files'].items():
        if is_input(name):
            continue
        data = get(file['raw_url'])[0] if file.get('truncated') else (file.get('content') or '').encode()
        if data:
            result.append(record(link, file['raw_url'], name, data))
    if not result:
        raise ValueError('Gist has no usable non-input text files')
    return result


def forge_url(u):
    path = u.path
    if '/-/blob/' in path:
        path = path.replace('/-/blob/', '/-/raw/', 1)
    elif '/src/branch/' in path:
        path = path.replace('/src/branch/', '/raw/branch/', 1)
    elif '/src/commit/' in path:
        path = path.replace('/src/commit/', '/raw/commit/', 1)
    elif u.hostname == 'git.sr.ht' and '/item/' in path:
        path = path.replace('/tree/', '/blob/', 1)
    elif u.hostname == 'repo.or.cz' and '/blob/HEAD:/' in path:
        path = path.replace('/blob/HEAD:/', '/blob_plain/HEAD:/', 1)
    return urlunsplit((u.scheme, u.netloc, path, u.query, ''))


def gitlab_tree(link, year, day):
    u = urlsplit(link['url'])
    project, ref_path = u.path.lstrip('/').split('/-/tree/', 1)
    ref, _, prefix = ref_path.partition('/')
    api = urlunsplit((u.scheme, u.netloc, '/api/v4/projects/' + quote(project, safe='') + '/repository/tree',
                      urlencode({'ref': ref, 'path': prefix, 'per_page': 100, 'recursive': 'true'}), ''))
    files = get_json(api)
    candidates = source_paths([f['path'] for f in files if f['type'] == 'blob'], prefix, year, day)
    if not candidates:
        raise ValueError(f'No Day {day} source file identified in GitLab directory')
    result = []
    for path in candidates:
        url = f'{u.scheme}://{u.netloc}/{project}/-/raw/{ref}/{quote(path, safe="/")}'
        data, _, final_url = get(url)
        result.append(record(link, final_url, PurePosixPath(path).name, data, blob=True))
    return result


def get_page(link):
    u = urlsplit(link['url'])
    if u.hostname == 'docs.google.com':
        raise ValueError('Public spreadsheet formula source needs a separate capture')
    if u.hostname == 'pastebin.com':
        url = 'https://pastebin.com/raw/' + u.path.strip('/').removeprefix('raw/')
    elif u.hostname == 'ideone.com':
        url = 'https://ideone.com/plain/' + u.path.strip('/').removeprefix('plain/')
    elif u.hostname == 'zigbin.io':
        url = 'https://zigbin.io/raw/' + u.path.strip('/').removeprefix('raw/')
    elif u.hostname in {'easylang.online', 'easylang.com'} and re.fullmatch(r'/aoc/\d{2}/?', u.path):
        day = parse_qs(u.query).get('day', [''])[0]
        url = forge_url(u)
        if re.fullmatch(r'0?[1-9]|1\d|2[0-5]', day):
            url = urlunsplit((u.scheme, u.netloc, u.path.rstrip('/') + f'/{int(day)}.el', '', ''))
    elif u.hostname == 'pastey.gg':
        url = f'{u.scheme}://{u.netloc}/raw/{u.path.strip("/")}'
    else:
        url = forge_url(u)
    data, ctype, final_url = get(url)
    name = PurePosixPath(unquote(urlsplit(final_url).path)).name or 'source.txt'
    if is_input(name):
        raise ValueError('Path names a puzzle input')
    if ctype != 'text/html':
        return [record(link, final_url, name, data)]
    tree = snippets(link, text_source(data), final_url)
    if tree:
        return tree
    if u.hostname == 'repo.or.cz' and '/blob/HEAD:/' in u.path:
        project, _, path = unquote(u.path).partition('/blob/HEAD:/')
        if path and not is_input(PurePosixPath(path).name):
            repository = 'https://repo.or.cz' + project
            return git_sources(link, repository, 'HEAD', lambda paths: [p for p in paths if p == path],
                               lambda revision, file: f'{repository}/blob/{revision}:/{quote(file, safe="/")}')
    raise ValueError('Page contains no extractable code blocks')


def fetch(link, year, day):
    try:
        category = link['kind']
        if category in {'github_file', 'github_directory', 'github_repo', 'github_document'}:
            return get_github(link, year, day)
        if category == 'gist':
            return get_gist(link)
        if category == 'other_forge' and '/-/tree/' in link['url']:
            return gitlab_tree(link, year, day)
        return get_page(link)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return [dict(url=link['url'], error=str(error))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=ROOT)
    parser.add_argument('--year', type=int, default=2026)
    parser.add_argument('--day', type=int, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--retry', action='store_true', help='Retry URLs with no usable source')
    args = parser.parse_args()
    queue = json.loads((args.workspace / 'source-queue.json').read_text())
    if args.retry:
        inventory = json.loads((args.workspace / 'archive-inventory.json').read_text())
        queued_urls = {link['url'] for link in queue}
        for post in inventory['comments']:
            for link in post['links']:
                if link.get('status') == 'unresolved' and link['url'] not in queued_urls:
                    queue.append(link)
                    queued_urls.add(link['url'])
    destination = args.workspace / 'source-fetch.json'
    rows = json.loads(destination.read_text()) if destination.exists() else []
    available = {row['url'] for row in rows if row.get('content') or row.get('content_b64')}
    done = available if args.retry else {row['url'] for row in rows}
    pending = [link for link in queue if link['url'] not in done]
    retried_urls = {link['url'] for link in pending}
    rows = [row for row in rows if row['url'] not in retried_urls]
    print(f'Fetching {len(pending)} unresolved links', flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for batch in pool.map(lambda link: fetch(link, args.year, args.day), pending):
            rows.extend(batch)
    destination.write_text(json.dumps(rows, ensure_ascii=False) + '\n')
    successful = {row['url'] for row in rows if row.get('content') or row.get('content_b64')}
    print(f'Links with source: {len(successful)}. Captured files: {sum(bool(row.get("content")) for row in rows)}.')
    print(f'Links without source: {len({row["url"] for row in rows} - successful)}.')


if __name__ == '__main__':
    main()
