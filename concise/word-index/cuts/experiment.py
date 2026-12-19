"""Emit a diagnostic-only patch to compare where speculative checks retire."""
import sys,difflib
from pathlib import Path
name='hosts/gpu/src/native_artifact/program/thin/flow_join_batches.rs'
old=(Path(sys.argv[1])/name).read_text()
s=old
def insert(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)

insert('        for (cursor, mut fields) in states {','''        let placement = std::env::var("MECH_EXPERIMENT_CHECK").unwrap_or_default();
        for (lane, (cursor, mut fields)) in states.into_iter().enumerate() {''')
insert('                        failed = f.body.b.ins().bor(failed, error);','''                        if placement == "select" {
                            let next = f.body.b.create_block();
                            f.body.b.ins().brif(error, resume, &[], next, &[]);
                            f.body.b.switch_to_block(next);
                        } else {
                            failed = f.body.b.ins().bor(failed, error);
                        }''')
insert('            indices.push(held);','''            indices.push(held);
            if placement == "lane" || (placement == "pair" && lane % 2 == 1) {
                let next = f.body.b.create_block();
                f.body.b.ins().brif(failed, resume, &[], next, &[]);
                f.body.b.switch_to_block(next);
                failed = f.body.b.ins().iconst(types::I8, 0);
            }
            if placement == "split" || (placement == "halves" && lane % 2 == 1) {
                let next = f.body.b.create_block();
                f.body.b.ins().jump(next, &[]);
                f.body.b.switch_to_block(next);
            }''')
print(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'a/'+name,'b/'+name)),end='')
