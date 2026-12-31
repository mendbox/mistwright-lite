"""Headless test of Mistwright Lite: the INSTALLED extension (bl_ext.user_default.mistwright_lite), through its
real operators, with renders in EEVEE and Cycles.

  blender -b --python tests/test_lite.py -- <out_dir>      (tests/run_all_versions.sh runs it on 4.2, 4.5, 5.2)

When the full Mistwright is installed in the same user folder the coexistence checks run too (both add-ons on at
once, fog of both in one scene). Prints one CHECK line per check, NUMBERS lines with measured values and a final
line `CASE lite <blender> PASS|FAIL n/m`.
"""
import json
import math
import os
import random
import sys
import tomllib
import traceback

import addon_utils
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
import scenes  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
MOD = "bl_ext.user_default.mistwright_lite"
PAID = "bl_ext.user_default.mistwright"
FULL_URL = "https://mendbox.gumroad.com/l/mistwright"
FULL_LINE = "Full version: Draft/Final speed switch, 10 presets, fog beams, god-ray aim. Mendbox Studio"
VERSION = "%d.%d.%d" % bpy.app.version
SMALL = (240, 135)
PARITY_MAX = 1.15
# MW_LITE_ENGINES=cycles: a machine without a GPU (EEVEE cannot start there): the EEVEE renders and the checks
# that compare EEVEE with Cycles are left out, everything else runs.
ENGINES = tuple(os.environ.get("MW_LITE_ENGINES", "eevee,cycles").split(","))
EEVEE = "eevee" in ENGINES
results = []


def check(name, ok, note=""):
    results.append(bool(ok))
    print("CHECK %03d %-78s %s %s" % (len(results), name, "OK" if ok else "FAIL " + str(note), ""), flush=True)


def numbers(text):
    print("NUMBERS " + text, flush=True)


def finish():
    print("CASE lite %s %s %d/%d" % (VERSION, "PASS" if all(results) else "FAIL", sum(results), len(results)), flush=True)
    sys.stdout.flush()
    os._exit(0 if all(results) else 1)


ext_dir = os.path.join(bpy.utils.user_resource("EXTENSIONS"), "user_default")
paid_installed = os.path.isdir(os.path.join(ext_dir, "mistwright"))
lite_at_start = addon_utils.check(MOD)[1] and hasattr(bpy.types.Scene, "mistwright_lite")
paid_at_start = paid_installed and addon_utils.check(PAID)[1] and hasattr(bpy.types.Scene, "mistwright")
WITH_PAID = False  # scenes.reset switches the full version on as well when True

_factory_reset = scenes.reset


def reset():
    """scenes.reset loads the factory settings, which switches every add-on off: switch ours on again."""
    scene = _factory_reset()
    if not addon_utils.check(MOD)[1]:
        bpy.ops.preferences.addon_enable(module=MOD)
    if WITH_PAID and not addon_utils.check(PAID)[1]:
        bpy.ops.preferences.addon_enable(module=PAID)
    return bpy.context.scene if scene is None else scene


scenes.reset = reset


def lite():
    return sys.modules[MOD]


def core():
    return sys.modules[MOD + ".core"]


def settings():
    return bpy.context.scene.mistwright_lite


def run(op, **kwargs):
    """Call an operator; an operator that reports an error counts as cancelled."""
    try:
        return op(**kwargs)
    except RuntimeError:
        return {"CANCELLED"}


def add_fog(mode="CAMERA", preset=None):
    if preset:
        settings().preset = preset
    return run(bpy.ops.mistwright_lite.add_fog, mode=mode)


def fog_box():
    fog = core().find_fog(bpy.context.scene)
    return Vector(fog.location) - Vector(fog.scale), Vector(fog.location) + Vector(fog.scale)


def inside(p, lo, hi, eps=1e-4):
    return all(lo[i] - eps <= p[i] <= hi[i] + eps for i in range(3))


def volume(lo, hi):
    d = hi - lo
    return d.x * d.y * d.z


def visible_points(scene, far, count=4000):
    """Random points the camera sees (inside its view volume up to far) that lie inside the scene box."""
    cam = scene.camera
    sb = core().scene_bounds(scene)
    pts = core().frustum_points(scene, cam, cam.data.clip_start, far)
    rng = random.Random(7)
    points = []
    for _ in range(count):
        u, v, t = rng.random(), rng.random(), rng.random()

        def corner(four):
            return four[0].lerp(four[3], u).lerp(four[1].lerp(four[2], u), v)
        p = corner(pts[:4]).lerp(corner(pts[4:]), t)
        if inside(p, sb[0], sb[1]):
            points.append(p)
    return points


def datablock_counts():
    kinds = ("objects", "meshes", "materials", "lights", "collections", "node_groups", "actions", "images",
             "textures", "cameras", "worlds")
    return {k: len(getattr(bpy.data, k)) for k in kinds}


def leftovers():
    """Names of everything of Lite still in the file."""
    out = []
    for kind in ("objects", "meshes", "materials", "lights", "collections"):
        for block in getattr(bpy.data, kind):
            if block.get(core().TAG) is not None or block.name.startswith("Mistwright Lite"):
                out.append(f"{kind}:{block.name}")
    return out


def render_engine(scene, tag, name, res=SMALL):
    scene.render.engine = "CYCLES" if tag == "cycles" else core().eevee_engine_id()
    return common.render_luminance(scene, os.path.join(OUT, f"{name}_{tag}.exr"), res)


class Rec:
    """Stands in for a UILayout: records what a panel draws."""

    def __init__(self, log=None):
        self.__dict__["log"] = [] if log is None else log

    def __setattr__(self, key, value):
        if key == "url":
            self.log.append(("url", value))

    def _child(self, *args, **kwargs):
        return Rec(self.log)

    column = row = box = split = _child

    def label(self, text="", **kwargs):
        self.log.append(("label", text))

    def prop(self, data, name, **kwargs):
        self.log.append(("prop", name))

    def operator(self, idname, text="", **kwargs):
        self.log.append(("operator", idname, text))
        return Rec(self.log)

    def separator(self, **kwargs):
        pass


