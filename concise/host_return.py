"""Verify a complete Day 8 return against a reviewer-held receipt and record one acceptance."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
import contextlib
import io
import re
import shutil
import stat

from host_report import report
from host_study import pt

FILES = frozenset(('worker.json', 'variants.json', 'run_id', 'preflight.ndjson', 'samples.ndjson',
                   'comparisons.csv', 'controls.csv', 'effects.csv', 'contrasts.csv', 'visits.csv', 'seal'))
MIB = 1 << 20


def unpack(path, root, expected):
    # Hash a private copy before reading its directory. Open only the eleven
    # named data streams. Returned files are never imported or executed.
    digest = sha256()
    copy = root/'return.zip'
    with path.open('rb') as src, copy.open('xb') as dst:
        for chunk in iter(lambda: src.read(MIB), b''):
            pt.require(dst.tell()+len(chunk) <= 512*MIB, 'oversize return')
            digest.update(chunk)
            dst.write(chunk)
    pt.require(digest.hexdigest() == expected, 'ZIP digest mismatch')
    with ZipFile(copy) as archive:
        files = archive.infolist()
        pt.require(len(files)==len(FILES) and {f.orig_filename for f in files}==FILES,
                   'incomplete, duplicate or unexpected file')
        for f in files:
            limit = 384*MIB if f.filename=='samples.ndjson' else 4*MIB
            pt.require(f.orig_filename==f.filename and not f.is_dir()
                       and stat.S_IFMT(f.external_attr >> 16) in (0, stat.S_IFREG)
                       and 0 < f.file_size <= limit and not f.flag_bits & 1
                       and f.compress_type in (ZIP_STORED, ZIP_DEFLATED), 'invalid evidence member')
            dest = root/f.filename
            with archive.open(f) as src, dest.open('xb') as dst:
                shutil.copyfileobj(src, dst)
            pt.require(dest.stat().st_size==f.file_size, 'truncated evidence')


def verify(path, ledger, challenge, worker_pin, zip_sha256, seal):
    pt.require(re.fullmatch('[0-9a-f]{32}', challenge), 'independent challenge required')
    for value in (worker_pin, zip_sha256, seal):
        pt.require(re.fullmatch('[0-9a-f]{64}', value), 'receipt must use SHA-256')
    ledger.mkdir(parents=True, mode=0o700, exist_ok=True)
    used = ledger/(challenge+'.json')
    pt.require(not used.exists(), 'challenge already accepted')
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        unpack(path, root, zip_sha256)
        pt.require((root/'run_id').read_bytes()==(challenge+'\n').encode(), 'different challenge')
        pt.require((root/'seal').read_bytes()==(seal+'\n').encode(), 'different exported seal')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            actual, _ = report(root, worker_pin, challenge)
        pt.require(actual==seal, 'recomputed seal differs from receipt')
    # Exclusive creation also rejects two simultaneous attempts in the same ledger.
    receipt = dict(challenge=challenge, worker=worker_pin, zip=zip_sha256, seal=seal)
    with used.open('xb') as file:
        file.write(pt.canonical(receipt)+b'\n')
    print(output.getvalue(), end='')
    print('Accepted return', used)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--ledger', type=Path, required=True)
    for name in ('challenge', 'worker-pin', 'zip-sha256', 'seal'):
        parser.add_argument('--'+name, required=True)
    verify(**vars(parser.parse_args()))
