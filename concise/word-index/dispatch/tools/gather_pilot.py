"""Measurement-only patch to vary instruction-level parallelism. No production knob."""
from pathlib import Path
p=Path('hosts/gpu/src/native_artifact/program/thin')
a=p/'flow_join_batches.rs'
b=p/'flow_text_join.rs'
s=a.read_text()
assert s.count('LANES')==4
s=s.replace('const LANES: usize = 4;', '''fn gather_width() -> usize {
    match std::env::var("EXPERIMENTAL_BATCH_WIDTH").as_deref() {
        Ok("1") => 1,
        Ok("2") => 2,
        Ok("8") => 8,
        _ => 4,
    }
}''')
s=s.replace('        let frame = f.iterations[indexed.projection.iteration as usize];','        let lanes = gather_width();\n        let frame = f.iterations[indexed.projection.iteration as usize];').replace('LANES','lanes')
assert s.count('let lanes =')==1
a.write_text(s)
s=b.read_text()
assert s.count('let address = self.body.static_data(cells.clone(), 1)?;')==1
b.write_text(s.replace('let address = self.body.static_data(cells.clone(), 1)?;', '''let align = match std::env::var("EXPERIMENTAL_TABLE_ALIGN").as_deref() {
                    Ok("row") => 256,
                    Ok("page") => 4096,
                    _ => 1,
                };
                let address = self.body.static_data(cells.clone(), align)?;'''))