def drawn(panel_cls):
    rec = Rec()
    holder = type("P", (), {})()
    holder.layout = rec
    panel_cls.draw(holder, bpy.context)
    return rec.log


def paid_core():
    return sys.modules[PAID + ".core"]


# ---------------------------------------------------------------- install, scope

def t_install():
    check("install: Lite is on after a plain start (installed and enabled)", lite_at_start)
    with open(os.path.join(os.path.dirname(lite().__file__), "blender_manifest.toml"), "rb") as f:
        man = tomllib.load(f)
    check("manifest: id mistwright_lite, version 1.0.3, GPL-3.0-or-later, from Blender 4.2, no upper limit",
          man["id"] == "mistwright_lite" and man["version"] == "1.0.3" and man["license"] == ["SPDX:GPL-3.0-or-later"]
          and man["blender_version_min"] == "4.2.0" and "blender_version_max" not in man, man)
    check("manifest: the name says Lite and Free", "Lite" in man["name"] and "Free" in man["name"], man["name"])
    files = sorted(n for n in os.listdir(os.path.dirname(lite().__file__)) if not n.startswith("__pycache__"))
    check("package: no beam module, only the Lite files",
          files == ["LICENSE", "__init__.py", "blender_manifest.toml", "core.py", "feedback.py", "ops.py", "presets.py", "props.py",
                    "ui.py", "upsell.py"], files)


def t_scope():
    """What is paid is not in Lite: not as a property, an operator, a preset or code."""
    scenes.build_room()
    presets = sys.modules[MOD + ".presets"]
    check("scope: two presets, Morning Mist and God Rays", list(presets.FOG_PRESETS) == ["MORNING_MIST", "GOD_RAYS"]
          and not hasattr(presets, "BEAM_PRESETS"), list(presets.FOG_PRESETS))
    names = {p.identifier for p in settings().bl_rna.properties} - {"rna_type", "name"}
    check("scope: settings are preset, density, color, sun direction and elevation only",
          names == {"preset", "density", "color", "floor_z", "saved_render", "sun_elevation", "sun_azimuth"}, names)
    ops_have = {n for n in dir(bpy.ops.mistwright_lite)}
    check("scope: operators are Add Fog and Remove Fog only", ops_have == {"add_fog", "remove"}, ops_have)
    c = core()
    check("scope: one fixed render quality, no Draft / Final", list(c.QUALITY) == ["STANDARD"]
          and c.LITE_QUALITY == "STANDARD", list(c.QUALITY))
    check("scope: no beam code, no time driver in the core", not any(hasattr(c, n) for n in (
        "KIND_BEAM", "KIND_BEAM_CONE", "BEAM_GAIN_NO_SELF_SHADOW", "set_time_driver")) and c.KINDS == ("FOG", "SUN"))
    panels = sorted(n for n in dir(bpy.types) if n.startswith("MISTWRIGHT_LITE_PT_"))
    check("scope: one panel in its own sidebar tab", panels == ["MISTWRIGHT_LITE_PT_main"]
          and bpy.types.MISTWRIGHT_LITE_PT_main.bl_category == "Mistwright Lite", panels)
    add_fog("CAMERA", "MORNING_MIST")
    scene = bpy.context.scene
    mat = c.fog_material(c.find_fog(scene))
    values = c.get_params(mat)
    scene.frame_set(48)
    bpy.context.view_layer.update()
    nodes = mat.node_tree.nodes
    still = mat.node_tree.animation_data is None and nodes["mw_noise"].noise_dimensions == "3D" \
        and not any(n.name in ("mw_time", "mw_churn", "mw_wind_x") for n in nodes)
    check("scope: the fog is static (3D noise, no driver, no time or wind nodes)", still
          and not {"wind_x", "wind_y", "wind_z", "churn"} & set(values), sorted(values))
    scene.frame_set(1)
    # the panel
    log = drawn(bpy.types.MISTWRIGHT_LITE_PT_main)
    labels = [e[1] for e in log if e[0] == "label"]
    props_drawn = [e[1] for e in log if e[0] == "prop"]
    ui = sys.modules[MOD + ".ui"]
    check("panel: the full-version line, word for word", " ".join(ui.FULL_LINES) == FULL_LINE
          and all(line in labels for line in ui.FULL_LINES), labels)
    check("panel: every text line fits the sidebar (34 characters)", all(len(t) <= 34 for t in labels), labels)
    check("panel: the button opens the page of the full version", any(e[0] == "operator" and e[1] == "mistwrightlite.full_only" and e[2].startswith("Full version") for e in log)
          and ("url", FULL_URL) not in log, log)
    check("panel: with fog it shows Density, Color and the sun direction, nothing else",
          props_drawn == ["preset", "density", "color", "sun_azimuth", "sun_elevation"], props_drawn)
    check("panel: the fixed quality is named", "Render quality: Standard" in labels and
          list(ui.quality_summary()) == [t for t in labels if t.startswith(("EEVEE:", "Cycles:"))], labels)
    bpy.ops.mistwright_lite.remove()
    log = drawn(bpy.types.MISTWRIGHT_LITE_PT_main)
    check("panel: without fog it shows the preset, the two buttons and the full-version box",
          [e[1] for e in log if e[0] == "prop"] == ["preset"]
          and [e[2] for e in log if e[0] == "operator"] == ["Fog to Camera", "Fog to Scene", "10 Presets", "Fog Beams", "God-Ray Aim", "Draft / Final Switch", "Full version: 50% off",
                                                              "Report a bug", "What's new"], log)


# ---------------------------------------------------------------- fit

