"""Collect one Advent of Code megathread and update the cumulative study."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from fcntl import LOCK_EX, flock
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from public_reports import public_bytes

STUDY = Path(__file__).resolve().parent
TOOLS = STUDY / 'day-02'
ARCHIVE = 'https://arctic-shift.photon-reddit.com'
ARCHIVE_LIMIT = 12 * 1024 * 1024


def thread_id(value):
    if '://' in value:
        url = urlsplit(value)
        match = re.match(r'^/r/adventofcode/comments/([a-z0-9]+)(?:/|$)', url.path, re.I)
        if url.hostname not in {'www.reddit.com', 'old.reddit.com', 'reddit.com'} or not match:
            raise argparse.ArgumentTypeError('Use an r/adventofcode megathread URL or Reddit post ID')
        return match[1].lower()
    if not re.fullmatch(r'[a-z0-9]{5,12}', value, re.I):
        raise argparse.ArgumentTypeError('Invalid Reddit post ID')
    return value.lower()


def archive_json(route, **params):
    url = ARCHIVE + route + '?' + urlencode(params)
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25) as response:
        data = response.read(ARCHIVE_LIMIT + 1)
    if len(data) > ARCHIVE_LIMIT:
        raise ValueError('Archive exceeded the response size limit')
    document = json.loads(data)
    if not isinstance(document.get('data'), list) or not document['data']:
        raise ValueError('The Reddit archive returned no data for this thread')
    return document


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def prepare_archive(args, cache):
    post_path = cache / 'archive-post.json'
    tree_path = cache / 'archive-tree.json'
    cached = json.loads(post_path.read_text()) if post_path.is_file() else None
    cached_id = cached['data'][0]['id'] if cached else None
    if cached_id and args.thread and cached_id != args.thread:
        raise ValueError(f'This cache belongs to Reddit thread {cached_id}. Choose a separate cache directory.')
    identifier = args.thread or cached_id
    if not identifier:
        raise ValueError('Supply --thread with the megathread URL or ID for the first collection of a day')

    reuse = cached is not None and tree_path.is_file() and not args.refresh
    if args.offline and not reuse:
        raise ValueError('Offline mode requires the cached post and comment tree')
    if reuse:
        post = cached
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            post_task = pool.submit(archive_json, '/api/posts/ids', ids=identifier)
            tree_task = pool.submit(archive_json, '/api/comments/tree', link_id='t3_' + identifier, limit=2000)
            post, tree = post_task.result(), tree_task.result()
    record = post['data'][0]
    pattern = rf'\b{args.year}\s+Day\s+0?{args.day}\s+Solutions\b'
    if record['id'] != identifier or not re.search(pattern, record['title'], re.I):
        raise ValueError(f'The archived thread title does not match the requested day: {record["title"]}')
    if not reuse:
        write_atomic(tree_path, (json.dumps(tree, ensure_ascii=False) + '\n').encode())
        write_atomic(post_path, (json.dumps(post, ensure_ascii=False) + '\n').encode())


def run_tool(script, *arguments):
    subprocess.run([sys.executable, str(TOOLS / script), *map(str, arguments)], check=True)


def read_counts(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def gathered_days(study, day, report):
    paths = {}
    for path in study.glob('day-*/language-counts.csv'):
        match = re.fullmatch(r'day-(\d+)', path.parent.name)
        if match:
            paths[int(match[1])] = path
    paths[day] = report / 'language-counts.csv'
    return dict(sorted(paths.items()))


def study_index(year, paths, cumulative):
    totals = read_counts(cumulative / 'language-counts.csv')
    total_submissions = sum(int(r['tagged_posts']) for r in totals)
    text = f"""# Advent of Code {year} community solution study

The collected days contain **{total_submissions:,} tagged submissions across {len(totals)} languages**.

![Cumulative language frequency on a log scale](cumulative/language-frequency.png)

[Per-day and cumulative counts for every language](cumulative/language-counts.csv)

| Day | Tagged submissions | Languages | Submissions with source candidates | Timed programs |
| --- | ---: | ---: | ---: | ---: |
"""
    for day, path in paths.items():
        rows = read_counts(path)
        tagged = sum(int(row['tagged_posts']) for row in rows)
        source = sum(int(row.get('posts_with_source', row.get('posts_with_source_candidates', 0))) for row in rows)
        timed = sum(int(row.get('timed_variants') or 0) for row in rows)
        text += f'| [{day}](day-{day:02d}/README.md) | {tagged} | {len(rows)} | {source} | {timed or "—"} |\n'
    text += """
## Collection and measurement

