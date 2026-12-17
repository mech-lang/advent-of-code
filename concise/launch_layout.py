"""Inspect the two retained Darwin executables, without invoking either."""
from argparse import ArgumentParser
from pathlib import Path
import struct

from balanced_report import csv_bytes
from launch_study import KEY, plans, pt


def layout(path, arm, build):
    image = path.read_bytes()
    pt.require(pt.digest(image) == build['exe'], 'another executable')
    obj = path.with_name(path.name+'.project')/'program.o'
    pt.require(pt.file_digest(obj) == build['obj'], 'another object')
    magic, cpu, _, kind, count, size = struct.unpack_from('<6I', image)
    pt.require((magic, cpu, kind) == (0xfeedfacf, 0x100000c, 2), 'expected a native Arm64 Mach-O')
    start = 32
    segments = {}
    entry = None
    for _ in range(count):
        cmd, length = struct.unpack_from('<II', image, start)
        pt.require(length >= 8 and start+length <= 32+size, 'invalid load command')
        if cmd == 0x19:  # LC_SEGMENT_64
            name, _, vm, _, file_bytes = struct.unpack_from('<16s4Q', image, start+8)
            segments[name.rstrip(b'\0').decode()] = (vm, file_bytes)
        elif cmd == 0x80000028:  # LC_MAIN
            entry, = struct.unpack_from('<Q', image, start+8)
        start += length
    pt.require(start == size+32 and entry and entry < segments['__TEXT'][1], 'bad entry')
    return dict(host=arm, bytes=len(image), text_bytes=segments['__TEXT'][1],
                data_vm_bytes=segments.get('__DATA', (0, 0))[0],
                data_const_bytes=segments['__DATA_CONST'][1], entry_offset=entry,
                sha256=build['exe'], object_sha256=build['obj'])


def inventory(root, before, after):
    builds = {p['study']: p['cases'][KEY]['build'] for _, p in plans(root)}
    return csv_bytes([layout(path, arm, builds[arm]) for arm, path in
                      [('before', before), ('after', after)]])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('root', 'before', 'after'):
        parser.add_argument(arg, type=Path)
    print(inventory(**vars(parser.parse_args())).decode(), end='')
