# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).
# Copyright (C) 2026 Mendbox Studio
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fog box fitting, the one volume material for EEVEE and Cycles, render quality, the sun helper, removal.

No operators and no properties here: every function takes plain values, so the tests call them directly.
Everything Mistwright creates carries the TAG custom property and is put into one collection. The user may
move our objects out of it or delete the collection: adopt_strays() and remove_all() go by the property."""
import math
import platform
import sys

import bmesh
import bpy
from mathutils import Vector

COLL_NAME = "Mistwright Lite"
BOX_NAME = "Mistwright Lite Fog"
MAT_NAME = "Mistwright Lite Fog"
SUN_NAME = "Mistwright Lite Sun"
TAG = "mistwright_lite"       # custom property on every datablock we create
KIND_FOG, KIND_SUN = "FOG", "SUN"
KINDS = (KIND_FOG, KIND_SUN)

# EEVEE renders the same density brighter than Cycles (measured, see tests/calibrate.py). The EEVEE material
# output gets the density multiplied by this, the Cycles output gets it as it is.
EEVEE_DENSITY_GAIN = 1.0

SUN_DISTANCE = 10.0         # metres from the target to the sun object (only for the viewport, a sun has no position)
DEFAULT_FAR = 50.0          # camera fit depth when the scene has no meshes
REFERENCE_DEPTH = 15.0      # metres; see density_scale


# ---------------------------------------------------------------- ownership

def find_collection(scene):
    """Our collection in this scene, or None."""
    for coll in scene.collection.children_recursive:
        if coll.get(TAG):
            return coll
    return None


def ensure_collection(scene):
    coll = find_collection(scene)
    if coll is None:
        coll = bpy.data.collections.new(COLL_NAME)
        coll[TAG] = True
        scene.collection.children.link(coll)
    return coll


def _find_kind(scene, kind):
    coll = find_collection(scene)
    if coll is not None:
        for ob in coll.all_objects:  # also in a collection the user nested in ours
            if ob.get(TAG) == kind:
                return ob
    return None


def find_fog(scene):
    return _find_kind(scene, KIND_FOG)


def find_sun(scene):
    return _find_kind(scene, KIND_SUN)


def fog_material(fog_ob):
    if fog_ob is None or not fog_ob.material_slots:
        return None
    mat = fog_ob.material_slots[0].material
    return mat if mat is not None and mat.get(TAG) else None


def is_ours(ob):
    return ob.get(TAG) in KINDS


FULL_TAG = "mistwright"     # the ownership tag of the full version


def is_fog_helper(ob):
    """Ours, or an object the full Mistwright made."""
    return is_ours(ob) or ob.get(FULL_TAG) is not None


def owned_objects(scene):
    """Every object of ours in the scene, in our collection or not. Walks all objects: for operators only."""
    return [ob for ob in scene.objects if is_ours(ob)]


def adopt_strays(scene):
    """Put our objects that are outside our collection back into it (making the collection when it is gone).
    The user can drag the fog to another collection, or delete our collection and keep its objects; without
    this the next Add Fog would make a second fog box. Returns the number of objects moved."""
    strays = owned_objects(scene)
    coll = find_collection(scene)
    if coll is not None:
        inside = [coll, *coll.children_recursive]
        strays = [ob for ob in strays if not any(c in inside for c in ob.users_collection)]
    strays = [ob for ob in strays if ob.library is None]
    if not strays:
        return 0
    coll = ensure_collection(scene)
    scene_colls = [scene.collection, *scene.collection.children_recursive]
    for ob in strays:
        for c in ob.users_collection:
            if c in scene_colls:
                c.objects.unlink(ob)
        coll.objects.link(ob)
    return len(strays)


def _remove_object(ob):
    """Delete one of our objects, and its data and materials when they are ours and nothing else uses them.
    A mesh or a material of the user's that was put on our object is left alone."""
    data = ob.data
    mats = [s.material for s in ob.material_slots if s.material is not None]
    bpy.data.objects.remove(ob, do_unlink=True)
    if data is not None and data.get(TAG) and data.users == 0:
        if isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)
        elif isinstance(data, bpy.types.Light):
            bpy.data.lights.remove(data)
    for mat in mats:
        if mat.get(TAG) and mat.users == 0:
            bpy.data.materials.remove(mat)


