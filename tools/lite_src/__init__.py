# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).
# Copyright (C) 2026 Mendbox Studio
# SPDX-License-Identifier: GPL-3.0-or-later
import bpy

from . import ops, props, ui

_classes = props.classes + ops.classes + ui.classes


def register():
    for cls in _classes:
        bpy.utils.register_class(cls)
    props.register_props()
    ui.register_menus()
    ops.register_handlers()


def unregister():
    ops.unregister_handlers()
    ui.unregister_menus()
    props.unregister_props()
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
