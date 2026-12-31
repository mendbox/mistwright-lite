# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).
# Copyright (C) 2026 Mendbox Studio
# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from bpy.app.handlers import persistent
from bpy.props import EnumProperty
from mathutils import Vector

from . import core, props
from .presets import FOG_PRESETS


def _redraw(context):
    """Operators run from a sidebar button with the mouse resting on it: the 3D views must be told to redraw."""
    wm = context.window_manager
    for window in (wm.windows if wm else ()):
        for area in window.screen.areas:
            if area.type in {"VIEW_3D", "PROPERTIES"}:
                area.tag_redraw()


def _fog_floor_center(scene, fog):
    return Vector((fog.location.x, fog.location.y, scene.mistwright_lite.floor_z))


def _place_new_sun(context, fog):
    """Before a sun is made: turn the sun settings to a direction from which light reaches the fog."""
    scene = context.scene
    settings = scene.mistwright_lite
    half = Vector(fog.scale)
    elevation, azimuth = core.pick_sun_direction(
        scene, context.evaluated_depsgraph_get(), Vector(fog.location) - half, Vector(fog.location) + half,
        settings.sun_elevation, settings.sun_azimuth)
    settings.sun_elevation, settings.sun_azimuth = elevation, azimuth


def fit_fog(operator, context, mode):
    """Add the fog or fit it anew."""
    scene = context.scene
    settings = scene.mistwright_lite
    is_new = core.find_fog(scene) is None
    try:
        fog, floor_z = core.add_fog(scene, mode, props.MAX_DISTANCE, context.evaluated_depsgraph_get())
    except RuntimeError as err:
        operator.report({"ERROR"}, str(err))
        return {"CANCELLED"}
    if is_new:
        props.apply_preset(scene, settings.preset)
    settings.floor_z = floor_z
    props.sync_fog(scene)
    props.sync_quality(scene)
    made_sun = False
    if is_new and FOG_PRESETS[settings.preset]["sun"] is not None and core.find_sun(scene) is None \
            and not core.scene_has_user_sun(scene):
        _place_new_sun(context, fog)
        props.sync_sun(scene, target=_fog_floor_center(scene, fog), create=True)
        made_sun = True
    _redraw(context)
    where = "the camera view" if mode == "CAMERA" else "the scene"
    operator.report({"INFO"}, f"Fog fitted to {where}" + (", sun added" if made_sun else ""))
    return {"FINISHED"}


class MISTWRIGHT_LITE_OT_add_fog(bpy.types.Operator):
    bl_idname = "mistwright_lite.add_fog"
    bl_label = "Add Fog"
    bl_description = ("Add fog fitted to what the camera sees or to the whole scene, with the chosen preset "
                      "and render settings. Press again to fit the fog anew")
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(name="Fit", items=[
        ("CAMERA", "Camera", "Fog only where the active camera looks: fastest to render"),
        ("SCENE", "Scene", "Fog around every visible object: for any camera angle")])

    @classmethod
    def description(cls, context, properties):
        if properties.mode == "CAMERA":
            return "Add fog only where the active camera looks (fastest). Press again after moving the camera"
        return "Add fog around every visible object of the scene, for any camera angle"

    def execute(self, context):
        return fit_fog(self, context, self.mode)


class MISTWRIGHT_LITE_OT_remove(bpy.types.Operator):
    bl_idname = "mistwright_lite.remove"
    bl_label = "Remove Fog"
    bl_description = ("Remove everything Mistwright Lite added: the fog, the sun and their collection, and put "
                      "the render settings back. Nothing of yours is touched")
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        # saved_render alone: our collection was deleted by hand and the render settings are still ours
        return core.find_collection(scene) is not None or bool(scene.mistwright_lite.saved_render)

    def execute(self, context):
        scene = context.scene
        removed = core.remove_all(scene)
        props.restore_render(scene)
        _redraw(context)
        self.report({"INFO"}, f"Mistwright Lite removed ({removed} objects), render settings restored")
        return {"FINISHED"}


@persistent
def on_load_post(*_args):
    """A file made on a machine where EEVEE volume shadows work, opened on one where they do not (see
    core.volume_shadows_work): the saved setting would hide all fog in EEVEE. Switch it off in the scenes
    Mistwright Lite has set up."""
    try:
        if core.volume_shadows_work():
            return
        for scene in bpy.data.scenes:
            settings = getattr(scene, "mistwright_lite", None)
            eevee = getattr(scene, "eevee", None)
            if settings is not None and settings.saved_render and getattr(eevee, "use_volumetric_shadows", False):
                eevee.use_volumetric_shadows = False
    except (ReferenceError, RuntimeError, AttributeError):
        pass


def register_handlers():
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)


def unregister_handlers():
    if on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load_post)


classes = (MISTWRIGHT_LITE_OT_add_fog, MISTWRIGHT_LITE_OT_remove)
