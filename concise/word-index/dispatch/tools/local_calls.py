from pathlib import Path
p=Path('hosts/gpu/src/native_artifact/program/thin.rs')
s=p.read_text()
old='    module\n        .define_function(emission.entry, &mut context)'
assert s.count(old)==1
p.write_text(s.replace(old,'''    // These user functions are either defined by the thin object or supplied
    // by the private host in the same Mach-O image. Emit normal ARM64 branch
    // relocations so the linker can resolve them directly. JIT symbols can
    // live in a different mapping and must retain the original call model.
    #[cfg(all(target_os = "macos", target_arch = "aarch64"))]
    for callee in context.func.dfg.ext_funcs.values_mut() {
        if matches!(callee.name, cranelift_codegen::ir::ExternalName::User(_)) {
            callee.colocated = true;
        }
    }
'''+old))
