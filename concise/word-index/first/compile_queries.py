"""Build first-consumer and late-failure controls through the public release CLI."""
import sys,subprocess
from pathlib import Path
HEAD = '+> text/*\n+> @input := cli/stdin\n+> @output := cli/stdout\n'
NUMBERS = """
  keys<[u64?]> := lines(@input/text)
  values := [v | v<u64> <- keys]
  n := values_length
"""
QUERIES={
 'crossing':NUMBERS+"""
  limit := values[1]
  bound := values[2]
  crossings := [i | i <- 1..=limit, i > bound]
  first := crossings[1]
  @output/line <- first<string>
""",
 'estimate':NUMBERS+"""
  matches := [i | i <- 1..=n, i > 2]
  first := matches[1]
  @output/line <- first<string>
""",
 'all':NUMBERS+"""
  matches := [i | i <- 1..=n, i > 2]
  count := matches_length
  @output/line <- count<string>
""",
 'late-read':NUMBERS+"""
  matches := [i | i <- 1..=(n + 1), values[i] > 0]
  first := matches[1]
  @output/line <- first<string>
""",
 'underflow':NUMBERS+"""
  matches := [i | i <- 1..=n, 2u64 - i >= 0]
  first := matches[1]
  @output/line <- first<string>
""",
 'overflow':NUMBERS+"""
  matches := [i | i <- 1..=n, values[i] + i > 0]
  first := matches[1]
  @output/line <- first<string>
""",
 'zero':NUMBERS+"""
  matches := [i | i <- 1..=n, 8u64 / values[i] > 0]
  first := matches[1]
  @output/line <- first<string>
""",
 'unicode':"""
  feed := join(lines(@input/text), "")
  keys<{string}> := [k | k <- feed]
  probes := "ACB"
  n := probes_length
  hits := [i | i <- 1..=n, probes[i] ∈ keys]
  first := hits[1]
  @output/line <- first<string>
"""
}

def build(root,mech,workspace,config):
    root.mkdir(parents=True,exist_ok=True)
    failures = []
    for name,text in QUERIES.items():
        src=root/(name+'.mec')
        src.write_text(HEAD+text)
        p=subprocess.run([mech,'build','--backend','cranelift','--host','thin','--profile','release',
                   '--keep-project','--offline','--workspace-root',workspace,'--config',config,
                   '--out',root/name,src],capture_output=True)
        print(name,p.returncode,(p.stderr + p.stdout)[:230] if p.returncode else '')
        if p.returncode:
            failures.append(name)
            continue
        test=subprocess.run([root/name],input=b'1\n2\n3\n',capture_output=True)
        print('  ',test.returncode,test.stdout,test.stderr)
    if failures:
        raise ValueError(failures)

if __name__=='__main__':
    build(*[Path(x).resolve() for x in sys.argv[1:]])
