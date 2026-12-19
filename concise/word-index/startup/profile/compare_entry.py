"""Unscored. Instrumented main entry alone, retaining the actual answers."""
import csv,sys,random,hashlib
from pathlib import Path
from markers import trace
def sha(data):
    return hashlib.sha256(data).hexdigest()
root=Path(sys.argv[1])
arms=sys.argv[2:]
data=(root/'input').read_bytes()
answer=(root/'answer').read_bytes()
images={arm:sha((root/('trace-'+arm)/'traced').read_bytes()) for arm in arms}
rng=random.Random(562111)
table=csv.writer(sys.stdout,lineterminator='\n')
table.writerow("round slot arm image input answer birth spawn enter main after total user_ticks system_ticks pageins instructions cycles".split())
for r in range(-4,512,2):
    rng.shuffle(arms)
    for j in range(2):
        for slot,arm in enumerate(reversed(arms) if j else arms):
            v=trace(root/('trace-'+arm),'quiet',data,answer)
            table.writerow([r+j,slot,arm,images[arm],sha(data),sha(answer),*v[:2],*v[7:11],*v[13:]])
assert all(sha((root/('trace-'+arm)/'traced').read_bytes())==images[arm] for arm in arms)
