"""Summarize collected source candidates by their explicit language tags."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from collect import flatten

ROOT = Path(__file__).resolve().parent
PART = re.compile(r'(?:\b|_)part[-_ ]*(1|2|one|two)(?:\b|_)', re.I)
BOTH = re.compile(r'\bboth parts\b|\bparts?\s*1\s*(?:&|and|/)\s*2\b', re.I)
PART_ONLY = re.compile(
    r'(?im)^\s*[*_# >-]*(?:part\s*[12]\s+only|only\s+part\s*[12])[*_:. \t]*$'
    r'|\bonly\s+(?:solved|completed|implemented)\s+part\s*[12]\b'
)


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        out = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        out.writeheader()
        out.writerows(rows)


def parts_indicated(post, body, sources):
    if not post['files']:
        return 'no source'
    names = [f['file'] for f in post['files']]
    content = '\n'.join(sources[n] for n in names if n in sources)
    evidence = '\n'.join((body, ' '.join(names), content))
    if PART_ONLY.search(body):
        return 'explicit one-part submission'
    parts = {1 if p.lower() in ('1', 'one') else 2 for p in PART.findall(evidence)}
    if BOTH.search(evidence) or len(parts) == 2:
        return 'both parts indicated'
    if parts:
        return f'only part {next(iter(parts))} indicated'
    return 'parts unlabeled'


def eligibility(post):
    if not post['top_level']:
        return 'reply'
    if len(post['languages']) > 1:
        return 'multiple languages'
    if not post['languages']:
        return 'no language'
    return 'single language'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--day', type=int, default=2)
    args = parser.parse_args()
    workspace = args.workspace
    inventory = json.loads((workspace / 'archive-inventory.json').read_text())
    archive = json.loads((workspace / 'archive-tree.json').read_text())
    metadata_path = workspace / 'archive-post.json'
    post_metadata = json.loads(metadata_path.read_text())['data'][0] if metadata_path.is_file() else {}
    title = re.search(rf'\bDay {args.day}:\s*([^\n]+)', post_metadata.get('selftext', ''))
    heading = f'Day {args.day} collection'
    if title:
        heading += ' · ' + title[1].strip().removesuffix('---').strip()
    body = {row['id']: row.get('body', '') for kind, row in flatten(archive['data']) if kind == 't1'}
    out = args.output or workspace / 'reports'
    out.mkdir(parents=True, exist_ok=True)
    comments, files, review = [], [], []
    by_language = defaultdict(list)
    asset_text = {}
    total_formats = Counter()
    for post in inventory['comments']:
        scope = eligibility(post)
        tag = post['languages'][0] if scope == 'single language' else ''
        for f in post['files']:
            path = workspace / 'sources' / f['file']
            data = path.read_bytes()
            assert len(data) == f['bytes'] and sha256(data).hexdigest() == f['sha256'], path
            if f['format'] == 'text':
                asset_text[f['file']] = data.decode('utf-8')
            total_formats[f['format']] += 1
            files.append(dict(f, comment_id=post['id'], author=post['author'], language=tag,
                              inclusion=scope, comment_url=post['permalink']))
        row = dict(
            id=post['id'], parent=post['parent'], author=post['author'], top_level=post['top_level'],
            permalink=post['permalink'], tags=' | '.join(post['language_tags']),
            language=tag, grouped_languages=' | '.join(post['languages']), inclusion=scope,
            source_state=post.get('source_state', 'collected_candidate' if post['files'] else 'no_source_detected'),
            files=len(post['files']), part_indication=parts_indicated(post, body[post['id']], asset_text),
        )
        comments.append(row)
        if scope == 'single language':
            by_language[tag].append(row)
            needs_review = [link for link in post['links']
                            if link.get('status') in {'pending', 'unresolved', 'decode_failure'}]
            context = dict(comment_id=post['id'], post_url=post['permalink'], language=tag,
                           author=post['author'], recovered_files=len(post['files']))
            for link in needs_review:
                issues = link.get('details') or [link.get('detail') or link['status']]
                review.append(dict(context, url=link['url'], issue='; '.join(issues)))
            if not post['files'] and not needs_review:
                review.append(dict(context, url='', issue='No source extracted from the archived post'))

    write_csv(out / 'source-review.csv',
              ['comment_id', 'post_url', 'author', 'language', 'recovered_files', 'url', 'issue'], review)
    write_csv(out / 'archived-comments.csv',
              ['id', 'parent', 'author', 'top_level', 'permalink', 'tags', 'language', 'grouped_languages',
               'inclusion', 'source_state', 'files', 'part_indication'], comments)
    write_csv(out / 'source-files.csv',
              ['comment_id', 'author', 'language', 'inclusion', 'comment_url', 'file', 'origin', 'url',
               'format', 'sha256', 'blob_sha', 'bytes', 'nonblank_loc', 'review'], files)
    table = []
    for language, posts in sorted(by_language.items(), key=lambda x: (-len(x[1]), x[0].casefold())):
        parts = Counter(row['part_indication'] for row in posts)
        table.append(dict(language=language, tagged_posts=len(posts),
                          posts_with_source=sum(row['files'] > 0 for row in posts),
                          source_files=sum(row['files'] for row in posts),
                          posts_labeling_both_parts=parts['both parts indicated'],
                          posts_labeling_one_part=sum(parts[key] for key in (
                              'explicit one-part submission', 'only part 1 indicated', 'only part 2 indicated')),
                          unresolved_or_inaccessible=parts['no source']))
    write_csv(out / 'language-counts.csv',
              ['language', 'tagged_posts', 'posts_with_source', 'source_files',
               'posts_labeling_both_parts', 'posts_labeling_one_part', 'unresolved_or_inaccessible'], table)

    literal = Counter(tag for p in inventory['comments'] if eligibility(p) == 'single language'
                      for tag in set(p['language_tags']))
    write_csv(out / 'literal-tag-counts.csv', ['tag_as_written', 'top_level_posts', 'grouped_languages'],
              [dict(tag_as_written=tag, top_level_posts=n,
                    grouped_languages=', '.join(inventory['language_aliases'][tag]))
               for tag, n in sorted(literal.items(), key=lambda x: (-x[1], x[0].casefold(), x[0]))])

    coverage = inventory['coverage']
    candidates = sum(row['source_files'] for row in table)
    source_posts = sum(row['posts_with_source'] for row in table)
    both = sum(row['posts_labeling_both_parts'] for row in table)
    one = sum(row['posts_labeling_one_part'] for row in table)
    unanswered = sum(row['unresolved_or_inaccessible'] for row in table)
    single = sum(row['tagged_posts'] for row in table)
    parent_count = coverage.get('archived_parent_count')
    archive_count = coverage['archived_comments']
    latest_metadata = ''
    if parent_count is not None:
        latest_metadata = f' The archived thread metadata lists **{parent_count} comments**.'
        if parent_count != archive_count:
            latest_metadata += f' The two archive totals differ by **{abs(parent_count - archive_count)}**.'
    latest = datetime.fromtimestamp(coverage['latest_archived_created_utc'], ZoneInfo('America/New_York'))
    latest_label = latest.strftime('%B %-d, %Y')
    text = f"""# {heading}

