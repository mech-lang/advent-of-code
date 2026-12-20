"""Size and code generation evidence from the linked hosts."""
import csv, re, subprocess, sys
from pathlib import Path
from paired import read, pt, require

def collect(folder):
    images=read(folder/'images.json')
    rows=csv.writer(sys.stdout,lineterminator='\n')
    rows.writerow('day build bytes text_segment_bytes text_code_bytes'.split())
    for key in images['before']:
        for role in ['before','after']:
            path=folder/role/key/'solver'
            require(pt.file_digest(path)==images[role][key]['exe'],'changed image')
            data=subprocess.check_output(['size','-m',path],text=True)
            rows.writerow([int(key[:2]),role,path.stat().st_size,
                           re.search(r'Segment __TEXT: (\d+)',data)[1],
                           re.search(r'Section __text: (\d+)',data)[1]])

if __name__=='__main__':collect(Path(sys.argv[1]))
