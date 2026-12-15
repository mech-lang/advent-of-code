from pathlib import Path
import sys
source=Path(sys.argv[1]).read_text()
code='extern crate alloc; use std::cmp::Ordering; mod positional{pub const PORTABLE_SELECTOR_INDEX_MAX:u64=(1<<53)-1;}\n'
for start in ['fn decimal_word(', 'fn decimal_prefix<', 'fn decimal_words(', 'fn distinct_by_bits(', 'fn compact_domain(', 'fn fill_unique_words(', 'fn stable_column_order(', 'fn select_rank_indices(', 'fn bounded_rank_ends(']:
 i=source.index(start)
 code+=source[i:source.index('\n}',i)+2]+'\n'
Path('test_host.rs').write_text(code+Path('primitives.rs').read_text())
