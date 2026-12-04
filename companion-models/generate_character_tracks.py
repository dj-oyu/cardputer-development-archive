"""Author and bake the original Pet Companion characters in Blender."""
from pathlib import Path
import argparse
import math
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compact_pose_track import compact
from pack_pose_track import pack_arrays


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.colors = []
        self.parts = []

    def add(self, points, faces, rgb, name):
        start = len(self.vertices)
        self.parts.append((name,start,len(points)))
        self.vertices.extend(points)
        self.faces.extend(tuple(start + p for p in face) for face in faces)
        self.colors.extend([rgb] * len(faces))

    def rounded(self, center, size, color, *, tilt=0, sides=8, rings=4, power=1, name="Rounded form"):
        def shape(x):
            return math.copysign(abs(x)**power, x)

        points = [(0, -1, 0)]
        for ring in range(1, rings):
            lat = math.pi * (ring/rings - .5)
            for side in range(sides):
                az = side * math.tau / sides
                points.append((shape(math.cos(lat)*math.cos(az)), shape(math.sin(lat)),
                               shape(math.cos(lat)*math.sin(az))))
        points.append((0, 1, 0))

        faces = []
        for side in range(sides):
            following = (side + 1) % sides
            faces.append((0, 1+side, 1+following))
            for ring in range(rings-2):
                a, b = 1+ring*sides+side, 1+ring*sides+following
                faces.extend(((a, a+sides, b), (b, a+sides, b+sides)))
            faces.append((len(points)-1, 1+(rings-2)*sides+following, 1+(rings-2)*sides+side))

        cosine, sine = math.cos(tilt), math.sin(tilt)
        verts = []
        for x, y, z in points:
            x, y, z = x*size[0], y*size[1], z*size[2]
            verts.append((center[0]+x*cosine-y*sine, center[1]+x*sine+y*cosine, center[2]+z))
        self.add(verts, faces, color, name)

    def gem(self, center, size, color, *, name="Cut form"):
        x, y, z = center
        dx, dy, dz = size
        self.add([(x+dx,y,z), (x,y+dy,z), (x-dx,y,z), (x,y-dy,z),
                  (x,y,z+dz), (x,y,z-dz)],
                 [(4,i,(i+1)%4) for i in range(4)]+[(5,(i+1)%4,i) for i in range(4)], color,name)

    def stroke(self, points, widths, color, name):
        """A raised tapered ribbon with a central ridge and thin edge bevel."""
        vertices = []
        for (x,y,z), width in zip(points,widths):
            vertices.extend(((x-width,y,z),(x,y,z+width*.4),(x+width,y,z)))
        faces = []
        for row in range(len(points)-1):
            p=3*row
            faces.extend(((p,p+3,p+1),(p+1,p+3,p+4),(p+1,p+4,p+2),(p+2,p+4,p+5)))
        self.add(vertices,faces,color,name)


OWL_HEAD_CENTER=(0,1.54,.08)
OWL_HEAD_SIZE=(.703,.59,.516)


def owl_face_patch(mesh, center, size, color, name, offset, *, tilt=0,sides=12):
    """Lay the silhouette on the head surface instead of modelling a sphere."""
    hx,hy,hz=OWL_HEAD_CENTER
    sx,sy,sz=OWL_HEAD_SIZE
    cx,cy=center
    c,s=math.cos(tilt),math.sin(tilt)

    def surface(x,y):
        depth=math.sqrt(max(0,1-((x-hx)/sx)**2-((y-hy)/sy)**2))
        return x,y,hz+sz*depth+offset

    vertices=[surface(cx,cy)]
    for radius in (.56,1):
        for i in range(sides):
            a=i*math.tau/sides
            x,y=radius*size[0]*math.cos(a),radius*size[1]*math.sin(a)
            vertices.append(surface(cx+c*x-s*y,cy+s*x+c*y))
    faces=[]
    for i in range(sides):
        a,b=1+i,1+(i+1)%sides
        faces.extend(((0,a,b),(a,a+sides,b),(b,a+sides,b+sides)))
    mesh.add(vertices,faces,color,name)


