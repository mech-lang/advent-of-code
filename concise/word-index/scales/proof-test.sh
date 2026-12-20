set -eu
# Extract the actual bounds type, inference helper and two matching tests.
file="$1/hosts/gpu/src/native_artifact/program/thin/flow_numeric_bounds.rs"
dir="$2"
{
  echo '#[allow(dead_code)] mod bounds {'
  echo '#[derive(Clone, Copy)]'
  sed -n '/^enum Bounds {$/,/^}$/p' "$file"
  sed -n '/^pub(super) enum Scale {$/,/^}$/p' "$file"
  sed -n '/^fn product_scale(/,/^}$/p' "$file"
  sed -n '/^mod product_scale_tests {$/,/^}$/p' "$file"
  echo '}'
} > "$dir/bounds.rs"
rustc --test -Dwarnings --edition=2024 "$dir/bounds.rs" -o "$dir/bounds-test"
"$dir/bounds-test" --test-threads=1 | tee "$dir/bounds.log"
grep -q '^test result: ok. 2 passed; 0 failed;' "$dir/bounds.log"
