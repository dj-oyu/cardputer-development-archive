"""Pack an exported Ayatsuri pose track for the shared opaque RGB565 renderer."""
import argparse
from pathlib import Path
import struct

import numpy as np


def pack(source, output, width, height, inspection, period):
    with np.load(source) as archive:
        positions = archive["positions"].copy()
        triangles = archive["triangles"]
        visible = archive["visible"]
        colors = archive["colors"]
        poses = archive["poses"]
    pack_arrays(positions, triangles, visible, colors, poses, output, width, height, inspection, period)


def pack_arrays(positions, triangles, visible, colors, poses, output, width, height, inspection, period):
    keys, vertices, axes = positions.shape
    faces = len(triangles)
    assert axes == 3 and triangles.shape == (faces, 3)
    assert visible.shape == colors.shape == (keys, faces)
    assert int(triangles.min()) >= 0 and int(triangles.max()) < vertices
    assert 0 <= inspection < len(poses)
    assert int(poses[:, :2].min()) >= 0 and int(poses[:, :2].max()) < keys
    assert int(poses[:, 2].min()) >= 0 and int(poses[:, 2].max()) <= 255
    shown = np.concatenate([positions[k, np.unique(triangles[visible[k]])] for k in range(keys)])
    low, high = shown.min(0), shown.max(0)
    scale = min((width-4)*16/(float(high[0])-low[0]), (height-4)*16/(float(high[1])-low[1]))
    xy = (positions[:, :, :2].astype(float) - (low[:2].astype(float)+high[:2])/2)*scale
    xy += (width*8, height*8)
    assert xy.min() >= -4096 and xy.max() <= 8191
    positions[:, :, :2] = np.rint(xy).astype(np.int16)

    # Colour records are shared by all triangles with the same sequence. Keep
    # key-major data so preparing one pose reads two contiguous spans.
    colors = colors.copy()
    for face, enabled in enumerate(visible.T):
        active = np.flatnonzero(enabled)
        assert len(active)
        for key in np.flatnonzero(~enabled):
            nearest = active[np.argmin(np.abs(active-key))]
            colors[key, face] = colors[nearest, face]
    palette, color_index = np.unique(colors.T, axis=0, return_inverse=True)
    records = np.column_stack((triangles, color_index)).astype("<u2")
    bits = np.packbits(visible, axis=1, bitorder="little")
    header = struct.pack("<4s10H", b"AYTR", 1, width, height, vertices, faces, keys,
                         len(palette), len(poses), inspection, period)
    binary = b"".join((header, records.tobytes(), poses.astype("<u2").tobytes(),
                      positions.astype("<i2").tobytes(), palette.T.astype("<u2").tobytes(), bits.tobytes()))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(binary)
    print(f"{len(binary)} bytes, {vertices} vertices, {faces} faces, {len(poses)} poses")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("track", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--width", type=int, default=135)
    p.add_argument("--height", type=int, default=94)
    p.add_argument("--inspection", type=int, default=6)
    p.add_argument("--period", type=int, default=48)
    opts = p.parse_args()
    pack(opts.track, opts.output, opts.width, opts.height, opts.inspection, opts.period)


if __name__ == "__main__":
    main()
