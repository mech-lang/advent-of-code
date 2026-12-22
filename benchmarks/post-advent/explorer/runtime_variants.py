"""Extract runtime labels from the exact admitted executable identities (no private paths exported)."""
import hashlib
import json
from pathlib import Path
import sys

RUNTIMES = {
    'SQL': {'DuckDB': 'interpreted', 'SQLite': 'vm'},
    'Assembly': {'Native binary': 'native', 'libriscv RV64': 'vm'},
    'Python': {'CPython': 'interpreted', 'PyPy': 'vm'},
    'Lua': {'PUC Lua': 'interpreted', 'LuaJIT': 'vm', 'LuaJIT interpreter': 'interpreted'},
    'Scheme': {'Chez Scheme': 'vm', 'Guile': 'interpreted', 'Guile bytecode': 'vm'},
    'Lean 4': {'Native': 'native', 'lean --run': 'interpreted'},
    'Clojure': {'Babashka': 'interpreted', 'JVM': 'vm'},
}


def checksum(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def identify(language, identity):
    runner = Path(identity['executable']).name
    argv = identity['argv']
    if language == 'SQL':
        if runner == 'duckdb': return 'DuckDB'
        if runner == 'sqlite3': return 'SQLite'
        # A driver can invoke the database via its C API. Only use the
        # dependency list bound to this execution, never the host's PATH.
        if runner.startswith('python'):
            libraries = {Path(path).name for path in identity.get('files', {})}
            engines = {runtime for name, runtime in (('libduckdb.dylib', 'DuckDB'), ('libsqlite3.dylib', 'SQLite'))
                       if name in libraries}
            if len(engines) == 1: return engines.pop()
    if language == 'Assembly':
        if runner == 'rvlinux': return 'libriscv RV64'
        if runner.startswith(('solver','part','program','recovered')): return 'Native binary'
    if language == 'Python':
        if runner.startswith('pypy'): return 'PyPy'
        if runner.startswith('python'): return 'CPython'
    if language == 'Lua':
        if runner.startswith('luajit'): return 'LuaJIT interpreter' if '-joff' in argv else 'LuaJIT'
        if runner == 'lua': return 'PUC Lua'
    if language == 'Scheme':
        if runner == 'chez': return 'Chez Scheme'
        if runner == 'guile' and '--no-auto-compile' in argv:
            if any(arg.startswith('(load-compiled ') for arg in argv): return 'Guile bytecode'
            return 'Guile'
    if language == 'Lean 4':
        if runner == 'lean' and '--run' in argv: return 'lean --run'
        if runner == 'solver': return 'Native'
    if language == 'Clojure':
        if runner == 'bb': return 'Babashka'
        if runner == 'java' and 'clojure.main' in argv: return 'JVM'
    raise ValueError(f'Unrecognized executable for {language}: {runner}')


def export(root, survey):
    cache = {}
    variants = []
    for row in survey['rows']:
        language = row['language']
        launch = row['measurements'].get('launch')
        if language not in RUNTIMES or not launch: continue
        path = root / f"day-{row['day']:02}" / (launch['batch'] + '-admission.ndjson')
        if path not in cache:
            with path.open() as stream:
                cache[path] = {r['key']: r for r in map(json.loads, stream)}
        admission = cache[path][row['key']]
        if checksum(admission['identities']) != admission['identity'] or admission['identity'] != launch['identity']:
            raise ValueError('Runtime identity mismatch for ' + row['key'])
        runtime, = {identify(language, identity) for identity in admission['identities']}
        variants.append(dict(key=row['key'], identity=launch['identity'], runtime=runtime, strategy=RUNTIMES[language][runtime]))
    return {'rows': variants}


if __name__ == '__main__':
    root, output = map(Path, sys.argv[1:])
    output.write_text(json.dumps(export(root, json.loads((root/'survey-public.json').read_text())), indent=2) + '\n')
