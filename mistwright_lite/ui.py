# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).
# Copyright (C) 2026 Mendbox Studio
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tomllib

import bpy
from bpy.types import Panel

from . import core, feedback, upsell

ADDON_NAME = "Mistwright Lite"  # the name of the sidebar tab; the store name is in the manifest
FULL_URL = "https://mendbox.gumroad.com/l/mistwright"
# what the full version adds, cut into lines that fit the sidebar
FULL_LINES = ("Full version: Draft/Final speed", "switch, 10 presets, fog beams,", "god-ray aim. Mendbox Studio")
NO_SELF_SHADOW = "No fog self-shadow on Intel Macs"


def _version():
    try:
        with open(os.path.join(os.path.dirname(__file__), "blender_manifest.toml"), "rb") as f:
            return tomllib.load(f).get("version", "?")
    except (OSError, ValueError):
        return "?"


VERSION = _version()


def quality_summary():
    """Two short lines with the fixed render settings Lite has set."""
    q = core.QUALITY[core.LITE_QUALITY]
    return (f"EEVEE: {q['eevee_samples']} samples, {q['volume_samples']} fog steps",
            f"Cycles: {q['cycles_samples']} samples, denoise")


def draw_full_version(layout):
    box = layout.box()
    col = box.column(align=True)
    for line in FULL_LINES:
        col.label(text=line)
    upsell.draw_locked(layout, "Locked", "LOCKED",
                       ("10 Presets", "Fog Beams", "God-Ray Aim", "Draft / Final Switch"))
    upsell.draw_full(layout)


class MISTWRIGHT_LITE_PT_main(Panel):
    bl_label = f"Mistwright Lite v{VERSION}"
    bl_idname = "MISTWRIGHT_LITE_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = ADDON_NAME

    @feedback.below
    def draw(self, context):
        scene = context.scene
        settings = scene.mistwright_lite
        fog = core.find_fog(scene)
        layout = self.layout
        col = layout.column()
        col.prop(settings, "preset", text="")
        big = col.column(align=True)
        big.scale_y = 1.5
        big.operator("mistwright_lite.add_fog", text="Fog to Camera", icon="VIEW_CAMERA").mode = "CAMERA"
        big.operator("mistwright_lite.add_fog", text="Fog to Scene", icon="SCENE_DATA").mode = "SCENE"
        if fog is None and scene.camera is None:
            col.label(text="No camera: use Fog to Scene", icon="INFO")
        if core.find_collection(scene) is None:
            if settings.saved_render:  # our collection was deleted by hand: our render settings are still on
                col.separator()
                col.operator("mistwright_lite.remove", text="Restore Render Settings", icon="LOOP_BACK")
            draw_full_version(layout)
            return
        if fog is not None:
            look = layout.column()
            look.use_property_split = True
            look.use_property_decorate = False
            look.prop(settings, "density")
            look.prop(settings, "color")
        if core.find_sun(scene) is not None:
            sun = layout.column()
            sun.use_property_split = True
            sun.use_property_decorate = False
            sun.prop(settings, "sun_azimuth")
            sun.prop(settings, "sun_elevation")
        info = layout.column(align=True)
        info.label(text="Render quality: Standard")
        for line in quality_summary():
            info.label(text=line)
        if not core.volume_shadows_work():  # EEVEE renders no fog at all with volume shadows on such a machine
            info.label(text=NO_SELF_SHADOW, icon="INFO")
        layout.operator("mistwright_lite.remove", icon="TRASH")
        draw_full_version(layout)


def draw_add_menu(self, context):
    self.layout.separator()
    self.layout.operator("mistwright_lite.add_fog", text="Mistwright Lite Fog (Camera)",
                         icon="VIEW_CAMERA").mode = "CAMERA"
    self.layout.operator("mistwright_lite.add_fog", text="Mistwright Lite Fog (Scene)",
                         icon="SCENE_DATA").mode = "SCENE"


classes = (MISTWRIGHT_LITE_PT_main,)
classes = upsell.classes + classes



def register_menus():
    bpy.types.VIEW3D_MT_volume_add.append(draw_add_menu)


def unregister_menus():
    bpy.types.VIEW3D_MT_volume_add.remove(draw_add_menu)
