import sys,subprocess,shutil
from pathlib import Path
root=Path('stores')
for mask in (0,2,3,7):
    arm='base' if mask==0 else 'm'+str(mask)
    folder=root/arm;folder.mkdir(parents=True)
    subprocess.run(['/usr/bin/cc','-c','-O3','-std=c11','-mmacosx-version-min=11.0.0','-fvisibility=hidden','-ffreestanding','-fno-builtin',f'-DMASK={mask}','stores.c','-o',folder/'stores.o'],check=True)
    for path in sorted(Path('dispatch/links/base').glob('*-short')):
        wd=folder/path.name
        shutil.copytree(path,wd)
        flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout','host.o','app/program.o']
        if mask: flags+=['../stores.o']
        subprocess.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin'},check=True,cwd=wd,stderr=subprocess.PIPE)
        if mask==0: assert (wd/'linked').read_bytes()==(wd/'solver').read_bytes()
        (wd/'linked').replace(wd/'solver')
        (wd/'solver').chmod(0o555)
        print(arm,path.name,subprocess.check_output(['nm','-u',wd/'solver'],text=True).split())
