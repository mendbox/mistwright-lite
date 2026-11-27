# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).
# Copyright (C) 2026 Mendbox Studio
# SPDX-License-Identifier: GPL-3.0-or-later
"""Scene settings of the Lite version: the preset, Density, Color and the direction of the sun. Every change
is written straight into the fog material and the sun, so the sliders work live in the viewport. Everything
else of the look comes from the preset; the render quality is fixed (core.QUALITY)."""
import json
import math

import bpy
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, PointerProperty, StringProperty

from mathutils import Vector

from . import core
from .presets import DEFAULT_FOG_PRESET, FOG_PRESETS

# preset values copied one to one into the material value node of the same name
_FROM_PRESET = ("falloff", "noise_scale", "noise_amount", "noise_contrast", "anisotropy", "edge_fade")
MAX_DISTANCE = 100.0  # Fog to Camera: how far from the camera the fog box may reach, metres


def material_values(settings, fog_ob):
    """The material parameters for these settings (see core.MATERIAL_PARAMS). The fog of Lite stands still:
    no wind, no churn."""
    preset = FOG_PRESETS[settings.preset]
    values = {key: preset[key] for key in _FROM_PRESET}
    values["floor_z"] = settings.floor_z
    values["density"] = settings.density * fog_ob.get("mw_density_scale", 1.0)
    values.update(wind_x=0.0, wind_y=0.0, wind_z=0.0, churn=0.0)
    return values


def sync_fog(scene):
    """Write the settings into the fog material. Does nothing when the scene has no fog."""
    fog = core.find_fog(scene)
    mat = core.fog_material(fog)
    if mat is None:
        return False
    settings = scene.mistwright_lite
    core.set_params(mat, color=settings.color, **material_values(settings, fog))
    return True


def sync_sun(scene, target=None, create=False, look=False):
    """Aim our sun by the sun settings. Creates it only when asked to. look: also write the strength, softness
    and color of the preset into the light (on creation and when a preset is picked). The Direction and
    Elevation sliders only turn the sun: Lite has no sliders for the light itself, so what the user set in
    Blender's own Light properties must stay."""
    ob = core.find_sun(scene)
    s = scene.mistwright_lite
    sun = FOG_PRESETS[s.preset]["sun"]
    if sun is None or (ob is None and not create):
        return None
    if ob is None or look:
        return core.aim_sun(scene, target=target, elevation=s.sun_elevation, azimuth=s.sun_azimuth,
                            strength=sun["strength"], angle=math.radians(sun["angle"]), color=sun["color"])
    if target is not None:
        ob["mw_target"] = tuple(target)
    to_sun = core.sun_direction(s.sun_elevation, s.sun_azimuth)
    ob.location = Vector(ob["mw_target"]) + to_sun * core.SUN_DISTANCE
    ob.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    return ob


def sync_quality(scene):
    """Apply the fixed render settings for fog; the first time, remember what was there before.
    Does nothing while the scene has nothing of ours: the render settings are then left alone."""
    if core.find_collection(scene) is None:
        return None
    settings = scene.mistwright_lite
    self_shadow = True
    if not settings.saved_render:
        settings.saved_render = json.dumps(core.snapshot_render(scene))
    else:
        # fitted again: EEVEE volume shadows stay as they are. Lite has no switch for them, and a user whose
        # graphics card shows no fog with them has switched them off by hand in the render properties.
        self_shadow = bool(getattr(getattr(scene, "eevee", None), "use_volumetric_shadows", True))
    return core.apply_quality(scene, core.LITE_QUALITY, core.find_fog(scene), self_shadow)


def restore_render(scene):
    """Put back the render settings saved by sync_quality."""
    settings = scene.mistwright_lite
    if settings.saved_render:
        try:
            core.restore_render(scene, json.loads(settings.saved_render))
        except ValueError:
            pass
        settings.saved_render = ""
        return True
    return False


def apply_preset(scene, preset_id):
    """Copy the preset into the settings. The update callbacks carry the values on to the material and to our
    sun when it exists."""
    settings = scene.mistwright_lite
    preset = FOG_PRESETS[preset_id]
    settings.density = preset["density"]
    settings.color = preset["color"]
    if preset["sun"] is not None:
        settings.sun_elevation = math.radians(preset["sun"]["elevation"])
    sync_fog(scene)
    sync_sun(scene, look=True)


# The scene that owns the settings (self.id_data), not context.scene: a script, or a properties editor pinned
# to another scene, changes the settings of a scene that is not on screen.
def _on_fog(self, context):
    sync_fog(self.id_data)


def _on_sun(self, context):
    sync_sun(self.id_data)


def _on_preset(self, context):
    apply_preset(self.id_data, self.preset)


class MistwrightLiteSettings(bpy.types.PropertyGroup):
    preset: EnumProperty(
        name="Preset", description="A ready-made look. Picking one sets Density, Color and the sun. "
        "The full version of Mistwright has 10 presets",
        items=[(key, p["label"], p["description"]) for key, p in FOG_PRESETS.items()],
        default=DEFAULT_FOG_PRESET, update=_on_preset)
    density: FloatProperty(
        name="Density", description="How thick the fog is. Scaled to the depth of the fog box, so the same "
        "value looks the same in a room and in a street",
        default=0.06, min=0.0, soft_max=2.0, precision=3, step=1, update=_on_fog)
    color: FloatVectorProperty(
        name="Color", description="Color of the fog", subtype="COLOR", size=3, min=0.0, max=1.0,
        default=(1.0, 0.95, 0.88), update=_on_fog)
    floor_z: FloatProperty(options={"HIDDEN"}, default=0.0, update=_on_fog)  # set when the fog is fitted
    saved_render: StringProperty(options={"HIDDEN"})  # render settings from before Mistwright Lite, as JSON

    sun_elevation: FloatProperty(
        name="Elevation", description="Height of the sun above the horizon", subtype="ANGLE",
        default=math.radians(12), min=math.radians(1), max=math.radians(90), update=_on_sun)
    sun_azimuth: FloatProperty(
        name="Direction", description="Compass direction the light comes from. 0 = from +X, 90 = from +Y",
        subtype="ANGLE", default=math.radians(200), soft_min=0.0, soft_max=2 * math.pi, update=_on_sun)


classes = (MistwrightLiteSettings,)


def register_props():
    bpy.types.Scene.mistwright_lite = PointerProperty(type=MistwrightLiteSettings)


def unregister_props():
    del bpy.types.Scene.mistwright_lite
