"""Write study metadata without embedding submissions or raw diagnostics."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit

PAYLOAD_KEYS = {'c', 'code', 'content', 'contents', 'data', 'paste', 'payload', 'source', 'src', 'text'}
PRIVATE_FIELDS = {'body', 'code', 'content', 'content_b64', 'raw_source', 'source_text'}
DIAGNOSTIC_FIELDS = {'detail', 'details', 'error', 'issue', 'reason', 'status_reason', 'stderr', 'stdout', 'validation'}
HTTP_LINK = re.compile(r"""https?://[^\s<>"']+""")


def embeds_source(value):
    if not value.startswith(('https://', 'http://')):
        return False
    try:
        url = urlsplit(value)
    except ValueError:
        return True
    if url.username or url.password:
        return True
    if url.fragment and url.hostname in {'topaz.github.io', 'morpholon.github.io', 'uiua.org', 'www.uiua.org'}:
        return True
    if len(url.fragment) > 48:
        return True
    if any(k.casefold() in PAYLOAD_KEYS or len(v) > 96
           for k, v in parse_qsl(url.query)):
        return True
    return any(re.fullmatch(r'[a-zA-Z0-9_%+~=.-]{97,}', part) for part in url.path.split('/'))


def public_link(value, permalink):
    fallback = permalink or 'See the original submission'
    return HTTP_LINK.sub(lambda match: fallback if embeds_source(match[0]) else match[0], value)


def public_diagnostic(value):
    if isinstance(value, dict):
        return {key: public_diagnostic(text) for key, text in value.items()}
    if isinstance(value, list):
        return [public_diagnostic(text) for text in value]
    if not isinstance(value, str) or not value:
        return value
    if value in {'pass', 'fail', 'failed', 'verified', 'timeout'}:
        return value
    status = re.search(r'\bHTTP(?: Error)?\s+([1-5]\d\d)\b', value)
    if status:
        return f'HTTP {status[1]}'
    lowered = value.casefold()
    for clue, label in (
        ('no extractable code', 'No extractable source blocks'),
        ('no extractable source blocks', 'No extractable source blocks'),
        ('no source extracted', 'No source extracted from the archived post'),
        ('timeout', 'Timed out'),
        ('timed out', 'Timed out'),
        ('syntaxerror', 'Syntax error'),
        ('syntax error', 'Syntax error'),
    ):
        if clue in lowered:
            return label
    return 'Diagnostic details kept in the local cache'


def comment_permalink(row, previous):
    candidates = (row.get(name) for name in ('comment_url', 'post_url', 'permalink', 'comment'))
    return next((v for v in candidates if isinstance(v, str) and not embeds_source(v) and
                 re.fullmatch(r'https://(?:www\.|old\.)?reddit\.com/r/adventofcode/comments/[0-9a-z_/-]+/?', v, re.I)),
                previous)


def public_record(data, permalink='', field=''):
    if field in DIAGNOSTIC_FIELDS:
        return public_diagnostic(data)
    if isinstance(data, dict):
        permalink = comment_permalink(data, permalink)
        return {key: public_record(value, permalink, key)
                for key, value in data.items() if key not in PRIVATE_FIELDS}
    if isinstance(data, list):
        return [public_record(value, permalink, field) for value in data]
    if isinstance(data, str):
        return public_link(data, permalink)
    return data


def public_bytes(path):
    before = path.read_bytes()
    if path.suffix == '.json':
        data = json.loads(before)
        clean = public_record(data)
        return before if clean == data else (json.dumps(clean, ensure_ascii=False, indent=2)+'\n').encode()
    if path.suffix == '.csv':
        reader = csv.DictReader(StringIO(before.decode()))
        columns = reader.fieldnames
        if not columns:
            return before
        fields = [key for key in columns if key not in PRIVATE_FIELDS]
        rows = list(reader)
        clean = [public_record(row) for row in rows]
        if columns == fields and clean == rows:
            return before
        output = StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(clean)
        return output.getvalue().encode()
    return before


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='+', type=Path, help='JSON or CSV files intended for publication')
    paths = parser.parse_args().paths
    for path in paths:
        cleaned = public_bytes(path)
        if path.read_bytes() != cleaned:
            path.write_bytes(cleaned)
            print(path)


if __name__ == '__main__':
    main()
