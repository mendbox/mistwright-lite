# GUI smoke test of Mistwright Lite: the installed zip, the sidebar tab, a REAL click on Fog to Camera in a Rendered
# viewport (mouse left resting on the button), the wire box in Solid, a real click on Remove Fog.
#   gui-test/run_gui.sh            (Blender 5.2; results in gui-test/shots/results.jsonl and *.png)
# Button coordinates: window pixels, y from the top, Retina, 1500 pt wide window, read off shot 01.
import math
import os
import sys

import bpy
from mathutils import Euler

import scenes  # tests/scenes.py (the driver puts tests/ on sys.path)

VTAG = "%d%d" % bpy.app.version[:2]
FOG_CAM = tuple(int(v) for v in os.environ.get("GUI_FOG_CAM", "2180,301").split(","))
REMOVE = tuple(int(v) for v in os.environ.get("GUI_REMOVE", "2180,733").split(","))   # with the fog and its sun
PARK = (1000, 900)                           # in the 3D viewport


def safe_reset():
    """Empty the file in place, keep the window, the screen and the preferences (the factory settings would
    switch the installed extension off)."""
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights,
                 bpy.data.worlds):
        for block in list(coll):
            coll.remove(block)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    scene = bpy.data.scenes[0]
    scene.mistwright_lite.saved_render = ""
    scene.cycles.device = "CPU"
    return scene


scenes.reset = safe_reset


def lite():
    return sys.modules["bl_ext.user_default.mistwright_lite"]


def view(D, shading, camera=True):
    sp = D.area().spaces.active
    sp.show_region_ui = True
    sp.shading.type = shading
    r3 = sp.region_3d
    if camera:
        r3.view_perspective = "CAMERA"
    else:
        r3.view_perspective = "PERSP"
        r3.view_location = (0, 0, 1.5)
        r3.view_distance = 16.0
        r3.view_rotation = Euler((math.radians(62), 0, math.radians(-40)), "XYZ").to_quaternion()


def plan(D):
    yield 1.0
    core = lite().core
    with D.ctx():
        scenes.build_room()
        for ob in bpy.context.selected_objects:
            ob.select_set(False)
        bpy.context.view_layer.update()
        bpy.ops.ed.undo_push(message="gui scene")
    scene = bpy.context.scene
    before = core.snapshot_render(scene)
    view(D, "RENDERED")
    for _ in range(10):
        yield 0.5
        try:
            D.region(rtype="UI").active_panel_category = "Mistwright Lite"
        except Exception as e:  # noqa: BLE001
            D.log("tab retry", e)
            continue
        if D.region(rtype="UI").active_panel_category == "Mistwright Lite":
            break
    yield 4.0
    enabled = any(k.endswith("mistwright_lite") for k in bpy.context.preferences.addons.keys())
    ev = D.shot(VTAG + "_01_panel_before_click")
    D.row(1, enabled and D.region(rtype="UI").active_panel_category == "Mistwright Lite", ev,
          f"enabled {enabled}, tab {D.region(rtype='UI').active_panel_category}, "
          f"header '{lite().ui.MISTWRIGHT_LITE_PT_main.bl_label}'")

    yield from D.clickt(*FOG_CAM)            # the mouse stays on the button
    yield 6.0
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots", VTAG + "_02_after_click_mouse_on_button.png")
    with bpy.context.temp_override(window=D.win):
        bpy.ops.screen.screenshot(filepath=path)     # no redraw forced: the click itself must have redrawn
    fog, sun = core.find_fog(scene), core.find_sun(scene)
    D.row(2, fog is not None and sun is not None and fog.display_type == "WIRE", path,
          f"click at {FOG_CAM}: fog {fog and fog.name}, sun {sun and sun.name}, EEVEE samples "
          f"{scene.eevee.taa_render_samples}, volume shadows {scene.eevee.use_volumetric_shadows}")

    view(D, "SOLID", camera=False)
    yield 2.0
    ev = D.shot(VTAG + "_03_solid_wire_box")
    coll = core.find_collection(scene)
    D.row(3, coll is not None and coll.name == "Mistwright Lite", ev,
          f"collection {coll and coll.name}: {sorted(o.name for o in coll.objects) if coll else []}")

    if REMOVE != (0, 0):
        view(D, "RENDERED")
        yield 3.0
        yield from D.clickt(*REMOVE)
        yield 3.0
        ev = D.shot(VTAG + "_04_after_remove_click")
        D.row(4, core.find_collection(scene) is None and core.snapshot_render(scene) == before, ev,
              f"click at {REMOVE}: collection {core.find_collection(scene)}, render settings back "
              f"{core.snapshot_render(scene) == before}")
        # one Cmd+Z brings the fog back, a second one takes the click on Fog to Camera away
        yield from D.keyt("Z", *PARK, oskey=True)
        yield 2.5
        scene = bpy.context.scene
        back = core.find_fog(scene) is not None and core.find_sun(scene) is not None
        ev = D.shot(VTAG + "_05_undo_remove")
        yield from D.keyt("Z", *PARK, oskey=True)
        yield 2.5
        scene = bpy.context.scene
        gone = core.find_collection(scene) is None and core.snapshot_render(scene) == before \
            and "floor" in bpy.data.objects
        ev2 = D.shot(VTAG + "_06_undo_add")
        D.row(5, back and gone, ev + " " + ev2, f"Cmd+Z after Remove Fog: fog and sun back {back}; second Cmd+Z: "
              f"fog gone, render settings as before, scene kept {gone}")
