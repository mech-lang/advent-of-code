"""Instrument the actual generic index functions, with no changes to measured binaries."""
from pathlib import Path
import sys,subprocess
src=Path(__file__).with_name('map_probe.rs').read_text()
for revision,file in zip(('before','after'),sys.argv[1:],strict=True):
    s=Path(file).read_text()
    def section(start,end):return s[s.index(start):s.index(end,s.index(start))]
    txt=section('fn coordinate_bounds','fn append_dense_coordinate_slots')+section('const COORDINATE_WORD_HEADER','#[unsafe(no_mangle)]')+section('fn coordinate_word_offset','#[unsafe(no_mangle)]')
    txt=txt.replace('fn store_coordinate_words','pub fn store_coordinate_words').replace('fn coordinate_word_offset','pub fn coordinate_word_offset')
    src+='\nmod '+revision+' {\n'+txt+'\n}\n'
Path('map_probe.rs').write_text(src)
subprocess.run(['rustc','-C','opt-level=2','--edition=2024','-C','overflow-checks=on','map_probe.rs','-o','map_probe'],check=True)
