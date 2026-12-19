"""Compile both lookup paths from the actual host source into a single check."""
import subprocess, sys
from pathlib import Path
source=Path(sys.argv[1]).read_text()
fragment=source[source.index('type AsciiWords = '):source.index('/// The generated entry supplies the literal map')]
fragment+=source[source.index('#[cfg(all(target_arch',source.index('// Translate a one-byte ASCII prefix')):source.index('/// Publish a byte backing store')]
base=Path(__file__).with_name('probe.rs').read_text()
Path('translate.rs').write_text(base+fragment)
subprocess.run(['rustc','--edition=2024','-C','opt-level=2','-C','overflow-checks=on','translate.rs','-o','translate'],check=True)