def owl(mesh, swing, emotion, blink):
    brown, gold, cream = (151,91,73), (216,146,91), (250,219,165)
    umber, rust, amber = (96,57,58), (181,105,70), (229,167,81)
    mesh.rounded((0,.81,0), (.64,.72,.46), brown, sides=10, rings=5,name="Body")
    mesh.rounded((0,.79,.334), (.45,.54,.208), cream,sides=12,rings=5,name="Belly")
    for row,y in enumerate((.91,.68,.46)):
        offsets=(-.24,0,.24) if row<2 else (-.13,.13)
        for x in offsets:
            z=.525-abs(x)*.18-abs(y-.80)*.13
            mesh.stroke([(x-.045,y+.065,z),(x,y+.021,z+.016),(x+.035,y-.067,z-.006)],
                        [.012,.055,.007],(220,174,117),"V-shaped belly markings")
    for side in (-1,1):
        mesh.rounded((side*.27,.21,-.30), (.14,.36,.19), umber,tilt=-side*.25,rings=3,name="Tail feather")
        mesh.rounded((side*.30,.12,.19), (.17,.12,.18), rust,rings=3,name="Foot")
        for toe in (-1,0,1):
            mesh.rounded((side*.30+toe*.103,.105,.314-abs(toe)*.026), (.061,.073,.128),
                         amber,tilt=toe*.17,sides=6,rings=3,name="Toe")
        flap=.18*swing
        mesh.rounded((side*(.55+.12*flap),.84,.034), (.242,.53,.25), rust,
                     tilt=side*(.26+flap),sides=10,rings=4,name="Wing")
        for feather in range(4):
            x=side*(.48+feather*.064+flap*.35)
            y=.57+feather*.079
            mesh.rounded((x,y,.20+feather*.011), (.084,.27-feather*.024,.101),
                         (gold,rust,amber,gold)[feather],tilt=side*(.43+flap),
                         sides=6,rings=3,name="Flight feather")
        mesh.gem((side*.445,1.96,.05), (.212,.333,.18), brown,name="Ear tuft")
        mesh.gem((side*.476,2.047,.175), (.093,.185,.067),rust,name="Inner ear")
    mesh.rounded(OWL_HEAD_CENTER,OWL_HEAD_SIZE,brown,sides=16,rings=8,name="Head")
    for side in (-1,1):
        x=side*.269
        owl_face_patch(mesh,(x,1.554),(.267,.236),(216,161,111),"Feather mask edge",
                       .016,tilt=side*.18)
        owl_face_patch(mesh,(x-side*.012,1.55),(.239,.208),cream,"Feather mask",
                       .026,tilt=side*.18)
        eye_y=1.584+.016*emotion
        eye_tilt=side*.11*emotion
        owl_face_patch(mesh,(x,eye_y),(.128,.103*blink),(118,77,50),"Warm iris",
                       .047,tilt=eye_tilt,sides=14)
        owl_face_patch(mesh,(x+.012,eye_y+.005),(.099,.085*blink),(53,39,42),"Pupil",
                       .057,tilt=eye_tilt,sides=14)
        owl_face_patch(mesh,(x-.027,eye_y+.039*blink),(.028,.023*blink),
                       (252,231,192),"Catchlight",.066,sides=8)
        owl_face_patch(mesh,(x+side*.068,1.439),(.059,.025),(225,172,128),
                       "Cheek feathers",.041,tilt=side*.28,sides=8)
        owl_face_patch(mesh,(x,1.782+emotion*.027),(.141,.022),(169,106,71),
                       "Brow feather",.040,tilt=side*(.08+emotion*.18),sides=10)
    mesh.gem((0,1.414,.661), (.121,.113,.102), rust,name="Lower bill")
    mesh.gem((0,1.445,.702), (.115,.102,.118), (247,172,70),name="Upper bill")