A top-level post contributes one count per independently submitted language, even when a submission has several files or covers one part. Multi-language workflows are excluded. Case, version, and tooling variants share a language label. Excel includes Google Sheets and LibreOffice Calc. Lean tags use the Lean 4 label. The [review ledger](submission-reviews.json) records how multi-language tags and source-bearing author replies were handled. Replies can supply a missing part for the original submission. Timings cover programs that passed both answer checks.

## Collect another day

Run with Python 3.9 or later and Swift on macOS.

```sh
python3 benchmarks/post-advent/collect-day.py DAY --thread MEGATHREAD_URL_OR_ID
```

The command saves archive and source snapshots in `benchmarks/post-advent/.cache/day-NN/`, writes the day's reports, and rebuilds the cumulative static chart. It reuses the saved thread on later runs. `--refresh` downloads a newer archive snapshot and retries unresolved links. `--offline` rebuilds from the cache.

## Review sources

Open the day's `source-review.csv` for links that need attention. Place a recovered file inside the day cache and record its provenance in `manual-sources.json`.

```json
[
  {
    "url": "https://example.com/post-original-link",
    "source_url": "https://example.com/path/to/recovered-source",
    "file": "manual/solution.rs",
    "note": "Recovered from the author's linked repository"
  }
]
```

For recovered inline code, use the comment permalink as `url`. Rerun with `--offline` to incorporate the recovered files and update the reports. Source files and original archive bodies live in the local cache. The public reports carry links, file digests, and collection status. For self-contained pastes, the reports link to the Reddit comments that shared them.
"""
    return text


def publish(args, cache, report, cumulative):
    study = args.study_dir
    lock = study / '.cache/publish.lock'
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open('a') as publication:
        flock(publication, LOCK_EX)
        paths = gathered_days(study, args.day, report)
        daily_svg = report / 'language-frequency.svg'
        combined_svg = cumulative / 'language-frequency.svg'
        run_tool('plot-languages.py', paths[args.day], daily_svg, '--day', args.day)
        run_tool('plot-languages.py', *paths.values(), combined_svg, '--day', *paths,
                 '--totals', cumulative / 'language-counts.csv')
        module_cache = cache / 'clang-module-cache'
        module_cache.mkdir(exist_ok=True)
        subprocess.run(['swift', str(STUDY / 'render-chart.swift'), str(daily_svg), str(combined_svg)],
                       env={**os.environ, 'CLANG_MODULE_CACHE_PATH': str(module_cache)}, check=True)
        index = study_index(args.year, paths, cumulative)
        for source in report.iterdir():
            if source.suffix != '.svg':
                write_atomic(study / f'day-{args.day:02d}' / source.name, public_bytes(source))
        for name in ('language-counts.csv', 'language-frequency.png'):
            write_atomic(study / 'cumulative' / name, public_bytes(cumulative / name))
        write_atomic(study / 'README.md', index.encode())
    print(f'Updated the study through {len(paths)} collected days.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('day', type=int)
    parser.add_argument('--year', type=int, default=2026)
    parser.add_argument('--thread', type=thread_id, help='Reddit solution megathread URL or post ID')
    parser.add_argument('--cache-dir', type=Path, help='Override the local cache directory for this day')
    parser.add_argument('--study-dir', type=Path, default=STUDY)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--offline', action='store_true', help='Use cached archive and source snapshots')
    mode.add_argument('--refresh', action='store_true', help='Refresh the archive and retry source links')
    args = parser.parse_args()
    if args.day < 1:
        parser.error('Day must be positive')
    args.study_dir = args.study_dir.resolve()
    cache = (args.cache_dir or args.study_dir / f'.cache/day-{args.day:02d}').resolve()
    cache.mkdir(parents=True, exist_ok=True)
    try:
        with (cache / 'collect.lock').open('a') as collection:
            flock(collection, LOCK_EX)
            prepare_archive(args, cache)
            run_tool('collect.py', '--workspace', cache)
            if not args.offline:
                flags = ['--retry'] if args.refresh else []
                run_tool('fetch-sources.py', '--workspace', cache, '--day', args.day, '--year', args.year, *flags)
                run_tool('collect.py', '--workspace', cache)
            with TemporaryDirectory(prefix='report-', dir=cache) as scratch:
                report = Path(scratch) / 'day'
                cumulative = Path(scratch) / 'cumulative'
                cumulative.mkdir()
                run_tool('report.py', '--workspace', cache, '--day', args.day, '--output', report)
                publish(args, cache, report, cumulative)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Collection failed: {error}\n')


if __name__ == '__main__':
    main()