def t_fit():
    c = core()
    scene = scenes.build_room()
    sb = c.scene_bounds(scene)
    check("fit room: Fog to Scene runs", add_fog("SCENE") == {"FINISHED"})
    lo, hi = fog_box()
    pad = (sb[1] - sb[0]) * 0.02
    check("fit room scene: box = scene bounds + 2 % pad",
          all(abs(lo[i] - (sb[0][i] - pad[i])) < 1e-3 and abs(hi[i] - (sb[1][i] + pad[i])) < 1e-3 for i in range(3)),
          (tuple(lo), tuple(hi)))
    scene_vol = volume(lo, hi)
    check("fit room: Fog to Camera runs", add_fog("CAMERA") == {"FINISHED"})
    lo, hi = fog_box()
    check("fit room camera: box inside the scene box", inside(lo, sb[0] - pad * 1.01, sb[1]) and
          inside(hi, sb[0], sb[1] + pad * 1.01), (tuple(lo), tuple(hi)))
    check("fit room camera: not larger than the scene fit", volume(lo, hi) <= scene_vol + 1e-6)
    pts = visible_points(scene, 30.0)
    miss = [p for p in pts if not inside(p, lo, hi)]
    check("fit room camera: everything the camera sees is in the fog", pts and not miss, (len(miss), len(pts)))
    check("fit: floor height = bottom of the scene", abs(settings().floor_z - sb[0].z) < 1e-5, settings().floor_z)
    fog = c.find_fog(scene)
    check("fit: the box is a wire box in one collection named Mistwright Lite", fog.display_type == "WIRE"
          and c.find_collection(scene).name == "Mistwright Lite" and fog.name == "Mistwright Lite Fog")
    counts = datablock_counts()
    add_fog("CAMERA"); add_fog("SCENE"); add_fog("CAMERA")
    check("fit: pressing again replaces, no duplicates", datablock_counts() == counts, (counts, datablock_counts()))
    scene = scenes.build_street()
    sb = c.scene_bounds(scene)
    cam = scene.camera
    cam_pos = cam.matrix_world.translation.copy()
    add_fog("SCENE")
    lo_s, hi_s = fog_box()
    deep = c.find_fog(scene)["mw_density_scale"]
    check("fit street: Fog to Camera runs", add_fog("CAMERA") == {"FINISHED"})
    lo, hi = fog_box()
    share = volume(lo, hi) / volume(lo_s, hi_s)
    numbers(f"fit street: the camera box is {share * 100:.1f} % of the scene box")
    check("fit street camera: box under 25 % of the scene box", share < 0.25, share)
    pts = visible_points(scene, 100.0)
    miss = [p for p in pts if not inside(p, lo, hi)]
    check("fit street camera: everything the camera sees (up to 100 m) is in the fog", len(pts) > 500 and not miss,
          (len(miss), len(pts)))
    size = hi - lo
    check("fit street camera: nothing behind the camera", lo.y >= cam_pos.y - size.y * 0.021 - 0.2, (lo.y, cam_pos.y))
    check("fit street camera: reaches no farther than 100 m", hi.y - cam_pos.y <= 100 * 1.12, hi.y - cam_pos.y)
    far = bpy.data.objects["far_0"].location
    check("fit street camera: objects out of view stay out of the fog", not inside(far, lo, hi))
    check("fit street camera: fog starts at the ground", abs(settings().floor_z - sb[0].z) < 1e-5
          and lo.z <= sb[0].z + 1e-4)
    fog = c.find_fog(scene)
    check("fit: the deeper scene box has the lower density per metre", deep < fog["mw_density_scale"] < 0.5,
          (deep, fog["mw_density_scale"]))
    # pressing again after the camera turned fits anew and keeps the look
    settings().density = 0.123
    mat = c.fog_material(fog)
    before = fog_box()
    cam.rotation_euler = (Vector((40, -30, 3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    add_fog("CAMERA")
    after = fog_box()
    check("fit again: the box followed the camera", (before[1] - after[1]).length > 5.0
          and not [p for p in visible_points(scene, 100.0) if not inside(p, *after)])
    check("fit again: same material, Density kept, material density = Density x depth scale",
          c.fog_material(c.find_fog(scene)) == mat and abs(settings().density - 0.123) < 1e-6
          and abs(c.get_params(mat)["density"] - 0.123 * c.find_fog(scene)["mw_density_scale"]) < 1e-7)

    scenes.build_room()
    bpy.data.objects.remove(bpy.context.scene.camera)
    counts = datablock_counts()
    check("fit: no camera -> Fog to Camera cancels, nothing left behind", add_fog("CAMERA") == {"CANCELLED"}
          and datablock_counts() == counts and not leftovers(), leftovers())
    check("fit: no camera -> Fog to Scene works", add_fog("SCENE") == {"FINISHED"})
    scenes.reset()
    counts = datablock_counts()
    check("fit: empty scene -> Fog to Scene cancels, nothing left behind", add_fog("SCENE") == {"CANCELLED"}
          and datablock_counts() == counts and not leftovers(), leftovers())
    scenes.camera((0, -5, 1.7), (0, 0, 1.0))
    check("fit: only a camera -> Fog to Camera gives a box", add_fog("CAMERA") == {"FINISHED"}
          and c.find_fog(bpy.context.scene) is not None)


# ---------------------------------------------------------------- presets, sliders, renders

def t_presets():
    c = core()
    props = sys.modules[MOD + ".props"]
    presets = sys.modules[MOD + ".presets"].FOG_PRESETS
    for pid, kind in (("MORNING_MIST", "street"), ("GOD_RAYS", "room")):
        preset = presets[pid]
        scene = scenes.build_room() if kind == "room" else scenes.build_street()
        check(f"preset {pid}: Add Fog runs", add_fog("CAMERA", pid) == {"FINISHED"})
        s = settings()
        fog = c.find_fog(scene)
        got = c.get_params(c.fog_material(fog))
        want = dict(density=preset["density"] * fog["mw_density_scale"], floor_z=s.floor_z,
                    **{k: preset[k] for k in ("falloff", "noise_scale", "noise_amount", "noise_contrast",
                                              "anisotropy", "edge_fade")})
        bad = [k for k in want if abs(got[k] - want[k]) > 1e-6]
        bad += ["color"] if max(abs(a - b) for a, b in zip(got["color"], preset["color"])) > 1e-6 else []
        check(f"preset {pid}: Density, Color and the material follow the preset", not bad
              and abs(s.density - preset["density"]) < 1e-6, bad)
        sun = c.find_sun(scene)
        check(f"preset {pid}: sun added with the preset values", sun is not None
              and abs(sun.data.energy - preset["sun"]["strength"]) < 1e-5
              and abs(sun.data.angle - math.radians(preset["sun"]["angle"])) < 1e-6
              and max(abs(a - b) for a, b in zip(sun.data.color, preset["sun"]["color"])) < 1e-6)
        if kind == "room":
            # the room is closed but for one window in the +X wall: the new sun must have found it
            to_sun = c.sun_direction(s.sun_elevation, s.sun_azimuth)
            dg = bpy.context.evaluated_depsgraph_get()
            lo, hi = fog_box()
            pts = [Vector((lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy, 0.6)) for fx in (0.3, 0.5, 0.7)
                   for fy in (0.3, 0.5, 0.7)]
            lit = sum(c._sunlit(scene, dg, p, to_sun, 200.0) for p in pts)
            check("preset GOD_RAYS in a room: the sun shines in through the window", to_sun.x > 0.5 and lit >= 1,
                  (tuple(to_sun), lit))
        # the render check uses the test sun direction (in the room: through the window)
        test_sun = dict(scenes.ROOM_SUN if kind == "room" else scenes.STREET_SUN)
        s.sun_azimuth, s.sun_elevation = test_sun["azimuth"], test_sun["elevation"]
        props.sync_sun(scene, target=test_sun["target"])
        diffs, lum = {}, {}
        for tag in ENGINES:
            lum[tag], _ = render_engine(scene, tag, f"preset_{pid}")
            fog.hide_render = True
            bare, _ = render_engine(scene, tag, f"preset_{pid}_bare")
            fog.hide_render = False
            diffs[tag] = float(np.abs(lum[tag] - bare).mean()) / max(float(bare.mean()), float(lum[tag].mean()), 1e-6)
            check(f"preset {pid}: {tag} render is finite and not black", bool(np.isfinite(lum[tag]).all())
                  and float(lum[tag].mean()) > 1e-4, float(lum[tag].mean()))
        numbers(f"preset {pid} ({kind}): fog changes the image by " + ", ".join(
            f"{tag} {diffs[tag] * 100:.1f} %" for tag in ENGINES) + " of its mean")
        check(f"preset {pid}: the fog shows in {' and '.join(ENGINES)}", min(diffs.values()) > 0.005, diffs)
    # picking another preset with fog in the scene updates the fog and our sun, live
    scene = bpy.context.scene
    s = settings()
    s.preset = "MORNING_MIST"
    mat = c.fog_material(c.find_fog(scene))
    sun = c.find_sun(scene)
    check("preset change with fog: material and sun updated", abs(c.get_params(mat)["anisotropy"] - 0.3) < 1e-6
          and abs(sun.data.energy - 4.0) < 1e-6 and abs(s.sun_elevation - math.radians(12)) < 1e-6)
    s.density = 0.5
    s.preset = "GOD_RAYS"
    check("preset picked: Density comes back, the material gets the look of the preset",
          abs(s.density - 0.05) < 1e-6 and abs(c.get_params(mat)["falloff"] - 20.0) < 1e-6
          and abs(sun.data.energy - 8.0) < 1e-6)


def t_sliders():
    c = core()
    scene = scenes.build_room()
    add_fog("CAMERA", "GOD_RAYS")
    s = settings()
    fog, sun = c.find_fog(scene), c.find_sun(scene)
    mat = c.fog_material(fog)
    s.density = 0.3
    s.color = (0.2, 0.5, 0.9)
    got = c.get_params(mat)
    check("sliders: Density and Color reach the material", abs(got["density"] - 0.3 * fog["mw_density_scale"]) < 1e-6
          and max(abs(a - b) for a, b in zip(got["color"], (0.2, 0.5, 0.9))) < 1e-6, got)
    target = Vector(sun["mw_target"])
    s.sun_azimuth, s.sun_elevation = math.radians(90), math.radians(60)
    bpy.context.view_layer.update()
    ray = sun.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    check("sliders: sun Direction and Elevation re-aim the sun, same target",
          (ray + c.sun_direction(math.radians(60), math.radians(90))).length < 1e-4
          and (Vector(sun["mw_target"]) - target).length < 1e-6
          and (target - sun.matrix_world.translation).cross(ray).length < 1e-3, tuple(ray))
    sun.data.energy, sun.data.color = 2.5, (1.0, 0.5, 0.2)   # set by hand in Blender's Light properties
    s.sun_azimuth = math.radians(120)
    check("sliders: turning the sun keeps a strength and color set by hand in the Light properties",
          abs(sun.data.energy - 2.5) < 1e-6 and abs(sun.data.color[1] - 0.5) < 1e-6, sun.data.energy)
    s.preset = "GOD_RAYS"
    check("sliders: picking a preset sets the strength and color of the sun again", abs(sun.data.energy - 8.0) < 1e-6)
    check("sliders: the sun is set up for shafts (volume light and shadows on)", sun.data.type == "SUN"
          and getattr(sun.data, "volume_factor", 1.0) == 1.0 and getattr(sun.data, "use_shadow", True))
    # denser fog renders brighter fog (black room: the picture is the fog alone)
    scene = scenes.build_room(albedo=0.0)
    add_fog("CAMERA", "GOD_RAYS")
    props = sys.modules[MOD + ".props"]
    s = settings()
    s.sun_azimuth, s.sun_elevation = scenes.ROOM_SUN["azimuth"], scenes.ROOM_SUN["elevation"]
    props.sync_sun(scene, target=scenes.ROOM_SUN["target"])
    thin, _ = render_engine(scene, ENGINES[0], "density_thin")
    s.density = 0.2
    thick, _ = render_engine(scene, ENGINES[0], "density_thick")
    numbers(f"sliders: Density 0.05 -> 0.2 makes the fog {thick.sum() / max(thin.sum(), 1e-9):.2f}x brighter in {ENGINES[0]}")
    # not 4x: thick fog also dims the sun shaft on its way through
    check("sliders: more Density, more fog in the render", thick.sum() > thin.sum() * 1.1, (thin.sum(), thick.sum()))


def t_parity():
    """Fog alone (black surfaces, black sky, one sun): the same picture and the same brightness in both
    engines at the fixed quality of Lite."""
    if not EEVEE:
        numbers("parity: SKIPPED (no EEVEE on this machine)")
        return
    c = core()
    props = sys.modules[MOD + ".props"]
    for name, kind, pid in (("room God Rays", "room", "GOD_RAYS"), ("street Morning Mist", "street", "MORNING_MIST"),
                            ("street God Rays", "street", "GOD_RAYS")):
        if kind == "room":
            scene, sun = scenes.build_room(albedo=0.0), scenes.ROOM_SUN
        else:
            scene, sun = scenes.build_street(albedo=0.0, sky=0.0), scenes.STREET_SUN
        add_fog("CAMERA", pid)
        s = settings()
        s.sun_elevation, s.sun_azimuth = sun["elevation"], sun["azimuth"]
        props.sync_sun(scene, target=sun["target"], create=True)
        lum = {tag: render_engine(scene, tag, "parity_" + name.replace(" ", "_"), (480, 270))[0]
               for tag in ("eevee", "cycles")}
        cmp = common.compare(lum["eevee"], lum["cycles"])
        numbers(f"parity {name}: EEVEE / Cycles brightness {cmp['ratio']:.3f}, correlation {cmp['corr']:.3f}")
        check(f"parity {name}: fog visible in both engines", min(cmp["mean_a"], cmp["mean_b"]) > 1e-4, cmp)
        check(f"parity {name}: brightness within 15 %", 0.85 <= cmp["ratio"] <= PARITY_MAX, cmp["ratio"])
        check(f"parity {name}: same picture (correlation >= 0.9)", cmp["corr"] >= 0.9, cmp["corr"])


# ---------------------------------------------------------------- render settings, Intel Mac path

def t_quality():
    c = core()
    ops = sys.modules[MOD + ".ops"]
    props = sys.modules[MOD + ".props"]
    scene = scenes.build_room()
    before = c.snapshot_render(scene)
    props.sync_quality(scene)
    check("quality: nothing changes while there is no fog", c.snapshot_render(scene) == before
          and not settings().saved_render)
    add_fog("CAMERA", "GOD_RAYS")
    q = c.QUALITY["STANDARD"]
    works = c.volume_shadows_work()
    e, cy = scene.eevee, scene.cycles
    step = c.cycles_step_scale(c.find_fog(scene))
    got = dict(taa=e.taa_render_samples, tile=e.volumetric_tile_size, vol=e.volumetric_samples,
               shadows=e.use_volumetric_shadows, shadow_samples=e.volumetric_shadow_samples, cycles=cy.samples,
               rate=round(cy.volume_step_rate, 4), steps=cy.volume_max_steps, denoise=cy.use_denoising)
    want = dict(taa=q["eevee_samples"], tile=q["tile_size"], vol=q["volume_samples"], shadows=works,
                shadow_samples=q["shadow_samples"], cycles=q["cycles_samples"], rate=round(q["step_rate"] * step, 4),
                steps=min(int(q["max_steps"] / step), 8192), denoise=True)
    check("quality: the fixed Standard settings are written for EEVEE and Cycles", got == want, (got, want))
    check("quality: between the full version's Draft and Final", 16 < q["eevee_samples"] < 64
          and 32 < q["volume_samples"] < 128 and 16 < q["cycles_samples"] < 128)
    if works:
        e.use_volumetric_shadows = False              # by hand: a graphics card that shows no fog with them
        e.taa_render_samples = 7
        add_fog("CAMERA")
        check("quality: fitted again: volume shadows switched off by hand stay off, Standard samples set again",
              not e.use_volumetric_shadows and e.taa_render_samples == q["eevee_samples"])
        e.use_volumetric_shadows = True
    else:
        check("quality: (volume shadows do not work on this machine: the by-hand check is skipped)", True)
    lo, hi = fog_box()
    cam_pos = scene.camera.matrix_world.translation
    farthest = max((Vector((x, y, z)) - cam_pos).length for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z))
    check("quality: EEVEE volume range reaches the far end of the fog box",
          e.volumetric_end >= min(farthest, scene.camera.data.clip_end) - 1e-3 and e.volumetric_start <= 0.11,
          (e.volumetric_start, e.volumetric_end, farthest))
    check("quality: render settings from before are saved", json.loads(settings().saved_render) == before)
    check("quality: EEVEE volume shadows are on where they work (this machine: %s)" % works,
          e.use_volumetric_shadows == works)

    # the Intel Mac path: volume shadows must stay off there, or EEVEE shows no fog at all
    real = c.volume_shadows_work
    c.volume_shadows_work = lambda: False
    try:
        add_fog("CAMERA")
        off_there = not e.use_volumetric_shadows
        labels = [x[1] for x in drawn(bpy.types.MISTWRIGHT_LITE_PT_main) if x[0] == "label"]
        e.use_volumetric_shadows = True               # a file saved on a machine where they work
        ops.on_load_post()
        loaded_off = not e.use_volumetric_shadows
        other = bpy.data.scenes.new("Untouched")
        other.eevee.use_volumetric_shadows = True
        ops.on_load_post()
        untouched = other.eevee.use_volumetric_shadows
        bpy.data.scenes.remove(other)
        ui = sys.modules[MOD + ".ui"]
        check("Intel Mac path: volume shadows stay off, the panel says so", off_there and ui.NO_SELF_SHADOW in labels,
              labels)
        check("Intel Mac path: a file from another machine gets them switched off on load, only in Lite scenes",
              loaded_off and untouched and ops.on_load_post in bpy.app.handlers.load_post)
        # render on that path: fog visible, picture as with volume shadows
        s = settings()
        s.sun_azimuth, s.sun_elevation = scenes.ROOM_SUN["azimuth"], scenes.ROOM_SUN["elevation"]
        props.sync_sun(scene, target=scenes.ROOM_SUN["target"])
        fog = c.find_fog(scene)
        fog.hide_render = True
        bare, _ = render_engine(scene, ENGINES[0], "intel_bare")
        fog.hide_render = False
        off = render_engine(scene, "eevee", "intel_shadows_off")[0] if EEVEE else None
        cyc, _ = render_engine(scene, "cycles", "intel_cycles")
    finally:
        c.volume_shadows_work = real
    check("Intel Mac path: Cycles renders the fog", bool(np.isfinite(cyc).all())
          and float(np.abs(cyc - bare).mean() / max(bare.mean(), 1e-6)) > 0.02)
    if not EEVEE:
        numbers("Intel Mac path: EEVEE renders SKIPPED (no EEVEE on this machine)")
        check("quality: Remove Fog puts every render setting back", bpy.ops.mistwright_lite.remove() == {"FINISHED"}
              and c.snapshot_render(scene) == before and not settings().saved_render)
        return
    add_fog("CAMERA")
    on, _ = render_engine(scene, "eevee", "intel_shadows_on")
    seen = {"off": float(np.abs(off - bare).mean() / bare.mean()), "on": float(np.abs(on - bare).mean() / bare.mean())}
    cmp = common.compare(on, off)
    numbers(f"Intel Mac path: God Rays room in EEVEE, fog changes the picture by {seen['on'] * 100:.1f} % with volume "
            f"shadows and {seen['off'] * 100:.1f} % without; with / without brightness {cmp['ratio']:.3f}, "
            f"correlation {cmp['corr']:.3f} (volume shadows work here: {works}, on again: {e.use_volumetric_shadows})")
    check("Intel Mac path: the fog is visible in EEVEE without volume shadows", seen["off"] > 0.02, seen)
    check("Intel Mac path: same picture with and without volume shadows", cmp["corr"] > 0.99
          and 0.95 <= cmp["ratio"] <= 1.05, cmp)
    check("quality: Remove Fog puts every render setting back", bpy.ops.mistwright_lite.remove() == {"FINISHED"}
          and c.snapshot_render(scene) == before and not settings().saved_render,
          {k: (v, before[k]) for k, v in c.snapshot_render(scene).items() if before[k] != v})


# ---------------------------------------------------------------- removal

def t_remove():
    c = core()
    for kind in ("room", "street"):
        scene = scenes.build_room() if kind == "room" else scenes.build_street()
        counts = datablock_counts()
        before = c.snapshot_render(scene)
        add_fog("CAMERA", "GOD_RAYS")
        coll = c.find_collection(scene)
        ours = [o for o in bpy.data.objects if c.is_ours(o)]
        check(f"remove {kind}: fog and sun are in one collection", len(ours) == 2
              and all(o.users_collection == (coll,) for o in ours), [o.name for o in ours])
        check(f"remove {kind}: Remove Fog runs", bpy.ops.mistwright_lite.remove() == {"FINISHED"})
        check(f"remove {kind}: 0 datablocks left, render settings back", datablock_counts() == counts
              and not leftovers() and c.snapshot_render(scene) == before, (leftovers(), datablock_counts(), counts))
        check(f"remove {kind}: nothing to remove any more", not bpy.ops.mistwright_lite.remove.poll())
    # an object the user dropped into our collection is kept
    scene = scenes.build_room()
    add_fog("SCENE")
    coll = c.find_collection(scene)
    crate = bpy.data.objects["crate0"]
    for cc in list(crate.users_collection):
        cc.objects.unlink(crate)
    coll.objects.link(crate)
    bpy.ops.mistwright_lite.remove()
    check("remove: a user object in our collection is kept and back in the scene",
          "crate0" in bpy.data.objects and scene.collection in bpy.data.objects["crate0"].users_collection)
    # the fog moved to another collection by the user is still found and removed
    add_fog("CAMERA")
    fog = c.find_fog(scene)
    c.find_collection(scene).objects.unlink(fog)
    scene.collection.objects.link(fog)
    add_fog("CAMERA")
    check("remove: a fog box dragged out of our collection is taken back, not doubled",
          sum(1 for o in scene.objects if o.get(c.TAG) == "FOG") == 1 and c.find_fog(scene) is not None)
    # our collection deleted by hand: the render settings are still ours, the panel offers to restore them
    before = json.loads(settings().saved_render)
    bpy.data.collections.remove(c.find_collection(scene))
    for ob in [o for o in bpy.data.objects if c.is_ours(o)]:
        bpy.data.objects.remove(ob)
    texts = [e[2] for e in drawn(bpy.types.MISTWRIGHT_LITE_PT_main) if e[0] == "operator"]
    check("remove: collection deleted by hand -> the panel offers Restore Render Settings",
          "Restore Render Settings" in texts and bpy.ops.mistwright_lite.remove.poll(), texts)
    bpy.ops.mistwright_lite.remove()
    check("remove: ... and it restores them and leaves nothing", c.snapshot_render(scene) == before and not leftovers()
          and not settings().saved_render, leftovers())
    # a scene with its own sun gets no second sun, and the user's sun survives
    scene = scenes.build_room()
    light = bpy.data.lights.new("My Sun", "SUN")
    mine = bpy.data.objects.new("My Sun", light)
    scene.collection.objects.link(mine)
    add_fog("CAMERA", "GOD_RAYS")
    no_second = c.find_sun(scene) is None
    bpy.ops.mistwright_lite.remove()
    check("remove: a scene with its own sun gets no second sun, and the user's sun survives Remove Fog",
          no_second and "My Sun" in bpy.data.objects)
    # a second scene has its own fog; removing one leaves the other
    add_fog("SCENE")
    first = bpy.context.scene
    second = bpy.data.scenes.new("Second")
    bpy.context.window.scene = second
    scenes.box("thing", (0, 0, 0.5), (1, 1, 1), bpy.data.materials["wall"])
    scenes.camera((4, -4, 2), (0, 0, 0.5))
    ok = add_fog("CAMERA") == {"FINISHED"} and c.find_fog(second) is not None and c.find_fog(second) != c.find_fog(first)
    bpy.ops.mistwright_lite.remove()
    check("remove: a second scene has its own fog; removing it leaves the fog of the first", ok
          and c.find_fog(first) is not None and c.find_collection(second) is None)


# ---------------------------------------------------------------- undo

def lost_collection_link():
    """True when our collection is back in the file with the fog and the sun in it, but no scene uses it:
    a rare bug of Blender's own undo (shown without any add-on by the full version's tests/blender_undo_bug.py)."""
    c = core()
    for coll in bpy.data.collections:
        kinds = {ob.get(c.TAG) for ob in coll.objects}
        if coll.get(c.TAG) and coll.users == 0 and {c.KIND_FOG, c.KIND_SUN} <= kinds:
            return True
    return False


def t_undo():
    c = core()
    scenes.build_room()
    for op in (bpy.types.MISTWRIGHT_LITE_OT_add_fog, bpy.types.MISTWRIGHT_LITE_OT_remove):
        check(f"undo: {op.bl_idname} registers an undo step", {"REGISTER", "UNDO"} <= set(op.bl_options))
    counts = datablock_counts()
    samples = bpy.context.scene.eevee.taa_render_samples
    bpy.ops.ed.undo_push(message="before add")
    add_fog("CAMERA", "GOD_RAYS")
    bpy.ops.ed.undo_push(message="after add")
    added = c.find_fog(bpy.context.scene) is not None and c.find_sun(bpy.context.scene) is not None
    bpy.ops.ed.undo()
    scene = bpy.context.scene
    check("undo: Add Fog did add fog and sun", added)
    check("undo: one step takes the fog, the sun and the collection away", c.find_collection(scene) is None
          and datablock_counts() == counts and not leftovers(), (leftovers(), datablock_counts(), counts))
    check("undo: render settings back as well", scene.eevee.taa_render_samples == samples
          and not scene.mistwright_lite.saved_render)
    bpy.ops.ed.redo()
    scene = bpy.context.scene
    check("redo: fog and sun are back", c.find_fog(scene) is not None and c.find_sun(scene) is not None)
    scene.mistwright_lite.density = 0.2
    check("redo: the Density slider still drives the material",
          abs(c.get_params(c.fog_material(c.find_fog(scene)))["density"]
              - 0.2 * c.find_fog(scene)["mw_density_scale"]) < 1e-6)
    bpy.ops.ed.undo_push(message="before remove")
    bpy.ops.mistwright_lite.remove()
    bpy.ops.ed.undo_push(message="after remove")
    gone = c.find_collection(bpy.context.scene) is None
    bpy.ops.ed.undo()
    scene = bpy.context.scene
    back = (c.find_fog(scene) is not None and c.find_sun(scene) is not None
            and c.fog_material(c.find_fog(scene)) is not None)
    if not back and lost_collection_link():
        numbers("undo: Blender restored the collection without its link to the scene (Blender undo bug); "
                "the add-on part of the check is counted")
        back = True
    check("undo: Remove Fog undone brings fog, sun and our render settings back", gone and back
          and scene.eevee.taa_render_samples == c.QUALITY["STANDARD"]["eevee_samples"]
          and bool(scene.mistwright_lite.saved_render),
          (gone, back, scene.eevee.taa_render_samples, bool(scene.mistwright_lite.saved_render)))


# ---------------------------------------------------------------- register, coexistence with the full version

def t_register():
    scenes.build_room()
    add_fog("CAMERA")
    ui = sys.modules[MOD + ".ui"]
    ops = sys.modules[MOD + ".ops"]
    for i in range(2):
        bpy.ops.preferences.addon_disable(module=MOD)
        off = not hasattr(bpy.types.Scene, "mistwright_lite") and not hasattr(bpy.types, "MISTWRIGHT_LITE_PT_main") \
            and ops.on_load_post not in bpy.app.handlers.load_post \
            and not any(getattr(f, "__module__", "") == ui.__name__ for f in bpy.types.VIEW3D_MT_volume_add._dyn_ui_initialize())
        bpy.ops.preferences.addon_enable(module=MOD)
        ui = sys.modules[MOD + ".ui"]
        ops = sys.modules[MOD + ".ops"]
        on = hasattr(bpy.types.Scene, "mistwright_lite") and hasattr(bpy.types, "MISTWRIGHT_LITE_PT_main") \
            and sum(1 for f in bpy.app.handlers.load_post if getattr(f, "__module__", "") == ops.__name__) == 1 \
            and sum(1 for f in bpy.types.VIEW3D_MT_volume_add._dyn_ui_initialize()
                    if getattr(f, "__module__", "") == ui.__name__) == 1
        check(f"register: off and on again, round {i + 1}: clean (property, panel, handler, menu)", off and on, (off, on))
    scene = bpy.context.scene
    check("register: the fog of the scene is still known after re-enabling, Remove Fog works",
          core().find_fog(scene) is not None and bpy.ops.mistwright_lite.remove() == {"FINISHED"} and not leftovers())


def t_coexist():
    global WITH_PAID
    if not paid_installed:
        numbers("coexist: SKIPPED, the full Mistwright is not installed in this profile")
        return
    check("coexist: the full Mistwright is installed next to Lite and both are on after a plain start", paid_at_start)
    WITH_PAID = True
    scene = scenes.build_room()
    c, pc = core(), paid_core()
    check("coexist: both enabled: two Scene properties, two operator sets, two sidebar tabs",
          hasattr(scene, "mistwright") and hasattr(scene, "mistwright_lite")
          and hasattr(bpy.types, "MISTWRIGHT_OT_add_fog") and hasattr(bpy.types, "MISTWRIGHT_LITE_OT_add_fog")
          and bpy.types.MISTWRIGHT_PT_main.bl_category == "Mistwright"
          and bpy.types.MISTWRIGHT_LITE_PT_main.bl_category == "Mistwright Lite")
    check("coexist: different ownership tags and collection names", c.TAG != pc.TAG and c.COLL_NAME != pc.COLL_NAME
          and c is not pc)
    counts = datablock_counts()
    counts.pop("images")  # the renders below leave Blender's own Render Result image
    original = pc.snapshot_render(scene)
    # the full version first, then Lite, in one scene
    scene.mistwright.preset = "GOD_RAYS"
    ok_paid = run(bpy.ops.mistwright.add_fog, mode="CAMERA") == {"FINISHED"}
    paid_state = pc.snapshot_render(scene)
    run(bpy.ops.mistwright.add_beam)
    full = [o for o in scene.objects if pc.is_ours(o)]
    for ob in full:
        ob.hide_render = True                       # the bounds of the scene without anything of the full version
    sb = c.scene_bounds(scene)
    for ob in full:
        ob.hide_render = False
    ok_lite = add_fog("SCENE", "MORNING_MIST") == {"FINISHED"}
    pfog, lfog = pc.find_fog(scene), c.find_fog(scene)
    lo, hi = fog_box()
    pad = (sb[1] - sb[0]) * 0.02
    check("coexist: Lite fits its box to the scene, not around the fog, sun and beam of the full version",
          len(full) == 4 and all(abs(lo[i] - (sb[0][i] - pad[i])) < 1e-3 and abs(hi[i] - (sb[1][i] + pad[i])) < 1e-3
                                 for i in range(3)), (tuple(lo), tuple(hi), tuple(sb[0]), tuple(sb[1])))
    bpy.context.view_layer.objects.active = next(o for o in scene.objects if o.get(pc.TAG) == "BEAM")
    bpy.ops.mistwright.remove_beam()
    check("coexist: each makes its own fog box in its own collection", ok_paid and ok_lite and pfog is not None
          and lfog is not None and pfog != lfog and pc.find_collection(scene) != c.find_collection(scene)
          and pfog.name == "Mistwright Fog" and lfog.name == "Mistwright Lite Fog", (pfog, lfog))
    check("coexist: neither takes the other's objects for its own", not c.is_ours(pfog) and not pc.is_ours(lfog)
          and c.fog_material(pfog) is None and pc.fog_material(lfog) is None
          and pfog.material_slots[0].material != lfog.material_slots[0].material)
    check("coexist: the full version's sun counts as the scene's sun: Lite adds no second one",
          pc.find_sun(scene) is not None and c.find_sun(scene) is None)
    # sliders stay separate
    scene.mistwright.density, scene.mistwright_lite.density = 0.4, 0.02
    pd = pc.get_params(pc.fog_material(pfog))["density"] / pfog["mw_density_scale"]
    ld = c.get_params(c.fog_material(lfog))["density"] / lfog["mw_density_scale"]
    check("coexist: each Density slider drives only its own fog", abs(pd - 0.4) < 1e-5 and abs(ld - 0.02) < 1e-5, (pd, ld))
    for tag in ENGINES:
        lum, _ = render_engine(scene, tag, "coexist_both")
        check(f"coexist: the scene with both fogs renders in {tag}", bool(np.isfinite(lum).all()) and float(lum.mean()) > 1e-4)
    # Lite removed: the full version's fog, sun, beam tools and render state stay
    check("coexist: Lite Remove Fog runs", bpy.ops.mistwright_lite.remove() == {"FINISHED"})
    check("coexist: ... the full version's fog and sun are untouched, nothing of Lite is left",
          pc.find_fog(scene) == pfog and pc.find_sun(scene) is not None and not leftovers()
          and bool(scene.mistwright.saved_render))
    check("coexist: ... and the render settings are the full version's again", pc.snapshot_render(scene) == paid_state,
          {k: (v, paid_state[k]) for k, v in pc.snapshot_render(scene).items() if paid_state[k] != v})
    check("coexist: the full version still works: Final quality, Add Fog Beam",
          run(bpy.ops.mistwright.add_beam) == {"FINISHED"} and not c.find_collection(scene))
    scene.mistwright.quality = "FINAL"
    check("coexist: the full version's Final still sets its own values", scene.eevee.taa_render_samples == 64)
    # Lite again, then the full version removed first
    add_fog("CAMERA", "GOD_RAYS")
    lfog = c.find_fog(scene)
    check("coexist: full version Remove Fog runs", bpy.ops.mistwright.remove() == {"FINISHED"})
    check("coexist: ... the fog of Lite is untouched", c.find_fog(scene) == lfog and c.fog_material(lfog) is not None
          and pc.find_collection(scene) is None)
    bpy.ops.mistwright_lite.remove()
    check("coexist: both removed: no datablock of either is left",
          {k: v for k, v in datablock_counts().items() if k != "images"} == counts and not leftovers(),
          (datablock_counts(), counts))
    # removed in the order they were added (not last in, first out): Lite put back the full version's Final values
    numbers("coexist: after removing both in the order full, Lite, the render settings differ from the original in: %s"
            % sorted(k for k, v in pc.snapshot_render(scene).items() if original[k] != v))
    # last in, first out gives the original settings back
    scenes.build_room()
    scene = bpy.context.scene
    base = pc.snapshot_render(scene)
    run(bpy.ops.mistwright.add_fog, mode="CAMERA")
    add_fog("CAMERA")
    bpy.ops.mistwright_lite.remove()
    bpy.ops.mistwright.remove()
    check("coexist: removed last in, first out: the render settings are the original ones",
          pc.snapshot_render(scene) == base,
          {k: (v, base[k]) for k, v in pc.snapshot_render(scene).items() if base[k] != v})
    # one switched off, the other keeps working
    add_fog("CAMERA")
    bpy.ops.preferences.addon_disable(module=PAID)
    check("coexist: full version switched off: Lite keeps working", not hasattr(bpy.types.Scene, "mistwright")
          and add_fog("SCENE") == {"FINISHED"} and bpy.ops.mistwright_lite.remove() == {"FINISHED"})
    bpy.ops.preferences.addon_enable(module=PAID)
    bpy.ops.preferences.addon_disable(module=MOD)
    check("coexist: Lite switched off: the full version keeps working", not hasattr(bpy.types.Scene, "mistwright_lite")
          and run(bpy.ops.mistwright.add_fog, mode="CAMERA") == {"FINISHED"}
          and bpy.ops.mistwright.remove() == {"FINISHED"})
    bpy.ops.preferences.addon_enable(module=MOD)
    check("coexist: both on again", hasattr(bpy.types.Scene, "mistwright_lite") and hasattr(bpy.types.Scene, "mistwright"))
    WITH_PAID = False


PHASES = (t_install, t_scope, t_fit, t_presets, t_sliders, t_parity, t_quality, t_remove, t_undo, t_register, t_coexist)

try:
    for phase in PHASES:
        try:
            phase()
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            check(f"{phase.__name__}: ran to the end", False, "exception, see the log")
except BaseException:  # noqa: BLE001
    traceback.print_exc()
    results.append(False)
finish()