def robot(mesh, swing, emotion, blink):
    shell, edge, screen = (111,192,207), (55,92,130), (25,38,59)
    light, accent, gasket = (155,255,222), (252,156,90), (33,61,84)
    mesh.rounded((0,.69,0), (.59,.52,.371), edge,power=.56,sides=12,rings=5,name="Chassis")
    mesh.rounded((0,.74,.253), (.43,.345,.149), shell,power=.60,sides=12,rings=5,name="Chest panel")
    mesh.rounded((0,.76,.392), (.205,.188,.040), gasket,sides=10,rings=3,name="Core recess")
    mesh.gem((0,.76,.439), (.135,.123,.030), accent,name="Power core")
    mesh.gem((0,.785,.463), (.049,.046,.012), (255,222,157),name="Core reflection")
    for side in (-1,1):
        mesh.rounded((side*.32,.105,.12), (.278,.107,.311), gasket,power=.6,rings=3,name="Rubber sole")
        mesh.rounded((side*.32,.218,.121), (.253,.129,.288), edge,power=.55,rings=4,name="Boot shell")
        mesh.rounded((side*.32,.23,.293), (.174,.087,.139), shell,power=.62,rings=3,name="Toe cap")
        arm=side*(.65+.10*swing)
        mesh.rounded((side*.53,.912,.02), (.174,.17,.198), gasket,sides=10,rings=3,name="Shoulder pivot")
        mesh.rounded((arm,.69,.017), (.184,.272,.213), shell,
                     tilt=side*(.25+.31*swing),sides=10,rings=4,power=.59,name="Arm shell")
        mesh.rounded((arm+side*.04,.442,.028), (.138,.164,.169), edge,
                     tilt=side*(.21+.30*swing),sides=8,rings=3,power=.64,name="Gripper")
        mesh.rounded((side*.56,1.65,.029), (.268,.254,.247), edge,power=.55,
                     sides=10,rings=4,name="Side module")
        mesh.rounded((side*.73,1.65,.153), (.114,.157,.166), gasket,
                     sides=8,rings=3,name="Ear cup")
        mesh.rounded((side*.759,1.65,.299), (.071,.065,.031), accent,
                     sides=8,rings=3,name="Ear fastener")
        for i in range(2):
            mesh.rounded((side*(.26+i*.068),.821,.378-i*.013),(.022,.045,.012),
                         light if i==0 else gasket,sides=6,rings=2,name="Status lights")
    mesh.rounded((0,1.203,0), (.264,.151,.241), gasket,sides=10,rings=3,name="Neck gasket")
    mesh.rounded((0,1.655,-.005), (.758,.481,.43),shell,power=.48,
                 sides=16,rings=6,name="Head housing")
    mesh.rounded((0,1.622,.321), (.677,.362,.168),edge,power=.48,
                 sides=16,rings=6,name="Bezel")
    mesh.rounded((0,1.616,.377), (.600,.304,.132),screen,power=.50,
                 sides=16,rings=6,name="Inset glass")
    mesh.stroke([(-.45,1.85,.459),(-.35,1.834,.495),(-.21,1.818,.507)],
                [.009,.020,.012],(70,111,132),"Glass reflection")
    for side in (-1,1):
        mesh.rounded((side*.265,1.662,.504), (.094,.112*blink,.035),light,
                     tilt=side*.22*emotion,sides=8,rings=3,power=.52,name="Display eye")
        mesh.rounded((side*.392,1.510,.486), (.055,.033,.022),(101,165,164),
                     sides=6,rings=2,name="Display cheek")
    for x in (-.08,0,.08):
        mesh.rounded((x,1.47+emotion*(abs(x)*.66-.02),.50), (.047,.028,.02),
                     light,sides=6,rings=2,name="Display mouth")
    mesh.rounded((.089,2.067,-.048),(.132,.096,.111),gasket,
                 sides=8,rings=3,name="Antenna base")
    mesh.rounded((.13+swing*.055,2.139,-.06), (.047,.15,.049),edge,
                 tilt=-.35+swing*.18,sides=8,rings=3,name="Antenna stem")
    mesh.rounded((.20+swing*.09,2.279,-.06),(.115,.103,.105),accent,
                 sides=10,rings=4,name="Antenna lamp")


def scene(vertices, faces, palette, phase):
    yaw = .25*math.sin(phase)+.11
    c, s = math.cos(yaw), math.sin(yaw)
    x, y, z = vertices.T
    vx, vz = c*x+s*z, -s*x+c*z
    # An elevated orthographic camera shows the shoulders and forehead.
    vy = .985*y-.174*vz
    depth = .174*y+.985*vz
    points = np.column_stack((vx, -vy+.055*math.cos(phase), depth))
    v = np.column_stack((vx, vy, depth))[faces]
    normals = np.cross(v[:,1]-v[:,0], v[:,2]-v[:,0])
    normals /= np.linalg.norm(normals, axis=1)[:,None]
    light = np.clip(.57 + .43*np.abs(normals @ [.39,-.66,-.64]), .57, 1)
    colors = np.clip(palette * light[:,None], 0, 255).astype(np.uint16)
    rgb565 = ((colors[:,0]>>3)<<11) | ((colors[:,1]>>2)<<5) | (colors[:,2]>>3)
    return np.rint(points*800).astype(np.int16), faces, rgb565


def blender_coordinates(points):
    return [(x,-z,y) for x,y,z in points]


def linear_channel(value):
    srgb=value/255
    return srgb/12.92 if srgb<=.04045 else ((srgb+.055)/1.055)**2.4


def srgb_channel(value):
    return round(255*(12.92*value if value<=.0031308 else 1.055*value**(1/2.4)-.055))


POSE_NAMES=["Joy","Neutral","Concern"]+[f"Idle {i+1}" for i in range(8)]
POSE_FRAMES=[1,9,17]+[25+8*i for i in range(8)]


