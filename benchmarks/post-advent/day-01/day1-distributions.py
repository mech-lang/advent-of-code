from collections import defaultdict
from math import log
from pathlib import Path
from statistics import median
from xml.etree.ElementTree import Element, SubElement, tostring
import json
import sys

source, output, colors_file = map(Path, sys.argv[1:])
colors = json.loads(colors_file.read_text())
output.mkdir(exist_ok=True, parents=True)
study = json.loads(source.read_text())
groups = defaultdict(list)
for row in study["variants"]:
    if row["status"] == "verified" and "puzzle" in row.get("median_ms", {}):
        groups[row["language"]].append(row)

order = sorted(groups, key=lambda language: (
    median(row["median_ms"]["puzzle"] for row in groups[language]), language,
))
wordmark = "#123047"
ink = "#243746"
muted = "#526677"
grid = "#dce6ee"
highlight = colors["Mech"]
width = 920
row_height = 26
left, right, top = 199, 878, 157
bottom = top + row_height * len(order)

def chart(name, title, axis, measure, passes, unit, *, precision=3, relative=True):
    measured = {language: [(value, row) for row in groups[language]
                            if (value := measure(row)) is not None]
                for language in order}
    all_observations = [entry for observations in measured.values() for entry in observations]
    total = len(all_observations)
    reference, leader = min(all_observations,
                            key=lambda entry:(entry[0], entry[1]["language"], entry[1]["author"]))
    reference_text = f"{reference:.{precision}f} {unit}"
    ties = sum(value == reference for value, _ in all_observations)
    reference_description = (
        f"shared by {ties} variants" if ties > 1 else f"measured by {leader['author']}"
    )
    scale = reference if relative else 1
    largest = max(value for value, _ in all_observations) / scale
    domain = .955 * (reference / scale),max(1.5,largest*1.09)
    ticks = [1,1.5,2,3,5,10,20,50,100,200,500,1000,2000]
    if not relative:
        ticks = [tick for tick in ticks if tick == int(tick)]
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                  height=str(bottom + 109), viewBox=f"0 0 {width} {bottom+109}",
                  role="img", **{"aria-labelledby":"chart-title chart-description"})
    SubElement(svg,"title",id="chart-title").text = title
    SubElement(svg,"desc",id="chart-description").text = (
        f"{total} individual benchmark variants by language on a logarithmic axis. "
        + (f"One times equals {reference_text}, {reference_description}. " if relative else "")
        + "The Mech measurement is marked by a diamond."
    )

    def add(tag, **attributes):
        return SubElement(svg,tag,{name.replace("_","-"):str(value)
                                  for name,value in attributes.items()})

    def label(text,x,y,size=14,color=ink,weight=400,anchor="start"):
        add("text",x=x,y=y,font_family="Helvetica Neue, Arial, sans-serif",
            font_size=size,font_weight=weight,text_anchor=anchor,fill=color).text=text

    def position(value):
        low, high = domain
        return left + (right-left) * log(value/scale/low) / log(high/low)

    add("rect",x=0,y=0,width=width,height=bottom+109,fill="#ffffff")
    label(title,36,55,31,wordmark,650)
    label(f"Puzzle input · {study['inputs']['puzzle']['count']:,} IDs · {total} variants in {len(order)} languages",
          37,88,16,muted)
    add("circle",cx=42,cy=119,r=4,fill=muted)
    label("One dot per variant",54,124,13,muted)
    add("polygon",points="209,113 215,119 209,125 203,119",fill=highlight)
    label("Mech",221,124,13,muted)
    if relative:
        identity = leader["language"] if leader["id"] == "local-mech" else f"{leader['author']} · {leader['language']}"
        if ties > 1:
            identity = f"{ties} variants"
        label(f"1× = {reference_text} · {identity}",right,124,13,wordmark,500,"end")
    label("Language",35,149,12,muted,500)
    label("Variants",180,149,12,muted,500,"end")

    for index, language in enumerate(order):
        y = top + row_height * index
        if language == "Mech":
            add("rect",x=29,y=y,width=854,height=row_height,fill="#fff2e9")
        elif index % 2 == 0:
            add("rect",x=29,y=y,width=854,height=row_height,fill="#f5f8fb")

    for tick in (value for value in ticks if domain[0] <= value <= domain[1]):
        x = position(tick * scale)
        add("line",x1=x,x2=x,y1=top,y2=bottom,stroke="#9fb2bf" if tick==1 else grid,stroke_width=1)
        label(f"{tick:g}×" if relative else f"{tick:g}",x,bottom+22,13,muted,400,"middle")

    for index, language in enumerate(order):
        y = top + row_height * (index + .5)
        plotted = sorted(measured[language], key=lambda item: (item[0],item[1]["id"]))
        label(language,36,y+5,14,wordmark,600 if language=="Mech" else 400)
        label(str(len(plotted)),180,y+5,13,muted,400,"end")
        if not plotted:
            continue
        xs = [position(value) for value,_ in plotted]
        add("line",x1=xs[0],x2=xs[-1],y1=y,y2=y,stroke="#a9c5d6",stroke_width=1.3)
        offsets = (0,-5,5,-9,9)
        placed = []
        for x,(value,row) in zip(xs,plotted):
            assert left <= x <= right,(language,value)
            if language == "Mech":
                add("polygon",points=f"{x},{y-6} {x+6},{y} {x},{y+6} {x-6},{y}",fill=highlight)
                value_text = f"{value:.{precision}f} {unit}"
                if relative:
                    value_text = f"{value/reference:.3f}× · {value_text}"
                label(value_text,x+13,y+5,13,wordmark,550)
                continue
            offset = min(offsets,key=lambda candidate:sum(
                max(0,36-(x-other_x)**2-(candidate-other_offset)**2)
                for other_x,other_offset in placed if x-other_x < 6
            ))
            placed.append((x,offset))
            color = colors.get(language,"#6a8192")
            rgb = [int(color[channel:channel+2],16) for channel in (1,3,5)]
            luminance = sum(component*weight for component,weight in zip(rgb,(.213,.715,.072)))
            outline = "#445a69" if luminance > 179 else color
            add("circle",cx=x,cy=y+offset,r=3.8,fill=color,stroke=outline,stroke_width=.55,fill_opacity=.92)

    add("line",x1=left,x2=right,y1=bottom,y2=bottom,stroke="#a2b3c1",stroke_width=1)
    label(axis,(left+right)/2,bottom+48,15,ink,500,"middle")
    label(passes,37,bottom+82,13,muted)
    (output/(name+".svg")).write_bytes(tostring(svg,encoding="utf-8"))
    scale_text = f"1× = {reference:.6g} {unit}" if relative else unit
    print(f"{name}: {total} points, {len(order)} rows, {scale_text}")

chart("day-01-launch-time","Day 1 launch-to-exit time","Time relative to fastest median (×, log scale)",
      lambda r:r["median_ms"].get("puzzle"),
      f"Median of {study['rounds']} launches per variant. Includes input and both answers.","ms")

def rss(row):
    value = row.get("median_peak_rss_bytes",{}).get("puzzle")
    return value / 2**20 if value is not None else None

chart("day-01-peak-memory","Day 1 peak memory","Peak RSS relative to smallest median (×, log scale)",
      rss,f"Median of {study['memory_rounds']} separate peak RSS measurements per variant.","MiB")

chart("day-01-loc","Day 1 lines of code","Lines of code (LOC, log scale)",
      lambda row: row["loc"],
      "Nonblank lines in the published source, including comments and tests.","LOC",precision=0,relative=False)
