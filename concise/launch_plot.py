"""Generate the per-pass launch chart from the validated diagnostic data."""
import csv
from pathlib import Path

ROOT = Path(__file__).parent/'launch/joint'
PLOTS = (
    ('full', 'Mech / C'),
    ('C-self', 'C / identical C'),
    ('Mech-self', 'Mech / identical Mech'),
    ('passthrough', 'Minimal I/O / C'),
    ('stream', 'Checked I/O / C'),
)
FIRST, SECOND = '#036995', '#b14207'


def figure(data):
    rows = {(x['control'], int(x['pass_number'])): x for x in data if x['window'] == 'launch'}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="724" viewBox="0 0 1000 724">',
           '<title>Day 8 launch ratios by pass and position</title>',
           '<desc>Each pair favors its first program more strongly in the last three passes, including copies of the same executable.</desc>',
           '<rect width="1000" height="724" fill="white"/>',
           '<g font-family="Helvetica,Arial,sans-serif" fill="#172f42">']
    def label(x, y, text, size=15, align='start', weight=400, color='#172f42'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{align}" font-weight="{weight}">{text}</text>')
    def line(x0, x1, y, color, weight=1):
        out.append(f'<path d="M{x0} {y}H{x1}" stroke="{color}" stroke-width="{weight}"/>')
    label(28, 36, 'Day 8    /    Launch order by pass', 25, weight=700)
    label(28, 64, 'Median paired time ratio on the original input. Below 1× favors the left program.', 16)
    for x, color, position in [(30, FIRST, 'Left runs first'), (211, SECOND, 'Left runs second')]:
        line(x, x+27, 92, color, 3)
        label(x+36, 97, position, 16, weight=600, color=color)
    label(964, 97, '128 pairs per point', 14, 'end')
    for j, (key, title) in enumerate(PLOTS):
        y = 164 + 110*j
        label(28, y+4, title, 16, weight=600)
        for ratio in (0.95, 1.0, 1.05):
            tick = y + round((1-ratio)*880)
            line(273, 963, tick, '#9caebc' if ratio == 1 else '#e6ebee')
            label(259, tick+5, f'{ratio:.2f}×', 13, 'end')
        for field, color in [('left_first', FIRST), ('left_second', SECOND)]:
            points = []
            for i in range(16):
                value = float(rows[key, i][field])
                if not 0.95 <= value <= 1.05:
                    raise ValueError('extend chart limits')
                x, py = 273+46*i, round(y+(1-value)*880, 2)
                points.append(f'{x},{py}')
                out.append(f'<circle fill="{color}" cx="{x}" cy="{py}" r="3.8">'
                           f'<title>Pass {i} · {value:.5f}×</title></circle>')
            out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.5" '
                       f'stroke-linejoin="round" points="{" ".join(points)}"/>')
    for i in range(16):
        label(273+46*i, 677, str(i), 14, 'middle')
    label(618, 707, 'Pass number', 15, 'middle')
    return '\n'.join(out+['</g>', '</svg>', ''])


if __name__ == '__main__':
    with (ROOT/'passes.csv').open() as stream:
        print(figure(csv.DictReader(stream)), end='')
