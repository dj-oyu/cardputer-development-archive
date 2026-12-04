"""Losslessly pack AYTR keys as independent, base-relative deflate blocks."""
import argparse
from pathlib import Path
import struct
import zlib


def compact(data):
    header = struct.unpack_from("<4s10H", data)
    magic, version, _, _, vertices, faces, keys, colors, poses, _, _ = header
    if magic != b"AYTR" or version not in (1, 2):
        raise ValueError("Unknown AYTR version")
    if version == 2:
        return data

    key_pos = 6*vertices
    key_colors = 2*colors
    key_visibility = (faces+7)//8
    body = 24+8*faces+6*poses
    palette = body+keys*key_pos
    visibility = palette+keys*key_colors
    if len(data) != visibility+keys*key_visibility:
        raise ValueError("Truncated pose track")
    base = memoryview(data)[body:body+key_pos]
    base_words = struct.unpack(f"<{3*vertices}H", base)
    directory, chunks, at = [0], [], 0
    for key in range(keys):
        absolute = struct.unpack_from(f"<{3*vertices}H", data, body+key*key_pos)
        delta = struct.pack(f"<{3*vertices}H", *((a-b)&65535 for a,b in zip(absolute,base_words)))
        shade = data[palette+key*key_colors:palette+(key+1)*key_colors]
        shown = data[visibility+key*key_visibility:visibility+(key+1)*key_visibility]
        block = zlib.compress(delta+shade+shown,9)
        chunks.append(block)
        at += len(block)
        directory.append(at)
    return b"".join((data[:4],b"\x02\0",data[6:body],base,
                    struct.pack(f"<{keys+1}I",*directory),*chunks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args=parser.parse_args()
    data=args.input.read_bytes()
    result=compact(data)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_bytes(result)
    print(f"AYTR {len(data)} -> {len(result)} bytes")


if __name__=="__main__":
    main()
