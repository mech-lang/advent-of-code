#![allow(unused, dead_code)]
use cranelift_codegen::{
    ir::{AbiParam, InstBuilder, types},
    settings::{self, Configurable},
};
use cranelift_frontend::{FunctionBuilder, FunctionBuilderContext};
use cranelift_jit::{JITBuilder, JITModule};
use cranelift_module::{Linkage, Module, default_libcall_names};
use std::{hint::black_box, time::Instant};
type Entry =
    unsafe extern "C" fn(*const u64, usize, *const u64, usize, *mut u64, *mut u64) -> usize;
mod thin {
    use super::*;
    #[derive(Clone, Copy)]
    pub enum Arg {
        Register(usize),
        Literal(u64),
    }
    pub enum Helper {
        Unique,
        Stdin,
        Present,
        Range,
    }
    pub enum Step {
        Call(Helper, Vec<Arg>),
        Counts { keys: Arg, probes: Arg },
        Alias(Arg),
    }
    #[path = "../word_index.rs"]
    mod before;
    #[path = "../final.rs"]
    mod revised;
    pub fn compile(module: &mut JITModule, arm: &str, full: bool) -> Entry {
        let mut ctx = module.make_context();
        ctx.func.signature.params = vec![AbiParam::new(types::I64); 6];
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let f = module
            .declare_function(
                &format!("checked_{arm}_{full}"),
                Linkage::Local,
                &ctx.func.signature,
            )
            .unwrap();
        let mut fc = FunctionBuilderContext::new();
        let mut b = FunctionBuilder::new(&mut ctx.func, &mut fc);
        let entry = b.create_block();
        b.append_block_params_for_function_params(entry);
        b.switch_to_block(entry);
        let &[keys, nk, probes, np, unique, counts] =
            <&[_; 6]>::try_from(b.block_params(entry)).unwrap();
        macro_rules! emit {
            ($mod:ident, $builder:expr) => {{
                let idx = $builder;
                let ok = b.create_block();
                let done = b.create_block();
                b.ins().brif(idx.cardinality, ok, &[], done, &[]);
                b.switch_to_block(ok);
                if full {
                    $mod::distinct(&mut b, idx, unique);
                    $mod::lookup(&mut b, idx, probes, np, counts);
                }
                b.ins().jump(done, &[]);
                b.switch_to_block(done);
                b.ins().return_(&[idx.cardinality]);
            }};
        }
        match arm {
            "before" => emit!(
                before,
                before::build(&mut b, module.target_config(), keys, nk)
            ),
            "revised" => emit!(revised, revised::build(&mut b, keys, nk)),
            _ => panic!(),
        }
        b.seal_all_blocks();
        b.finalize();
        module.define_function(f, &mut ctx).unwrap();
        module.finalize_definitions().unwrap();
        unsafe { std::mem::transmute(module.get_finalized_function(f)) }
    }
}
fn main() {
    let mut flags = settings::builder();
    flags.set("opt_level", "speed").unwrap();
    let isa = cranelift_native::builder()
        .unwrap()
        .finish(settings::Flags::new(flags))
        .unwrap();
    let mut module = JITModule::new(JITBuilder::with_isa(isa, default_libcall_names()));
    println!("full,kind,length,round,arm,repeats,time_ns,distinct");
    for full in [false, true] {
        let runs = ["before", "revised"].map(|name| (name, thin::compile(&mut module, name, full)));
        for n in [256, 513, 1024, 2048, 8191, 65535] {
            for kind in 0..6 {
                let mut state = 10072919u64;
                let mut keys: Vec<u64> = (0..n)
                    .map(|i| {
                        state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                        0x8000000000000000
                            + match kind {
                                0 => (state >> 32) % 2048,
                                1 => i % 32,
                                2 => 0,
                                3 => (state >> 32) % 512,
                                4 => i / 32 % 2048,
                                5 => (state >> 62),
                                _ => panic!(),
                            }
                    })
                    .collect();
                let mut probes = keys.clone();
                probes.sort();
                probes.dedup();
                let mut refcounts = vec![0; probes.len()];
                for key in &keys {
                    refcounts[probes.binary_search(key).unwrap()] += 1;
                }
                let mut dst = vec![0; 2048];
                let mut counts = vec![0; probes.len()];
                let loops = 200000 / n;
                for r in -4i32..32 {
                    for j in 0..runs.len() {
                        let (name, call) = runs[if r % 2 == 0 { j } else { 1 - j }];
                        if full {
                            counts.fill(u64::MAX);
                            dst.fill(u64::MAX);
                        }
                        let st = Instant::now();
                        let mut sz = 0;
                        for _ in 0..loops {
                            sz = unsafe {
                                call(
                                    black_box(keys.as_ptr()),
                                    keys.len(),
                                    probes.as_ptr(),
                                    probes.len(),
                                    dst.as_mut_ptr(),
                                    counts.as_mut_ptr(),
                                )
                            };
                        }
                        let ns = st.elapsed().as_nanos();
                        assert!(ns > 0);
                        assert_eq!(sz, probes.len());
                        if full {
                            assert_eq!(probes, &dst[..sz]);
                            assert_eq!(counts, refcounts)
                        }
                        println!("{full},{kind},{n},{r},{name},{loops},{ns},{sz}");
                    }
                }
            }
        }
    }
}
