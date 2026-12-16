set -eu
runner="$(command -v python3)"
cd "$1/daily"
for label in original changed blind-a blind-b; do
  pin=$("$runner" -B -c 'import sys,json; print(json.load(open("schedule.json"))["00-"+sys.argv[1]])' "$label")
  (cd "00-$label"; sandbox-exec -f ../case.sb "$runner" -B field_preflight.py "$pin") > "$label.preflight.ndjson"
  wc -l "$label.preflight.ndjson"
done
