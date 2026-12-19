"""Exercise the actual compiler sources and module-owned data in one process."""
from pathlib import Path
import sys
from index_variants import make

def main(index):
    make(index / "release.rs",["before","pairs8"],Path("release.rs"))
    src = Path("release.rs").read_text()
    start = src.index("    static OFFSETS:")
    end = src.index('    #[path=',start)
    src = src[:start]+src[end:]
    src = src.replace("pairs8", "project")
    src = src.replace('($mod:ident, $builder:expr)', '($mod:ident, $builder:expr $(, $layout:expr)?)')
    src = src.replace('$mod::distinct(&mut b, idx, unique);', '$mod::distinct(&mut b, idx, unique $(, $layout)?);')
    src = src.replace('"project" => emit!(project, project::build(&mut b, keys, nk)),','''"project" => {
                let mut data = cranelift_module::DataDescription::new();
                data.set_align(8);
                data.define(project::projection_table().into_boxed_slice());
                let sym = module.declare_anonymous_data(false, false).unwrap();
                module.define_data(sym, &data).unwrap();
                let global = module.declare_data_in_func(sym, b.func);
                let table = b.ins().global_value(types::I64, global);
                emit!(project, project::build(&mut b, keys, nk), table)
            },''')
    assert "projection_table" in src
    Path("release.rs").write_text(src)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