def edit_model(name, meshes, destination):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    neutral=meshes[1]
    data=bpy.data.meshes.new(name)
    data.from_pydata(blender_coordinates(neutral.vertices),[],neutral.faces)
    data.update()
    model=bpy.data.objects.new(name,data)
    stage=bpy.context.scene
    stage.collection.objects.link(model)
    materials={}
    for polygon,rgb in zip(data.polygons,neutral.colors):
        if rgb not in materials:
            mat=bpy.data.materials.new("Color %02X%02X%02X"%rgb)
            mat.diffuse_color=(*map(linear_channel,rgb),1)
            materials[rgb]=len(data.materials)
            data.materials.append(mat)
        polygon.material_index=materials[rgb]
        polygon.use_smooth=True
    for label,start,size in neutral.parts:
        group=model.vertex_groups.get(label) or model.vertex_groups.new(name=label)
        group.add(list(range(start,start+size)),1.0,"REPLACE")
    model.shape_key_add(name="Neutral basis")
    frames=POSE_FRAMES
    loop_frame=frames[-1]+8
    for i,(label,mesh) in enumerate(zip(POSE_NAMES,meshes)):
        if mesh.faces!=neutral.faces:
            raise ValueError("Pose topology changed")
        key=model.shape_key_add(name=label)
        key.data.foreach_set("co",np.asarray(blender_coordinates(mesh.vertices),dtype=np.float32).ravel())
        for j,frame in enumerate(frames+[loop_frame]):
            key.value=float(i==(3 if j==len(frames) else j))
            key.keyframe_insert(data_path="value",frame=frame)
        stage.timeline_markers.new(label,frame=frames[i])
    for curve in model.data.shape_keys.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation="LINEAR"

    camera=bpy.data.objects.new("Companion framing",bpy.data.cameras.new("Companion framing"))
    stage.collection.objects.link(camera)
    camera.location=(1.35,-6,2.38)
    camera.rotation_euler=(Vector((0,0,1.15))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=3.15
    stage.camera=camera
    stage.frame_end=loop_frame
    stage.render.engine="BLENDER_WORKBENCH"
    stage.display.shading.color_type="MATERIAL"
    stage.render.resolution_x,stage.render.resolution_y=640,520
    stage.render.resolution_percentage=100
    bpy.context.view_layer.objects.active=model
    model.select_set(True)
    stage.frame_set(frames[3])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.shading.color_type="MATERIAL"
                area.spaces.active.region_3d.view_perspective="CAMERA"
    destination.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)


def read_poses(name):
    stage=bpy.context.scene
    model=bpy.data.objects[name]
    poses=[]
    faces,palette=None,None
    for frame in POSE_FRAMES:
        stage.frame_set(frame)
        evaluated=model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        evaluated.calc_loop_triangles()
        current_faces=np.asarray([tri.vertices[:] for tri in evaluated.loop_triangles])
        if faces is None:
            faces=current_faces
            material_colors=[tuple(srgb_channel(v) for v in mat.diffuse_color[:3]) for mat in evaluated.materials]
            palette=np.asarray([material_colors[tri.material_index] for tri in evaluated.loop_triangles])
        elif not np.array_equal(faces,current_faces):
            raise ValueError("The editable model's evaluated topology changes between poses")
        value=np.zeros(3*len(evaluated.vertices),dtype=np.float32)
        evaluated.vertices.foreach_get("co",value)
        x,z,y=value.reshape(-1,3).T
        poses.append(np.column_stack((x,y,-z)).astype(np.float64))
    return poses,faces,palette


def export(build, output, models, from_models):
    phases=[(.35,1,1),(0,0,1),(-.4,-1,.56)]
    phases += [(i*math.tau/8,0,.24 if i==5 else 1) for i in range(8)]
    name=build.__name__.title()
    source=models/f"{build.__name__}.blend"
    if from_models:
        bpy.ops.wm.open_mainfile(filepath=str(source.resolve()),use_scripts=False)
    else:
        meshes=[]
        for phase,emotion,blink in phases:
            mesh=Mesh()
            build(mesh,math.sin(phase),emotion,blink)
            meshes.append(mesh)
        edit_model(name,meshes,source)
    positions,faces,palette=read_poses(name)
    geometry,_,colors=zip(*(scene(v,faces,palette,phase) for v,(phase,_,_) in zip(positions,phases)))
    loop_keys, first_key, samples_per_key = 8, 3, 8
    poses = [(key,key,0) for key in range(first_key)]
    for interval in range(loop_keys):
        a, b = first_key+interval, first_key+(interval+1)%loop_keys
        poses.extend((a,b,round(j*255/samples_per_key)) for j in range(samples_per_key))
    pack_arrays(np.asarray(geometry), faces, np.ones_like(colors,dtype=bool),
                np.asarray(colors), np.asarray(poses), output, 135, 94, first_key, 48)
    output.write_bytes(compact(output.read_bytes()))


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=folder)
    parser.add_argument("--models",type=Path,default=folder/"models")
    parser.add_argument("--from-models",action="store_true",help="rebake the edited Blender sources in place")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    for build in (owl, robot):
        export(build,args.output/f"companion_{build.__name__}.aytrack",args.models,args.from_models)
