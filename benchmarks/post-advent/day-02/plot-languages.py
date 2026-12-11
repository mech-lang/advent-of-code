"""Draw a static frequency chart containing every language in the report."""
import argparse
import csv
from html import escape
from math import log1p
from pathlib import Path

WIDTH = 1064
BACKGROUND = '#f8faf9'
INK = '#173435'
MUTED = '#506569'
GRID = '#d8e4e3'
BAR = '#126678'


def label(x, y, value, size=16, *, anchor='start', color=INK, weight=400):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
            f'font-family="Helvetica,Arial,sans-serif" font-size="{size}" font-weight="{weight}">'
            f'{escape(str(value))}</text>')


def line(x, y, x2, y2):
    return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{GRID}"/>'


def bar(x, y, width, height):
    return f'<rect x="{x}" y="{y}" width="{width:.3f}" height="{height:.3f}" fill="{BAR}"/>'


def log_ticks(maximum):
    ticks = [0]
    decade = 1
    while True:
        for factor in (1, 2, 5):
            tick = decade * factor
            ticks.append(tick)
            if tick >= maximum:
                return ticks
        decade *= 10


def draw(rows, period, output):
    submission_count = sum(posts for _, posts in rows)
    column_size = (len(rows) + 1) // 2
    step = 22
    first_row = 164
    plot_bottom = first_row + (column_size - 1) * step + 11
    height = plot_bottom + 64
    ticks = log_ticks(max(posts for _, posts in rows))
    span = 253
    scale = span / log1p(ticks[-1])
    title = f'{period} language frequency'
    marks = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img">',
        f'<title>{escape(title)}</title>',
        f'<desc>{submission_count} tagged submissions across {len(rows)} languages. The bars use a logarithmic scale and show exact counts.</desc>',
        f'<rect width="{WIDTH}" height="{height}" fill="{BACKGROUND}"/>',
        label(32, 53, title, 34, weight=700),
        label(33, 83, f'{submission_count} tagged submissions across {len(rows)} languages', 18, color=MUTED),
        label(32, 121, 'Tagged submissions on a log scale', 17, weight=700),
    ]
    for column, entries in enumerate((rows[:column_size], rows[column_size:])):
        left = 32 + column * 520
        baseline = left + 186
        for tick in ticks:
            x = baseline + scale * log1p(tick)
            marks.extend([
                line(x, first_row - 10, x, plot_bottom),
                label(x, first_row - 18, tick, 12, anchor='middle', color=MUTED),
            ])
        for row, (language, posts) in enumerate(entries):
            y = first_row + row * step
            width = scale * log1p(posts)
            marks.extend([
                label(left, y + 5, language, 15),
                bar(baseline, y - 6, width, 13),
                label(baseline + width + 7, y + 5, posts, 14),
            ])
    marks.append(label(32, plot_bottom + 36, f'Archived r/adventofcode megathread counts · {period}', 13, color=MUTED))
    output.write_text('\n'.join([*marks, '</svg>']) + '\n', encoding='utf-8')


def grouped_counts(paths):
    groups = {}
    for i, path in enumerate(paths):
        seen = set()
        with path.open(newline='', encoding='utf-8') as stream:
            for record in csv.DictReader(stream):
                name = record['language']
                key = name.casefold()
                posts = int(record['tagged_posts'])
                if key in seen or posts <= 0:
                    raise ValueError(f'Invalid count for {name} in {path}')
                seen.add(key)
                groups.setdefault(key, (name, [0] * len(paths)))[1][i] = posts
        if not seen:
            raise ValueError(f'No language counts in {path}')
    return sorted(groups.values(), key=lambda row: (-sum(row[1]), row[0].casefold()))


def day_label(days):
    if len(days) == 1:
        return f'Day {days[0]}'
    if days == list(range(days[0], days[-1] + 1)):
        return f'Days {days[0]}–{days[-1]}'
    return 'Days ' + ', '.join(map(str, days))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, nargs='+')
    parser.add_argument('output', type=Path)
    parser.add_argument('--day', required=True, type=int, nargs='+', help='One day number per input CSV')
    parser.add_argument('--totals', type=Path, help='Write a CSV with each day and the combined total')
    args = parser.parse_args()
    if len(args.day) != len(args.csv) or args.day != sorted(set(args.day)) or args.day[0] < 1:
        parser.error('Supply one distinct, ascending day number per input CSV')
    groups = grouped_counts(args.csv)
    draw([(name, sum(counts)) for name, counts in groups], day_label(args.day), args.output)
    if args.totals is not None:
        with args.totals.open('w', newline='', encoding='utf-8') as stream:
            out = csv.writer(stream)
            out.writerow(['language', *(f'day_{day}_posts' for day in args.day), 'tagged_posts'])
            out.writerows((name, *counts, sum(counts)) for name, counts in groups)


if __name__ == '__main__':
    main()
