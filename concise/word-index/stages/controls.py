"""Run independent signal cases against the actual public release commands."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'reader'))
from signal_tests import examples, reference, digest, identify


def check(root, arms):
    inputs = list(examples())
    if len(inputs) != 200 or len(arms) != 2:
        raise ValueError('incomplete experiment')
    for name in ['peaks', 'literal']:
        for arm in arms:
            path = root / (name + '-' + arm)
            key = identify(path)
            if key['reader'] != '_mech_thin_stdin_' + ('text' if name == 'literal' else 'bytes'):
                raise ValueError('unexpected reader')
            accepted = 0
            results = hashlib.sha256()
            for data in inputs:
                p = subprocess.run([path], input=data, capture_output=True, timeout=10)
                if (p.returncode, p.stdout, p.stderr) != reference(data, name=='literal'):
                    raise ValueError((name, arm, digest(data), p.returncode))
                results.update(bytes.fromhex(digest(data) + digest(p.stdout) + digest(p.stderr)))
                results.update(bytes([p.returncode]))
                accepted += p.returncode == 0
            if digest(path.read_bytes()) != key['exe']:
                raise ValueError('changed image')
            print(json.dumps(dict(command=path.name, checks=len(inputs), accepted=accepted,
                                  rejected=len(inputs)-accepted, checks_sha256=results.hexdigest(), **key)))


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve(), sys.argv[2:])
