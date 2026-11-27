"""Test scenes: a closed room with one window (indoor) and a street between two rows of houses (outdoor)."""
import math

import bpy
from mathutils import Vector


def reset():
    """Empty file with the add-on still registered."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    names = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in names else "Filmic"
    scene.cycles.device = "CPU"  # Metal kernel compiles outside Blender's memory; see PLAN.md gate notes
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    return scene


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    if hasattr(mat, "use_nodes") and not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    if max(color) == 0.0:  # truly black: no highlight either
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    return mat


def box(name, center, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    ob.data.materials.append(mat)
    return ob


def camera(location, look_at, lens=24.0, clip_end=100.0):
    data = bpy.data.cameras.new("cam")
    data.lens = lens
    data.clip_start = 0.1
    data.clip_end = clip_end
    cam = bpy.data.objects.new("cam", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = (Vector(look_at) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    bpy.context.view_layer.update()
    return cam


def world(color, strength=1.0):
    scene = bpy.context.scene
    w = bpy.data.worlds.new("World")
    scene.world = w
    if hasattr(w, "use_nodes") and not w.node_tree:
        w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return w


def build_room(albedo=0.6):
    """Closed 8 x 12 x 4 m room, window in the +X wall, 3 crates. Black world: only the sun lights it.
    albedo 0 makes every surface black, so a render shows the fog alone."""
    scene = reset()
    wall = material("wall", (albedo, albedo * 0.97, albedo * 0.92))
    W, D, H, T = 8.0, 12.0, 4.0, 0.3
    box("floor", (0, 0, -T / 2), (W + 2 * T, D + 2 * T, T), wall)
    box("ceiling", (0, 0, H + T / 2), (W + 2 * T, D + 2 * T, T), wall)
    box("wall_-x", (-W / 2 - T / 2, 0, H / 2), (T, D, H), wall)
    box("wall_+y", (0, D / 2 + T / 2, H / 2), (W, T, H), wall)
    box("wall_-y", (0, -D / 2 - T / 2, H / 2), (W, T, H), wall)
    x = W / 2 + T / 2  # the +X wall has a window: y in [-1, 1.5], z in [1.2, 3.2]
    box("wall_+x_a", (x, (-D / 2 - 1) / 2, H / 2), (T, D / 2 - 1, H), wall)
    box("wall_+x_b", (x, (D / 2 + 1.5) / 2, H / 2), (T, D / 2 - 1.5, H), wall)
    box("wall_+x_low", (x, 0.25, 0.6), (T, 2.5, 1.2), wall)
    box("wall_+x_high", (x, 0.25, 3.6), (T, 2.5, 0.8), wall)
    box("mullion", (x, 0.25, 2.2), (T, 0.08, 2.0), wall)
    for i, (px, py) in enumerate(((-1.5, 2.0), (1.0, 3.5), (-2.5, -1.0))):
        box(f"crate{i}", (px, py, 0.5), (1.0, 1.0, 1.0), wall)
    camera((-3.2, -5.6, 1.7), (1.5, 3.0, 1.0))
    world((0.0, 0.0, 0.0))
    return scene


ROOM_SUN = dict(target=(-0.5, 1.0, 0.0), elevation=math.radians(32), azimuth=math.radians(10), strength=8.0)


def build_street(albedo=0.5, sky=0.3):
    """Outdoor: a 300 x 300 m ground, a 120 m street along Y between two rows of houses, pillars and an arch
    that cut the sun into shafts. The camera stands in the street and looks along it, so it sees only a
    small part of the scene."""
    scene = reset()
    ground = material("ground", (albedo * 0.7, albedo * 0.7, albedo * 0.72))
    house = material("house", (albedo, albedo * 0.95, albedo * 0.9))
    box("ground", (0, 0, -0.25), (300, 300, 0.5), ground)
    for i in range(10):
        y = -54 + i * 12
        for side in (-1, 1):
            height = 7 + 3 * ((i * 7 + (side + 1)) % 4)
            box(f"house_{i}_{side}", (side * 9, y, height / 2), (8, 10, height), house)
    for i in range(6):  # a colonnade on the sunny side
        box(f"pillar_{i}", (3.6, -20 + i * 5, 3), (0.5, 0.5, 6), house)
    box("beam", (3.6, -7.5, 6.25), (0.6, 26, 0.5), house)
    box("arch_top", (0, 8, 7), (10, 1.2, 1.5), house)
    for i in range(4):  # far objects the camera never sees
        box(f"far_{i}", ((-1) ** i * 120, (-1) ** (i // 2) * 120, 5), (10, 10, 10), house)
    camera((-1.5, -30, 1.7), (0.5, 10, 3.5), lens=28, clip_end=500)
    world((0.45, 0.6, 0.9), sky)
    return scene


STREET_SUN = dict(target=(0.0, -10.0, 0.0), elevation=math.radians(38), azimuth=math.radians(25), strength=6.0)