def remove_all(scene):
    """Delete the fog, the sun, their data and the collection. Our objects are found by their
    property, so the ones the user moved to another collection go too. Objects and collections the user put
    into our collection are moved back to the scene collection, never deleted. Returns the number of objects
    removed."""
    removed = 0
    for ob in owned_objects(scene):
        _remove_object(ob)
        removed += 1
    coll = find_collection(scene)
    if coll is not None:
        for ob in list(coll.objects):
            if scene.collection not in ob.users_collection:
                scene.collection.objects.link(ob)
            coll.objects.unlink(ob)
        for child in list(coll.children):
            if child not in list(scene.collection.children):  # the user may have linked it there as well
                scene.collection.children.link(child)
            coll.children.unlink(child)
        bpy.data.collections.remove(coll)
    purge_orphans()
    return removed


def purge_orphans():
    """Delete our meshes, lights and materials that nothing uses any more, for example after the user deleted
    the fog box by hand."""
    for blocks in (bpy.data.meshes, bpy.data.lights, bpy.data.materials):
        for block in list(blocks):
            if block.get(TAG) and block.users == 0:
                blocks.remove(block)


# ---------------------------------------------------------------- bounds and fitting

_BOUND_TYPES = {"MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "POINTCLOUD", "CURVES"}


def _measured(scene, depsgraph):
    """(bound box, world matrix) of everything visible that has a size, except our own objects.
    With a depsgraph the evaluated objects are measured, instances included: collection instances (linked
    assets), Geometry Nodes scatter and particle instances have no size of their own in scene.objects."""
    if depsgraph is None:
        for ob in scene.objects:
            if ob.type in _BOUND_TYPES and not is_fog_helper(ob) and not ob.hide_render and ob.visible_get():
                yield ob.bound_box, ob.matrix_world
        return
    for inst in depsgraph.object_instances:
        ob = inst.object
        if ob.type not in _BOUND_TYPES:
            continue
        source = ob.original
        if is_fog_helper(source) or source.hide_render:
            continue
        if inst.is_instance:
            maker = inst.parent.original if inst.parent is not None else None
            if maker is not None and (is_fog_helper(maker) or maker.hide_render or not maker.visible_get()):
                continue
        elif not source.visible_get():
            continue
        yield ob.bound_box, inst.matrix_world


def _context_depsgraph(scene):
    """The evaluated depsgraph of the scene when it is the one on screen, else None."""
    context = bpy.context
    if getattr(context, "scene", None) != scene or getattr(context, "view_layer", None) is None:
        return None
    return context.evaluated_depsgraph_get()


def scene_bounds(scene, depsgraph=None):
    """World box (lo, hi) around all visible geometry except our own. None when there is none.
    depsgraph None: the one of the context is used when the scene is on screen."""
    if depsgraph is None:
        depsgraph = _context_depsgraph(scene)
    inf = math.inf
    lx = ly = lz = inf
    hx = hy = hz = -inf
    for box, matrix in _measured(scene, depsgraph):
        for corner in box:
            x, y, z = matrix @ Vector(corner)
            lx, ly, lz = min(lx, x), min(ly, y), min(lz, z)
            hx, hy, hz = max(hx, x), max(hy, y), max(hz, z)
    if lx == inf:
        return None
    return Vector((lx, ly, lz)), Vector((hx, hy, hz))


def frustum_points(scene, cam_ob, near, far):
    """The 8 world-space corners of the camera view volume between near and far (perspective and ortho)."""
    cam = cam_ob.data
    frame = [Vector(v) for v in cam.view_frame(scene=scene)]
    # view_frame is in camera space without the object scale; use a scale-free matrix so a scaled camera fits too
    loc, rot, _scale = cam_ob.matrix_world.decompose()
    points = []
    for depth in (near, far):
        for v in frame:
            if cam.type == "ORTHO":
                q = Vector((v.x, v.y, -depth))
            else:
                q = v * (depth / abs(v.z))
            points.append(loc + rot @ q)
    return points


def _box_corners(lo, hi):
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def fit_box(scene, mode="CAMERA", max_distance=100.0, pad=0.02, depsgraph=None):
    """Where the fog box goes. Returns (center, half_size, floor_z).
    SCENE: the box around all visible geometry.
    CAMERA: the box around what the camera sees (from clip start to the farthest scene corner, at most
    max_distance), cut down to the scene box, so a room keeps the fog inside its walls and a street scene
    gets fog only where the camera looks.
    floor_z is the height where the height falloff starts: the bottom of the scene, or of the box."""
    bounds = scene_bounds(scene, depsgraph)
    if mode == "CAMERA":
        cam_ob = scene.camera
        if cam_ob is None or cam_ob.type != "CAMERA":
            raise RuntimeError("The scene has no active camera")
        cam_pos = cam_ob.matrix_world.translation
        far = DEFAULT_FAR
        if bounds:
            far = max((c - cam_pos).length for c in _box_corners(*bounds))
        far = min(far, max_distance, cam_ob.data.clip_end)
        near = min(cam_ob.data.clip_start, far * 0.5)
        points = frustum_points(scene, cam_ob, near, far)
        lo = Vector([min(p[i] for p in points) for i in range(3)])
        hi = Vector([max(p[i] for p in points) for i in range(3)])
        if bounds:
            clip_lo = Vector(map(max, lo, bounds[0]))
            clip_hi = Vector(map(min, hi, bounds[1]))
            if all(h - l > 1e-4 for l, h in zip(clip_lo, clip_hi)):
                lo, hi = clip_lo, clip_hi
            # else: the camera looks away from everything; keep the plain view box
    else:
        if bounds is None:
            raise RuntimeError("The scene has no visible objects to fit the fog to")
        lo, hi = bounds[0].copy(), bounds[1].copy()
    floor_z = bounds[0].z if bounds else lo.z
    size = hi - lo
    lo = lo - size * pad
    hi = hi + size * pad
    center = (lo + hi) / 2
    half = Vector([max(h, 0.01) for h in (hi - lo) / 2])
    return center, half, floor_z


def fog_depth(scene, center, half):
    """How deep the fog is for the viewer: from the camera to the farthest corner of the box, or the box
    diagonal when the scene has no camera."""
    lo, hi = center - half, center + half
    cam = scene.camera
    if cam is not None and cam.type == "CAMERA":
        cam_pos = cam.matrix_world.translation
        return max((c - cam_pos).length for c in _box_corners(lo, hi))
    return (hi - lo).length


def density_scale(depth):
    """The Density setting is the fog thickness in a REFERENCE_DEPTH deep scene. A deeper box gets a lower
    density per metre and a small one a higher, so one preset looks the same in a room and in a street."""
    return min(max(REFERENCE_DEPTH / max(depth, 1e-3), 0.02), 20.0)


# ---------------------------------------------------------------- material

# Value nodes of the material, each named "mw_<key>". The scene properties are written into them.
MATERIAL_PARAMS = {
    "density": 0.08,        # density at the floor
    "floor_z": 0.0,         # world height where the falloff starts
    "falloff": 3.0,         # metres for the density to drop to 1/e above the floor
    "noise_scale": 2.0,     # metres per noise blob
    "noise_amount": 0.6,    # 0 = even fog, 1 = full noise
    "noise_contrast": 0.5,  # 0 soft .. 1 hard blobs
    "churn": 0.5,           # how fast the noise changes shape, per second
    "wind_x": 0.0,          # drift, metres per second
    "wind_y": 0.0,
    "wind_z": 0.0,
    "anisotropy": 0.4,      # forward scattering: makes shafts glow towards the light
    "edge_fade": 0.15,      # part of the box that fades out at its sides
}
DEFAULT_COLOR = (0.85, 0.88, 0.92)


def _value(nt, key, x, y, value=None):
    """A Value node named mw_<key>; its default comes from MATERIAL_PARAMS unless value is given."""
    node = nt.nodes.new("ShaderNodeValue")
    node.name = node.label = "mw_" + key
    node.outputs[0].default_value = MATERIAL_PARAMS[key] if value is None else value
    node.location = (x, y)
    return node.outputs[0]


def _math(nt, op, a, b=None, x=0, y=0, c=None):
    """A Math node; a, b, c are sockets or numbers."""
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    node.location = (x, y)
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            node.inputs[i].default_value = v
        else:
            nt.links.new(v, node.inputs[i])
    return node.outputs[0]


def _map_range(nt, value, x, y):
    node = nt.nodes.new("ShaderNodeMapRange")
    node.location = (x, y)
    node.clamp = True
    node.interpolation_type = "SMOOTHSTEP"
    nt.links.new(value, node.inputs["Value"])
    return node


def _new_material(name):
    mat = bpy.data.materials.new(name)
    mat[TAG] = True
    if hasattr(mat, "use_nodes") and not mat.node_tree:  # always on (and deprecated) from Blender 5
        mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def _time_node(nt, x, y):
    """Time in seconds. Always 0 in Lite: the fog stands still (wind and churn are in the full version)."""
    node = nt.nodes.new("ShaderNodeValue")
    node.name = node.label = "mw_time"
    node.location = (x, y)
    return node.outputs[0]


def _volume_outputs(nt, density, color, anisotropy, x):
    """Two Principled Volumes and two material outputs: Cycles gets the density as it is, EEVEE gets it
    times the calibration gain."""
    gain = nt.nodes.new("ShaderNodeValue")
    gain.name = gain.label = "mw_eevee_gain"
    gain.location = (x, 400)
    gain.outputs[0].default_value = EEVEE_DENSITY_GAIN
    per_engine = (("CYCLES", density, 0), ("EEVEE", _math(nt, "MULTIPLY", density, gain.outputs[0], x + 200, 350), 350))
    for target, dens, y in per_engine:
        volume = nt.nodes.new("ShaderNodeVolumePrincipled")
        volume.name = "mw_volume_" + target.lower()
        volume.location = (x + 400, y)
        nt.links.new(color, volume.inputs["Color"])
        nt.links.new(dens, volume.inputs["Density"])
        nt.links.new(anisotropy, volume.inputs["Anisotropy"])
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.name = "mw_output_" + target.lower()
        out.label = target.title() + " output"
        out.target = target
        out.location = (x + 700, y)
        nt.links.new(volume.outputs[0], out.inputs["Volume"])


def build_material(fps=24.0):
    """The fog material: density = density * height falloff * animated noise * side fade.
    Only nodes that EEVEE (4.2 and later) and Cycles evaluate the same way inside a volume. Two outputs:
    the EEVEE one gets the calibrated density, so both engines give the same brightness."""
    mat = _new_material(MAT_NAME)
    nt = mat.node_tree
    link = nt.links.new

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    geo.location = (-1100, 200)
    position = geo.outputs["Position"]

    # height falloff: exp(-max(z - floor, 0) / falloff)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-900, 350)
    link(position, sep.inputs[0])
    height = _math(nt, "SUBTRACT", sep.outputs["Z"], _value(nt, "floor_z", -900, 500), -700, 400)
    height = _math(nt, "MAXIMUM", height, 0.0, -550, 400)
    height = _math(nt, "DIVIDE", height, _value(nt, "falloff", -700, 550), -400, 400)
    height_factor = _math(nt, "EXPONENT", _math(nt, "MULTIPLY", height, -1.0, -250, 400), None, -100, 400)

    seconds = _time_node(nt, -1100, -350)

    # animated noise with wind drift: noise(position - wind * time), 4D noise W = churn * time
    wind = nt.nodes.new("ShaderNodeCombineXYZ")
    wind.location = (-900, 0)
    for i, axis in enumerate("xyz"):
        link(_value(nt, "wind_" + axis, -1100, -50 - 80 * i), wind.inputs[i])
    drift = nt.nodes.new("ShaderNodeVectorMath")
    drift.operation = "SCALE"
    drift.location = (-700, 0)
    link(wind.outputs[0], drift.inputs[0])
    link(seconds, drift.inputs["Scale"])
    moved = nt.nodes.new("ShaderNodeVectorMath")
    moved.operation = "SUBTRACT"
    moved.location = (-550, 100)
    link(position, moved.inputs[0])
    link(drift.outputs[0], moved.inputs[1])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.name = "mw_noise"
    noise.noise_dimensions = "4D"
    noise.location = (-350, 100)
    noise.inputs["Detail"].default_value = 3.0
    link(moved.outputs[0], noise.inputs["Vector"])
    link(_math(nt, "DIVIDE", 1.0, _value(nt, "noise_scale", -700, -200), -500, -200), noise.inputs["Scale"])
    link(_math(nt, "MULTIPLY", seconds, _value(nt, "churn", -700, -350), -500, -350), noise.inputs["W"])
    # contrast: stretch noise [0.5 - w, 0.5 + w] to [0, 1]; w shrinks as the contrast grows
    width = _math(nt, "SUBTRACT", 0.5, _math(nt, "MULTIPLY", _value(nt, "noise_contrast", -350, -250), 0.4,
                                              -150, -250), 0, -250)
    shaped = _map_range(nt, noise.outputs["Fac"], 250, 100)
    link(_math(nt, "SUBTRACT", 0.5, width, 150, -150), shaped.inputs["From Min"])
    link(_math(nt, "ADD", 0.5, width, 150, -300), shaped.inputs["From Max"])
    # noise factor = shaped * amount + (1 - amount)
    amount = _value(nt, "noise_amount", 250, -250)
    noise_factor = _math(nt, "MULTIPLY_ADD", shaped.outputs[0], amount, 500, 100,
                         c=_math(nt, "SUBTRACT", 1.0, amount, 400, -250))

    # side fade in box space, so the sides of the box never show as walls (the floor and top are left alone)
    coords = nt.nodes.new("ShaderNodeTexCoord")
    coords.location = (-1100, -650)
    absolute = nt.nodes.new("ShaderNodeVectorMath")
    absolute.operation = "ABSOLUTE"
    absolute.location = (-900, -650)
    link(coords.outputs["Object"], absolute.inputs[0])
    sep_box = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_box.location = (-700, -650)
    link(absolute.outputs[0], sep_box.inputs[0])
    to_side = _math(nt, "MAXIMUM", sep_box.outputs["X"], sep_box.outputs["Y"], -500, -650)
    fade = _map_range(nt, to_side, -150, -650)
    # never exactly 0: a map range from 1 to 1 would give no fog at all
    fade_width = _math(nt, "MAXIMUM", _value(nt, "edge_fade", -650, -800), 0.001, -500, -800)
    link(_math(nt, "SUBTRACT", 1.0, fade_width, -350, -800), fade.inputs["From Min"])
    fade.inputs["From Max"].default_value = 1.0
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0

    density = _math(nt, "MULTIPLY", _value(nt, "density", 500, 400), height_factor, 700, 350)
    density = _math(nt, "MULTIPLY", density, noise_factor, 850, 250)
    density = _math(nt, "MULTIPLY", density, fade.outputs[0], 1000, 150)

    color = nt.nodes.new("ShaderNodeRGB")
    color.name = color.label = "mw_color"
    color.location = (1000, -100)
    color.outputs[0].default_value = (*DEFAULT_COLOR, 1.0)
    anisotropy = _value(nt, "anisotropy", 1000, -300)

    _volume_outputs(nt, density, color.outputs[0], anisotropy, 1000)
    return mat


def set_params(mat, color=None, **values):
    """Write parameter values (keys of MATERIAL_PARAMS, plus color) into the material. A node the user has
    deleted from the material is skipped: the other sliders keep working."""
    nodes = mat.node_tree.nodes
    if color is not None:
        values["color"] = (*color[:3], 1.0)
    for key, value in values.items():
        node = nodes.get("mw_" + key)
        if node is not None and node.outputs:
            node.outputs[0].default_value = value


def get_params(mat):
    nodes = mat.node_tree.nodes
    out = {key: nodes["mw_" + key].outputs[0].default_value for key in MATERIAL_PARAMS}
    out["color"] = tuple(nodes["mw_color"].outputs[0].default_value[:3])
    return out


# ---------------------------------------------------------------- fog object

def add_fog(scene, mode="CAMERA", max_distance=100.0, depsgraph=None):
    """Create the fog box, or re-fit the one that exists (its material is kept). Returns (object, floor_z).
    The object stores the fit mode ("mw_fit") and the density scale for its depth ("mw_density_scale")."""
    center, half, floor_z = fit_box(scene, mode, max_distance, depsgraph=depsgraph)
    adopt_strays(scene)
    ob = find_fog(scene)
    if ob is None:
        mesh = bpy.data.meshes.new(BOX_NAME)
        mesh[TAG] = True
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)  # -1 .. 1, sized by the object scale
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(BOX_NAME, mesh)
        ob[TAG] = KIND_FOG
        ob.display_type = "WIRE"  # see through it in the viewport; the volume still renders
        ensure_collection(scene).objects.link(ob)
    if fog_material(ob) is None:
        ob.data.materials.clear()
        ob.data.materials.append(build_material(scene.render.fps / scene.render.fps_base))
    ob["mw_fit"] = mode
    ob["mw_density_scale"] = density_scale(fog_depth(scene, center, half))
    ob.location = center
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = half
    return ob, floor_z


