"""Associate tagged implementations and their source-bearing author replies."""
import csv
import json
from pathlib import Path

REVIEW_FILE = Path(__file__).resolve().with_name('submission-reviews.json')
SUBMISSION_FIELDS = [
    'comment_id', 'post_url', 'author', 'language', 'source_files',
    'files', 'followup_comments', 'part_indication', 'review',
]


def load_reviews():
    return json.loads(REVIEW_FILE.read_text()) if REVIEW_FILE.is_file() else {}


def belongs_to_submission(reply, original, comments):
    if not original['author'] or original['author'] in {'[deleted]', '[removed]'}:
        return False
    if reply['author'] != original['author']:
        return False
    visited = set()
    parent = reply['parent']
    while parent and parent.startswith('t1_') and parent not in visited:
        visited.add(parent)
        ancestor = comments.get(parent[3:])
        if ancestor is None:
            return False
        if ancestor['top_level']:
            return ancestor['id'] == original['id']
        parent = ancestor['parent']
    return False


def reviewed_submissions(comments, reviews):
    posts = {post['id']: post for post in comments}
    multiple = reviews.get('multiple_languages', {})
    followups = reviews.get('author_replies', {})
    for post in comments:
        if not post['top_level'] or not post['languages']:
            continue
        decision = multiple.get(post['id'], {})
        implementations = decision.get('implementations', {})
        if len(post['languages']) == 1:
            implementations = {post['languages'][0]: {}}
        for language, implementation in implementations.items():
            if language not in post['languages']:
                continue
            files = post['files']
            if 'files' in implementation:
                names = set(implementation['files'])
                files = [f for f in files if f['file'] in names]
            followup = followups.get(post['id'], {}).get(language, {})
            replies = []
            for reply_id in followup.get('comments', []):
                reply = posts.get(reply_id)
                if reply and reply['files'] and belongs_to_submission(reply, post, posts):
                    replies.append(reply)
            artifacts = {f['sha256']: f for f in files}
            for reply in replies:
                for file in reply['files']:
                    artifacts.setdefault(file['sha256'], file)
            parts = followup.get('parts') if replies and 'parts' in followup else implementation.get('parts')
            notes = [n for n in (decision.get('note'), followup.get('note') if replies else None) if n]
            yield dict(post=post, language=language, files=list(artifacts.values()),
                       replies=[r['id'] for r in replies], parts=parts, review=' '.join(notes))


def part_label(parts):
    if len(parts) == 2:
        return 'both parts indicated'
    if parts:
        return f'only part {parts[0]} indicated'
    return 'parts unlabeled'


def write_submissions(path, groups):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=SUBMISSION_FIELDS)
        writer.writeheader()
        for group in groups:
            post = group['post']
            parts = group.get('part_indication')
            if not group['files']:
                parts = 'no source'
            elif parts is None and group['parts'] is not None:
                parts = part_label(group['parts'])
            writer.writerow(dict(comment_id=post['id'], post_url=post['permalink'], author=post['author'],
                                 language=group['language'], source_files=len(group['files']),
                                 files=' | '.join(f['file'] for f in group['files']),
                                 followup_comments=' | '.join(group['replies']),
                                 part_indication=parts or ('parts unlabeled' if group['files'] else 'no source'),
                                 review=group['review']))
