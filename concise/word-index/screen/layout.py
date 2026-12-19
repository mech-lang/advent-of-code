from pathlib import Path
import sys,shutil,subprocess
root=Path('layout')
nm=['base','stores','noarena','compact','both','compact-size']
for arm in nm:
    path=Path('dispatch/links')/('system' if arm in ('noarena','both') else 'base')
    for src in sorted(path.glob('*-short')):
        wd=root/arm/src.name
        shutil.copytree(src,wd)
        if arm=='compact-size':
            (wd/'host.o').write_bytes((Path('../sizing/links/s')/src.name/'host.o').read_bytes())
        flags=['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-Wl,-sectcreate,__TEXT,__mech_layout,layout','host.o','app/program.o']
        if arm in ('both','stores','compact','compact-size'):flags+=['../../../stores/m7/stores.o']
        if arm in ('both','compact','compact-size'):
            (wd/'order').write_text('_main\n_mech_standalone_entry\n_mech_thin_stdin_text\n_mech_thin_stdin_text_with_capacity\n_mech_thin_stdin_bytes\n_mech_thin_data\n_mech_thin_len\n_mech_thin_data_mut\n_mech_thin_zeroed\n_bzero\n_memset\n_memcpy\n')
            flags+=['-Wl,-order_file,order']
        subprocess.run(flags+['-o','linked'],env={'PATH':'/usr/bin:/bin'},check=True,cwd=wd,stderr=subprocess.PIPE)
        if arm in ('base','noarena'): assert (wd/'linked').read_bytes()==(wd/'solver').read_bytes()
        (wd/'linked').replace(wd/'solver')
        (wd/'solver').chmod(0o555)