# ---------------------------------------------------------------- sun helper

def sun_direction(elevation, azimuth):
    """Unit vector from the scene towards the sun. Angles in radians; azimuth 0 = +X, counter-clockwise."""
    return Vector((math.cos(elevation) * math.cos(azimuth), math.cos(elevation) * math.sin(azimuth),
                   math.sin(elevation)))


def aim_sun(scene, target=None, elevation=math.radians(35), azimuth=math.radians(200), strength=6.0,
            angle=math.radians(0.5), color=(1.0, 1.0, 1.0)):
    """Create our sun, or update it, so its rays come from (azimuth, elevation) and pass through target.
    target None keeps the stored target. A small angle gives crisp shafts."""
    ob = find_sun(scene)
    if ob is None and adopt_strays(scene):
        ob = find_sun(scene)
    if ob is None:
        light = bpy.data.lights.new(SUN_NAME, "SUN")
        light[TAG] = True
        ob = bpy.data.objects.new(SUN_NAME, light)
        ob[TAG] = KIND_SUN
        ob["mw_target"] = (0.0, 0.0, 0.0)
        ensure_collection(scene).objects.link(ob)
    if target is not None:
        ob["mw_target"] = tuple(target)
    light = ob.data
    light.energy = strength
    light.angle = angle
    light.color = color[:3]
    if hasattr(light, "volume_factor"):
        light.volume_factor = 1.0
    if hasattr(light, "use_shadow"):
        light.use_shadow = True
    to_sun = sun_direction(elevation, azimuth)
    ob.location = Vector(ob["mw_target"]) + to_sun * SUN_DISTANCE
    ob.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    return ob


