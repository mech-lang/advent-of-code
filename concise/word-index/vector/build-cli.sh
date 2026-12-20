set -eu
deps="$CARGO_TARGET_DIR/release/deps"
pick() {
  ls -t "$deps"/lib"$1"-*.rlib | head -n 1
}
CARGO_BIN_EXE_mech="$CARGO_TARGET_DIR/release/mech" CARGO_MANIFEST_DIR="$1" rustc --test --edition=2024 --cfg 'feature="full_compiler"' --cfg 'feature="cranelift_build"' -L dependency="$deps" --extern serde_json="$(pick serde_json)" --extern tempfile="$(pick tempfile)" --extern sha2="$(pick sha2)" --extern mech_build="$deps/libmech_build-710bc64b586c7b72.rlib" "$1/tests/canonical_native_build.rs" -o test-cli
