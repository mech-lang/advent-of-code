"""Rebuild and check the five linked Mechdown previews with a local Mech checkout."""

import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PAGES = {
    'graph': 'Graphs',
    'edge-index': 'Edge index',
    'graph/search/a-star': 'Weighted A*',
    'graph/search/product': 'Product search',
    'reduce': 'Reductions',
}


def render(root, output):
    template = (HERE / 'reader.html.in').read_text()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        shim = Path(tmp) / 'reader.html'
        for module in PAGES:
            links = []
            for key, title in PAGES.items():
                active = ' aria-current="page"' if key == module else ''
                links.append(f'<a href="{Path(key).name}.html"{active}>{title}</a>')
            shim.write_text(template.replace('__LINKS__', ''.join(links)))
            source = root / 'src/stdlib/source' / (module + '.mec')
            dest = output / (source.stem + '.html')
            subprocess.run([root / 'target/release/mech', 'format', source, '--html',
                            '--shim', shim, '--out', dest], check=True)
            body = dest.read_text().split('<body>', 1)[1]
            ids = re.findall(r""" id=['"]([^'"]+)['"]""", body)
            refs = re.findall(r""" href=['"]#([^'"]+)['"]""", body)
            if not refs or len(ids) != len(set(ids)) or set(ids) != set(refs):
                raise ValueError(f'Invalid section links in {dest}')
            print(f'{dest.name} — {len(refs)} section links')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mech_root', type=Path)
    parser.add_argument('--out', type=Path, default=HERE)
    args = parser.parse_args()
    render(args.mech_root.resolve(), args.out.resolve())