def direction_angles(to_sun):
    """(elevation, azimuth) in radians of a vector that points towards the sun; azimuth in 0 .. 2 pi."""
    v = Vector(to_sun).normalized()
    return math.asin(max(-1.0, min(1.0, v.z))), math.atan2(v.y, v.x) % (2 * math.pi)


def camera_heading(scene):
    """Compass angle the active camera looks along (as an azimuth), or None without a camera."""
    cam = scene.camera
    if cam is None:
        return None
    forward = cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    if Vector((forward.x, forward.y)).length < 1e-4:
        return None  # looks straight up or down
    return math.atan2(forward.y, forward.x)


def _sunlit(scene, depsgraph, point, to_sun, reach):
    """True when nothing but our own objects stands between the point and the sun."""
    origin = Vector(point)
    for _ in range(8):
        hit, location, _normal, _index, ob, _matrix = scene.ray_cast(depsgraph, origin, to_sun, distance=reach)
        if not hit:
            return True
        if ob is None or not is_fog_helper(ob.original):
            return False
        origin = location + to_sun * 1e-3  # through our fog box
    return False


SUN_SIDE = math.radians(50)     # a new sun stands this far to the side of where the camera looks: light from
                                # the front and the side makes the shafts glow and gives the objects a rim
SUN_STEPS = 24                  # directions tried around the compass
SUN_ELEVATIONS = (55.0, 75.0)   # degrees, tried when no direction lets light in at the preset's elevation


