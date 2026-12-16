"""Negative controls on copies. Check the raw record, manifest and case bindings."""
import json
from pathlib import Path
import shutil
import tempfile
import sys
import subprocess

base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'replay'))
import protocol as pt


def reject(f,description):
    try: f()
    except ValueError:
        print('rejected',description)
        return
    raise RuntimeError('accepted '+description)


def main():
    plan=json.loads((base/'replay/plan.json').read_bytes())
    pin=(base/'replay/pin').read_text().strip()
    pt.require(pt.seal(plan)==pin,'pin')
    data=(base/'replay/samples.ndjson').read_bytes()
    line,rest=data.split(b'\n',1)
    row=json.loads(line)
    changed=pt.record(pin,row[0],row[1],row[2]+1,row[3])
    wrong=pt.record(pin,row[0],row[1],row[2], '0'*64)
    reject(lambda:pt.verify_samples(plan, [wrong, *[json.loads(x) for x in rest.splitlines()]],pin),'wrong output digest')
    reject(lambda:pt.verify_samples(plan, [],pin),'no samples')
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/'copy'
        shutil.copytree(base,root,copy_function=shutil.copyfile)
        p=root/'replay/samples.ndjson'
        p.write_bytes(json.dumps(changed).encode()+b'\n'+rest)
        r=subprocess.run([sys.executable,'-B','-I',root/'verify.py'],capture_output=True)
        pt.require(r.returncode!=0 and b'changed file replay/samples.ndjson' in r.stderr,'edited warmup')
        print('rejected rehashed warmup')
    # Corrupt actual stdout. The strict validator receives the entire byte stream.
    expected=b'57\n43\n'
    for bad in (b'-57\n43\n',b'43\n57\n',expected+b'1\n2\n',b'57\n',b''):
        reject(lambda:pt.validate(bad,b'',0,expected),repr(bad))
    swapped=plan['cases']['p01']['exe']
    plan['cases']['s01']['exe']=swapped
    reject(lambda:pt.verify_samples(plan, map(json.loads,data.splitlines()),pin),'peer substituted for Mech')
if __name__=='__main__':main()
