set -eu
cd "$V"
tag=$1
cp peaks.mec literal.mec
printf '\n  @output/line <- @input/text\n' >> literal.mec
for name in peaks literal; do
  "$V/compiler-$tag" build --backend cranelift --host thin --keep-project --offline --workspace-root "$C" --config "$T/day-01/run.mcfg" --out "$V/signal/$name-$tag" "$V/$name.mec"
  nm -u "signal/$name-$tag.project/program.o"|head -14
  printf 'ZZYX\r\nZX' | "signal/$name-$tag"
done