def pick_sun_direction(scene, depsgraph, lo, hi, elevation, fallback_azimuth):
    """Where a NEW sun should stand so that its light reaches the fog between lo and hi: (elevation, azimuth).
    Wanted is the front right of the camera (else the front left). In an open scene that is the answer; in a
    room it would shine on a wall, so directions around the compass are tried with rays from points in the
    fog, and the one nearest to the wanted direction that lights the fog wins: the sun finds the window.
    Returns the given elevation and the wanted azimuth when no light gets in anywhere, or without a depsgraph."""
    heading = camera_heading(scene)
    wanted = fallback_azimuth if heading is None else heading - SUN_SIDE
    if depsgraph is None:
        return elevation, wanted % (2 * math.pi)
    size = hi - lo
    points = [Vector((lo.x + size.x * fx, lo.y + size.y * fy, lo.z + size.z * fz))
              for fx in (0.2, 0.4, 0.6, 0.8) for fy in (0.2, 0.4, 0.6, 0.8) for fz in (0.15, 0.5)]
    reach = max(size.length * 4.0, 100.0)
    step = 2 * math.pi / SUN_STEPS
    offsets = sorted(range(-SUN_STEPS // 2 + 1, SUN_STEPS // 2 + 1), key=lambda k: (abs(k), k))
    if heading is not None:  # the front left comes right after the front right
        left = round(2 * SUN_SIDE / step)
        offsets = [0, left] + [k for k in offsets if k not in (0, left)]
    try:
        for elev in (elevation, *(math.radians(e) for e in SUN_ELEVATIONS if math.radians(e) > elevation)):
            lit = [sum(_sunlit(scene, depsgraph, p, sun_direction(elev, wanted + k * step), reach) for p in points)
                   for k in offsets]
            best = max(lit)
            if best:
                k = next(k for k, n in zip(offsets, lit) if n >= 0.6 * best)
                return elev, (wanted + k * step) % (2 * math.pi)
    except (RuntimeError, TypeError, ValueError):
        pass  # ray casting is a help, not a need
    return elevation, wanted % (2 * math.pi)


def scene_has_user_sun(scene):
    return any(ob.type == "LIGHT" and ob.data.type == "SUN" and not is_ours(ob) for ob in scene.objects)


# ---------------------------------------------------------------- render settings

LITE_QUALITY = "STANDARD"  # the only one in Lite; the full version has a fast and a clean one
QUALITY = {
    "STANDARD": dict(eevee_samples=32, tile_size="4", volume_samples=64, shadow_samples=8,
                     cycles_samples=64, step_rate=2.0, max_steps=512),
}

# Every render setting apply_quality may write: saved before the first write, put back by Remove Fog.
_EEVEE_ATTRS = ("taa_render_samples", "volumetric_tile_size", "volumetric_samples", "use_volumetric_shadows",
                "volumetric_shadow_samples", "volumetric_sample_distribution", "volumetric_start", "volumetric_end")
_CYCLES_ATTRS = ("samples", "volume_step_rate", "volume_preview_step_rate", "volume_max_steps", "use_denoising",
                 "use_adaptive_sampling")


def eevee_engine_id():
    """BLENDER_EEVEE_NEXT on 4.2 to 4.5, BLENDER_EEVEE on 5.x."""
    ids = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    return "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"


def volume_shadows_work():
    """EEVEE "Volume Shadows" (fog shading itself) on this machine. False on Intel Macs: with the setting on,
    EEVEE in Blender 4.2 and 4.5 renders NO volume at all on an AMD Radeon under Metal (measured on a
    Radeon Pro 560X, macOS 15: a plain Principled Volume is gone too, with any number of shadow samples).
    Apple Silicon is fine. Decided from the platform, not the GPU name: the gpu module has no answer in a
    background render before the first frame."""
    return not (sys.platform == "darwin" and platform.machine() != "arm64")


def _render_owners(scene):
    return (("eevee", getattr(scene, "eevee", None), _EEVEE_ATTRS),
            ("cycles", getattr(scene, "cycles", None), _CYCLES_ATTRS))


def snapshot_render(scene):
    """The current values of every setting apply_quality touches, as a plain dict."""
    snap = {}
    for prefix, owner, attrs in _render_owners(scene):
        for attr in attrs:
            if owner is not None and hasattr(owner, attr):
                snap[prefix + "." + attr] = getattr(owner, attr)
    return snap


def restore_render(scene, snap):
    owners = {prefix: owner for prefix, owner, _attrs in _render_owners(scene)}
    for key, value in snap.items():
        prefix, attr = key.split(".", 1)
        owner = owners.get(prefix)
        if owner is not None and hasattr(owner, attr):
            try:
                setattr(owner, attr, value)
            except (TypeError, ValueError, AttributeError):
                pass  # saved in another Blender version with other value ranges


def _set(owner, attr, value, log):
    if owner is not None and hasattr(owner, attr):
        setattr(owner, attr, value)
        log.append(f"{attr}={value}")
    else:
        log.append(f"{attr}:n/a")


def cycles_step_scale(fog_ob):
    """Cycles before 5.0 marches through a volume in steps sized from the box: in a deep fog box the steps get
    so long that the fog renders up to 30 % too bright (measured in a 100 m street, tests/calibrate.py). The
    step rate is therefore shortened with the depth of the box. Cycles 5 and later needs no correction."""
    if fog_ob is None or bpy.app.version >= (5, 0, 0):
        return 1.0
    return min(max(fog_ob.get("mw_density_scale", 1.0), 0.1), 1.0)


def apply_quality(scene, quality=LITE_QUALITY, fog_ob=None, self_shadow=True):
    """Set the EEVEE and the Cycles volume settings together, so switching the engine keeps the look.
    The EEVEE volume range is fitted to the fog box as seen from the camera. self_shadow: EEVEE volume
    shadows, where they work (see volume_shadows_work). Returns a log of what was set."""
    q = QUALITY[quality]
    log = []
    eevee = getattr(scene, "eevee", None)
    _set(eevee, "taa_render_samples", q["eevee_samples"], log)
    _set(eevee, "volumetric_tile_size", q["tile_size"], log)
    _set(eevee, "volumetric_samples", q["volume_samples"], log)
    _set(eevee, "use_volumetric_shadows", bool(self_shadow) and volume_shadows_work(), log)
    _set(eevee, "volumetric_shadow_samples", q["shadow_samples"], log)
    _set(eevee, "volumetric_sample_distribution", 0.8, log)
    cam = scene.camera
    if fog_ob is not None and cam is not None and cam.type == "CAMERA":
        cam_pos = cam.matrix_world.translation
        # from location and scale, not matrix_world: a box made a moment ago has no evaluated matrix yet
        center, half = Vector(fog_ob.location), Vector(fog_ob.scale)
        farthest = max((c - cam_pos).length for c in _box_corners(center - half, center + half))
        start = max(cam.data.clip_start, 0.05)
        _set(eevee, "volumetric_start", start, log)
        _set(eevee, "volumetric_end", max(min(farthest * 1.05, cam.data.clip_end), start + 0.1), log)
    cycles = getattr(scene, "cycles", None)
    step_scale = cycles_step_scale(fog_ob)
    _set(cycles, "samples", q["cycles_samples"], log)
    _set(cycles, "volume_step_rate", q["step_rate"] * step_scale, log)
    _set(cycles, "volume_preview_step_rate", q["step_rate"] * step_scale * 2, log)
    _set(cycles, "volume_max_steps", min(int(q["max_steps"] / step_scale), 8192), log)
    _set(cycles, "use_denoising", True, log)
    _set(cycles, "use_adaptive_sampling", True, log)
    return log
