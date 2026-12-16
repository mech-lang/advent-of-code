"""Run the parser suite with the precise thin-host text iterator and memchr."""
from pathlib import Path
import subprocess,sys,tempfile
checkout=Path(sys.argv[1]).resolve()
folder=checkout/'src/cli/commands/templates'
template=(folder/'thin_text.rs.in').read_text()
lines=template[template.index('#[derive(Clone, Copy)]\npub(super) struct Lines'):template.index('/// The generated call supplies')]
suite=(checkout/'tests/thin_decimal_lines.rs').read_text()
suite=suite[:suite.index('// Standalone')]+'mod text {\n'+lines+'\n}\n'+suite[suite.index('#[path = '):]
suite=suite.replace('../src/cli/commands/templates/',str(folder)+'/')
suite+=r"""
#[test]
fn unicode_lines() {
    let chars = ['\n','\r','a','0','🍄','\u{2028}'];
    for mut v in 0..6usize.pow(7) {
        let mut data=String::new();
        for _ in 0..7 { data.push(chars[v%6]);v/=6; }
        assert!(text::lines(&data).eq(data.lines()));
    }
}
"""
with tempfile.TemporaryDirectory() as folder:
    src=Path(folder)/'check.rs';dst=src.with_suffix('')
    src.write_text(suite)
    memchr=next((checkout/'target/release/deps').glob('libmemchr-*.rlib'))
    subprocess.run(['rustc','-O','--test','--edition=2024','--extern','memchr='+str(memchr),src,'-o',dst],check=True)
    subprocess.run([dst,'--test-threads=1'],check=True)
