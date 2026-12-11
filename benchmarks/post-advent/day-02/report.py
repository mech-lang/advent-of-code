"""Summarize collected source candidates by their explicit language tags."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

from collect import flatten

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from submission_reviews import load_reviews, part_label, reviewed_submissions, write_submissions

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
    parser.add_argument('--reuse-part-labels', type=Path,
                        help='Use a historical comment ledger if the original files are unavailable')
    args = parser.parse_args()
    workspace = args.workspace
    previous_labels = {}
    if args.reuse_part_labels:
        with args.reuse_part_labels.open(newline='', encoding='utf-8') as stream:
            previous_labels = {row['id']: row['part_indication'] for row in csv.DictReader(stream)}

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
    reviews = load_reviews()
    submissions = list(reviewed_submissions(inventory['comments'], reviews))
    by_post = defaultdict(list)
    roles = {}
    for submission in submissions:
        post_id = submission['post']['id']
        by_post[post_id].append(submission)
        for file in submission['files']:
            roles[file['file']] = (post_id, submission['language'])

    comments, files, review = [], [], []
    asset_text = {}
    comment_parts = {}
    total_formats = Counter()
    for post in inventory['comments']:
        scope = eligibility(post)
        grouped = by_post[post['id']]
        counted = [g['language'] for g in grouped]
        if scope == 'multiple languages':
            if grouped:
                scope = 'separate implementations'
            elif post['id'] in reviews.get('multiple_languages', {}):
                scope = 'excluded after review'
        for f in post['files']:
            path = workspace / 'sources' / f['file']
            if path.is_file() or not args.reuse_part_labels:
                data = path.read_bytes()
                assert len(data) == f['bytes'] and sha256(data).hexdigest() == f['sha256'], path
                if f['format'] == 'text':
                    asset_text[f['file']] = data.decode('utf-8')
            total_formats[f['format']] += 1
            submission_id, language = roles.get(f['file'], ('', ''))
            files.append(dict(f, comment_id=post['id'], author=post['author'], language=language,
                              inclusion=scope, comment_url=post['permalink'], submission_id=submission_id))
        base = previous_labels.get(post['id'])
        if base is None:
            base = parts_indicated(post, body.get(post['id'], ''), asset_text)
        comment_parts[post['id']] = base
        comments.append(dict(
            id=post['id'], parent=post['parent'], author=post['author'], top_level=post['top_level'],
            permalink=post['permalink'], tags=' | '.join(post['language_tags']),
            language=counted[0] if len(counted) == 1 else '', grouped_languages=' | '.join(post['languages']),
            counted_languages=' | '.join(counted), inclusion=scope,
            source_state=post.get('source_state', 'collected_candidate' if post['files'] else 'no_source_detected'),
            files=len(post['files']), part_indication=base,
        ))
        if not grouped:
            continue
        needs_review = [link for link in post['links']
                        if link.get('status') in {'pending', 'unresolved', 'decode_failure'}]
        recovered = {f['file'] for g in grouped for f in g['files']}
        context = dict(comment_id=post['id'], post_url=post['permalink'], language=' | '.join(counted),
                       author=post['author'], recovered_files=len(recovered))
        for link in needs_review:
            issues = link.get('details') or [link.get('detail') or link['status']]
            review.append(dict(context, url=link['url'], issue='; '.join(issues)))
        for submission in grouped:
            if not submission['files'] and (len(grouped) > 1 or not needs_review):
                review.append(dict(context, language=submission['language'], recovered_files=0,
                                   url='', issue='No source extracted from the archived post'))

    by_language = defaultdict(list)
    for submission in submissions:
        post = submission['post']
        parts = submission['parts']
        if not submission['files']:
            label = 'no source'
        elif parts is not None:
            label = part_label(parts)
        elif len(post['languages']) == 1:
            label = comment_parts[post['id']]
        else:
            label = 'parts unlabeled'
        submission['part_indication'] = label
        by_language[submission['language']].append(submission)
    write_submissions(out / 'submission-ledger.csv', submissions)

    write_csv(out / 'source-review.csv',
              ['comment_id', 'post_url', 'author', 'language', 'recovered_files', 'url', 'issue'], review)
    write_csv(out / 'archived-comments.csv',
              ['id', 'parent', 'author', 'top_level', 'permalink', 'tags', 'language', 'grouped_languages',
               'counted_languages', 'inclusion', 'source_state', 'files', 'part_indication'], comments)
    write_csv(out / 'source-files.csv',
              ['comment_id', 'author', 'language', 'inclusion', 'comment_url', 'file', 'origin', 'url',
               'format', 'sha256', 'blob_sha', 'bytes', 'nonblank_loc', 'review', 'submission_id'], files)
    table = []
    for language, posts in sorted(by_language.items(), key=lambda x: (-len(x[1]), x[0].casefold())):
        parts = Counter(row['part_indication'] for row in posts)
        table.append(dict(language=language, tagged_posts=len(posts),
                          posts_with_source=sum(bool(row['files']) for row in posts),
                          source_files=sum(len(row['files']) for row in posts),
                          posts_labeling_both_parts=parts['both parts indicated'],
                          posts_labeling_one_part=sum(parts[key] for key in (
                              'explicit one-part submission', 'only part 1 indicated', 'only part 2 indicated')),
                          unresolved_or_inaccessible=parts['no source']))
    write_csv(out / 'language-counts.csv',
              ['language', 'tagged_posts', 'posts_with_source', 'source_files',
               'posts_labeling_both_parts', 'posts_labeling_one_part', 'unresolved_or_inaccessible'], table)

    literal = Counter(tag for p in inventory['comments'] if by_post[p['id']]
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
    submission_count = sum(row['tagged_posts'] for row in table)
    counted_posts = {g['post']['id'] for g in submissions}
    omitted = coverage['language_classified_top_level'] - len(counted_posts)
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

**{len(counted_posts)}** top-level posts contributed **{submission_count}** tagged submissions across **{len(table)}** languages. Separate implementations in different languages each contribute a count. The ledger records **{omitted}** tagged posts excluded after review or awaiting review and **{coverage['top_level']-coverage['language_classified_top_level']}** posts without a usable language tag. Case, version, and tooling variants share a language label. Excel includes Google Sheets and LibreOffice Calc. [Static chart](language-frequency.png) · [Grouped counts](language-counts.csv) · [Original tags](literal-tag-counts.csv)

| Language | Tagged submissions | Submissions with source | Files and snippets |
| --- | ---: | ---: | ---: |
"""
    for row in table:
        text += (f"| {row['language']} | {row['tagged_posts']} | "
                 f"{row['posts_with_source']} | {row['source_files']} |\n")

    text += f"""
## Source coverage

Source candidates were recovered for **{source_posts}/{submission_count}** submissions, yielding **{candidates} files and snippets**. **{unanswered}** submissions have no recovered source yet. The archive contains **{len(files)} files and snippets**, including files in replies. The submission ledger associates a reviewed author reply with the original submission when it supplies source for a missing part.

**{both}** submissions have source with both parts indicated. **{one}** have one part indicated. A later validation pass can determine which candidates produce both answers. Each text file has its own nonblank line count. Structured source and binary projects have no line count.

[Submission ledger](submission-ledger.csv) · [Comment and exclusion ledger](archived-comments.csv) · [Source file manifest](source-files.csv) · [Sources needing review](source-review.csv) · [Archive inventory](archive-inventory.json)
"""
    (out / 'README.md').write_text(text)
    (out / 'archive-inventory.json').write_bytes((workspace / 'archive-inventory.json').read_bytes())

    assert submission_count == len(submissions)
    assert len(comments) == coverage['archived_comments']
    assert len(files) == coverage['source_files']
    assert source_posts + unanswered == submission_count
    print('Counted submissions', submission_count, 'languages', len(table), 'eligible with source', source_posts)
    print('Files and snippets', len(files), 'eligible files', candidates, 'formats', dict(total_formats))
    print('Part indicators', both, one, 'unresolved', unanswered)


if __name__ == '__main__':
    main()
