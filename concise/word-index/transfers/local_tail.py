from pathlib import Path
p=Path('src/cli/commands/templates/thin_process.rs.in')
s=p.read_text()
before='_memcpy:\n    cmp x2, #4, lsl #12'
assert s.count(before)==1
s=s.replace(before,'''_memcpy:
    // A sub-word transfer needs only the halfword and byte tail. Even
    // a zero-length copy with an inaccessible pointer must touch nothing.
    mov x3, x0
    cmp x2, #4
    b.lo 6f
    cmp x2, #4, lsl #12''')
assert s.count('windows.\n    mov x3, x0\n    cmp x2, #128')==1
s=s.replace('windows.\n    mov x3, x0\n    cmp x2, #128','windows.\n    cmp x2, #128')
p.write_text(s)
