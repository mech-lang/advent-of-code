from pathlib import Path
from subprocess import run
import sys,shutil,re
name = sys.argv[1]
p = Path(name+'-probe')
g = Path(name+'.project').resolve()
(p/'src').mkdir(exist_ok=True,parents=True)
src=(g/'src/main.rs').read_text()
direct='if true {\n        println!("cargo:rustc-cfg=mech_thin_direct_line");' in (g/'build.rs').read_text()
shutil.copy(g/'Cargo.toml',p/'Cargo.toml')
shutil.copy(g/'Cargo.lock',p/'Cargo.lock')
(p/'build.rs').write_text('''fn main() {
    println!("cargo:rustc-cfg=mech_thin_jit");
    println!("cargo:rustc-link-arg='''+str(g/'program.o')+'''");
    println!("cargo:rerun-if-changed='''+str(g/'program.o')+'''");
}''')
(p/'src/main.rs').write_text('''extern crate alloc;
#[path="'''+str(g/'src/main.rs')+'''"] mod host;
unsafe extern "C" { fn mech_standalone_entry(context: *mut core::ffi::c_void) -> i32; }
'''+ '\n'.join(re.findall(r'^const (?:VALUE_SLOTS|OUTPUT_LINES|INLINE_TEXT_SLOTS): .*;',src,re.M)) + r'''
fn solve(input:&str)->String {
   let result=host::evaluate_queued_text_with(input,VALUE_SLOTS,INLINE_TEXT_SLOTS,OUTPUT_LINES,
       |ctx| unsafe {mech_standalone_entry(ctx)}).unwrap();
   match result {host::CapturedText::Line(line)=>format!("{line}\n"),host::CapturedText::Lines(out)=>format!("{}\n{}\n",out[0],out[1])}
}
'''+Path('driver.rs').read_text())
if direct:
    s=(p/'src/main.rs').read_text().replace('mech_standalone_entry(context: *mut core::ffi::c_void)','mech_standalone_line_entry(context: *mut core::ffi::c_void, line:*mut [u64;5])')
    (p/'src/main.rs').write_text(s[:s.index('   let result=host')] + '   let result=host::evaluate_text(mech_standalone_line_entry,input,VALUE_SLOTS,INLINE_TEXT_SLOTS).unwrap();\n   format!("{result}\\n")\n}\n'+Path('driver.rs').read_text())
run(['cargo','+1.98.0','build','--release','--offline','--quiet','--target-dir',str(p.resolve()/'target')],cwd=p,check=True)
package=re.search(r'^name = "(.*)"',(g/'Cargo.toml').read_text(),re.M)[1]
shutil.copy(p/'target/release'/package, name+'-time')
