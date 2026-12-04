"""Import the archived Cloud and Human pose data into Pet Companion."""
import argparse
from pathlib import Path
import struct
import zlib

import numpy as np

from compact_pose_track import compact
from pack_pose_track import pack_arrays


CHARACTERS = {
    "cloud": ("idle", 7),
    "human": ("turn-seat", 8),
}


def import_track(source, output, clip_name, key_step, raw_output=False):
    magic, length, crc = struct.unpack_from("<4sII", source)
    raw = zlib.decompress(source[12:], -15)
    if magic != b"HCZ1" or len(raw) != length or zlib.crc32(raw) != crc:
        raise ValueError("Invalid HCZ character container")
    magic, version, _ = struct.unpack_from("<4sHH", raw)
    if (magic, version) != (b"HCA1", 3):
        raise ValueError("Expected HCA1 version 3")
    vertices, faces, keys, channels, groups, colors, poses, clips, presets, _, preset_rows = (
        struct.unpack_from("<11I", raw, 8))
    vertex_at, face_at, delta_at, scale_at, colors_at, groups_at, pose_at, clip_at, labels_at, preset_at = (
        struct.unpack_from("<10I", raw, 52))

    def table(at, dtype, shape):
        return np.frombuffer(raw, dtype, count=int(np.prod(shape)), offset=at).reshape(shape)

    labels = [raw[labels_at+12*i:labels_at+12*(i+1)].split(b"\0")[0] for i in range(presets)]
    happy = labels.index(b"HAPPY") if b"HAPPY" in labels else labels.index(b"SMILE")
    worried = labels.index(b"WORRIED")
    clips = [struct.unpack_from("<16sHHHH",raw,clip_at+24*i) for i in range(clips)]
    _, start, span, period, _ = next(c for c in clips if c[0].split(b"\0")[0]==clip_name.encode())
    source_poses = table(pose_at, "<u2", (poses,3))[start:start+span]
    vertex = table(vertex_at, "<u2", (vertices,6))
    base = vertex[:, :3].view("<i2").astype(np.int32)
    stride = (channels+31)//32*32
    delta = table(delta_at, "i1", (keys,stride))
    step = table(scale_at, "<u2", (channels,)).astype(np.int32)
    refs = vertex[:,3:]
    faces_data = table(face_at, "<u2", (faces,6))
    triangles = faces_data[:,:3]
    face_group = faces_data[:,4]&255
    group_mask, group_emote = table(groups_at,"<u2",(groups,2))[face_group].T
    color_table = table(colors_at,"<u2",(colors,keys))
    preset_colors = table(preset_at,"<u2",(preset_rows,presets))
    color_ref = faces_data[:,5]
    face_art = (color_ref&0x8000)!=0
    moving_color = (color_ref!=0)&~face_art

    def rgb_mix(a,b,weight):
        out = np.zeros(len(a),np.uint16)
        for shift,mask in ((11,31),(5,63),(0,31)):
            c,d = (a>>shift)&mask,(b>>shift)&mask
            out |= np.rint((c*(255-weight)+d*weight)/255).astype(np.uint16)<<shift
        return out

    def sample(frame,preset):
        a,b,blend = map(int,source_poses[frame])
        blend &= 255
        x = base+step[refs]*delta[a,refs]
        y = base+step[refs]*delta[b,refs]
        xyz = np.rint((x*(255-blend)+y*blend)/255).astype(np.int16)
        visible = ((group_mask>>preset)&1)!=0
        visible &= group_emote==0
        face_color = faces_data[:,3].copy()
        ci = color_ref[moving_color]
        face_color[moving_color] = rgb_mix(color_table[ci,a].astype(np.int32),
                                          color_table[ci,b].astype(np.int32),blend)
        face_color[face_art] = preset_colors[color_ref[face_art]&0x7fff,preset]
        return xyz,face_color,visible

    indices = sorted(set(range(0,span,key_step)) | {span-1})
    snapshots = [sample(0,p) for p in (happy,0,worried)]
    snapshots += [sample(i,0) for i in indices]
    vertices,colors,visible = map(np.asarray,zip(*snapshots))
    shown = visible.any(0)
    ref = np.unique(triangles[shown])
    renumber = np.zeros(vertices.shape[1],dtype=np.int32)
    renumber[ref] = np.arange(len(ref))
    timeline = [(i,i,0) for i in range(3)]
    for millis in range(0,(span-1)*period+1,48):
        frame=millis/period
        right=min(int(np.searchsorted(indices,frame,side="right")),len(indices)-1)
        left=right-1
        ratio=(frame-indices[left])/(indices[right]-indices[left])
        timeline.append((left+3,right+3,round(255*ratio)))
    pack_arrays(vertices[:,ref],renumber[triangles[shown]],visible[:,shown],colors[:,shown],
                np.asarray(timeline),output,135,94,3,48)
    if not raw_output:
        output.write_bytes(compact(output.read_bytes()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path,help="directory containing the original cloud.hcz and human.hcz")
    parser.add_argument("output",type=Path,nargs="?",default=Path(__file__).resolve().parent)
    parser.add_argument("--raw",action="store_true",help="emit uncompressed tracks for rendering verification")
    args=parser.parse_args()
    for name,(clip,step) in CHARACTERS.items():
        import_track((args.archive/f"{name}.hcz").read_bytes(),args.output/f"companion_{name}.aytrack",
                     clip,step,args.raw)
