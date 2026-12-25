"""Writes values as cbor2 writes them, each with its deterministic form.

Usage: main.py <appendix_a.json of github.com/cbor/test-vectors>. A line has the
bytes of a value and those of its deterministic form.
"""

import json
import os
import random
import struct
import sys

import cbor2

random.seed(4)
HERE = os.path.dirname(os.path.abspath(__file__))


def head(major, number):
    for code, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if number < 24:
            return bytes([major * 32 + number])
        if number < 1 << size * 8:
            return bytes([major * 32 + code]) + number.to_bytes(size, "big")
    raise ValueError(number)


def real(value):
    if value != value:
        return bytes.fromhex("f97e00")
    for code, form in ((0xF9, ">e"), (0xFA, ">f"), (0xFB, ">d")):
        try:
            packed = struct.pack(form, value)
        except OverflowError:
            continue
        if struct.unpack(form, packed)[0] == value:
            return bytes([code]) + packed
    raise ValueError(value)


def canonical(value):
    if value is cbor2.undefined:
        return b"\xf7"
    if value is None or isinstance(value, bool):
        return cbor2.dumps(value)
    if isinstance(value, cbor2.CBORSimpleValue):
        return head(7, value.value)
    if isinstance(value, int):
        if -(1 << 64) <= value < 1 << 64:
            return head(0, value) if value >= 0 else head(1, -1 - value)
        size = value if value > 0 else -1 - value
        data = size.to_bytes((size.bit_length() + 7) // 8, "big")
        return head(6, 2 if value > 0 else 3) + head(2, len(data)) + data
    if isinstance(value, float):
        return real(value)
    if isinstance(value, bytes):
        return head(2, len(value)) + value
    if isinstance(value, str):
        return head(3, len(value.encode())) + value.encode()
    if isinstance(value, (list, tuple)):
        return head(4, len(value)) + b"".join(map(canonical, value))
    if isinstance(value, cbor2.CBORTag):
        return head(6, value.tag) + canonical(value.value)
    pairs = sorted((canonical(key), canonical(item)) for key, item in value.items())
    return head(5, len(pairs)) + b"".join(key + item for key, item in pairs)


def anything(depth):
    kind = random.randrange(9 if depth == 0 else 13)
    if kind < 2:
        return random.choice([1, -1]) * random.getrandbits(random.choice([4, 6, 8, 16, 33, 63]))
    if kind == 2:
        return random.getrandbits(64)
    if kind == 3:
        return random.choice([0.5, -0.0, 1.1, 2.0**-24, 2.0**-25, 65504.0, 65505.0, 3.4e38, 1e300, 5e-324, float("inf"), random.random()])
    if kind == 4:
        return random.randbytes(random.choice([0, 3, 23, 24, 300]))
    if kind < 7:
        return "".join(random.choice("abé€😀 ") for _ in range(random.randrange(30)))
    if kind == 7:
        return random.choice([True, False, None, cbor2.undefined])
    if kind == 8:
        return cbor2.CBORSimpleValue(random.choice([0, 19, 32, 255]))
    if kind == 9:
        return cbor2.CBORTag(random.choice([99, 1000, 70000]), anything(depth - 1))
    if kind < 12:
        return [anything(depth - 1) for _ in range(random.randrange(30))]
    return {random.choice([random.randrange(-300, 300), str(random.randrange(3000))]): anything(depth - 1) for _ in range(random.randrange(30))}


# Two values of the list of the RFC that the library turns into something else.
SAME = ("c0", "c1", "d8", "d9")
with open(sys.argv[1], encoding="utf-8") as file:
    # RFC 8949 no longer allows f818, a simple value that is written too long.
    vectors = [bytes.fromhex(one["hex"]) for one in json.load(file) if one["hex"] != "f818"]
with open(os.path.join(HERE, "..", "testdata", "values.txt"), "w", encoding="ascii") as out:
    for data in vectors:
        same = data.hex().startswith(SAME) or data[:1] == b"\xc2" or data[:1] == b"\xc3"
        form = data if same else canonical(cbor2.loads(data))
        out.write(f"{data.hex()} {form.hex()}\n")
    size = 0
    for _ in range(1500):
        value = anything(random.randrange(3))
        written = cbor2.dumps(value)
        if len(written) < 3000:
            out.write(f"{written.hex()} {canonical(value).hex()}\n")
            size += 1
    print(len(vectors), "vectors,", size, "random values")