The archive contains **{archive_count} comments**, including **{coverage['top_level']} top-level posts** and **{coverage['replies']} replies**. The newest archived comment was posted on {latest_label} Eastern time.{latest_metadata} [Day {args.day} megathread]({inventory['thread']}) · [Arctic Shift archive]({inventory['archive']})

## Language counts

**{single}** top-level posts identify one grouped language. They cover **{len(table)}** languages. The count excludes **{coverage['multiple_language_top_level']}** posts with tags naming multiple languages and **{coverage['top_level']-coverage['language_classified_top_level']}** posts without a usable language tag. Case, version, and tooling variants share a language label. Excel includes Google Sheets and LibreOffice Calc. [Static chart](language-frequency.png) · [Grouped counts](language-counts.csv) · [Original tags](literal-tag-counts.csv)

| Language | Tagged posts | Posts with source | Files and snippets |
| --- | ---: | ---: | ---: |
"""
    for row in table:
        text += (f"| {row['language']} | {row['tagged_posts']} | "
                 f"{row['posts_with_source']} | {row['source_files']} |\n")

    text += f"""
## Source coverage

Source candidates were recovered for **{source_posts}/{single}** eligible posts, yielding **{candidates} files and snippets** in that group. **{unanswered}** eligible posts have no recovered source yet. Across the full archive, the cache contains **{len(files)} files and snippets**, including source recovered from replies.

**{both}** eligible posts have labels or declarations for both parts. **{one}** have one part indicated. Each post's part indications and source status appear in the comment ledger. A later validation pass can determine which candidates produce both answers. Each text file has its own nonblank line count. Structured source and binary projects have no line count.

[Comment and exclusion ledger](archived-comments.csv) · [Source file manifest](source-files.csv) · [Sources needing review](source-review.csv) · [Archive inventory](archive-inventory.json)
"""
    (out / 'README.md').write_text(text)
    (out / 'archive-inventory.json').write_bytes((workspace / 'archive-inventory.json').read_bytes())

    assert single == coverage['single_language_top_level']
    assert len(comments) == coverage['archived_comments']
    assert len(files) == coverage['source_files']
    assert source_posts + unanswered == single
    print('Eligible posts', single, 'languages', len(table), 'eligible with source', source_posts)
    print('Files and snippets', len(files), 'eligible files', candidates, 'formats', dict(total_formats))
    print('Part indicators', both, one, 'unresolved', unanswered)


if __name__ == '__main__':
    main()
