"""Generate Mistwright Lite (this repository) from the full Mistwright source in ../mistwright.

Lite = the same fog box, the same one material for EEVEE and Cycles and the same fitting code as the full
version: Fog to Camera, Fog to Scene, 2 presets (Morning Mist, God Rays) with their automatic sun, the Density and
Color sliders, the Direction and Elevation of the sun, Remove Fog with the render settings put back.
Paid only (the code is not in Lite): the Draft/Final switch (Lite has one fixed "Standard" setting between the
two), the other 8 presets, fog beams (beam.py is not copied), Aim Through Selected and the sun buttons, the Look
sliders (height, noise, glow, edge fade), fog animation (the material of Lite has a static 3D noise: no time node,
no drift), Re-fit with Max Distance, the Fog Self-Shadow switch, the render-properties panel.

What comes from where:
  core.py      the full version's core.py at PAID_REF, patched below (names, one quality, no beams, no time driver)
  presets.py   the two Lite presets, read out of the full version's presets.py (wind and churn left out)
  __init__.py, props.py, ops.py, ui.py   tools/lite_src/ (written for Lite; far smaller than the full ones)
  tests/scenes.py, tests/common.py       the full version's test scenes and render helpers, unchanged
The source is read from git (git show PAID_REF:path), never from the working tree of ../mistwright, so work in
progress there cannot leak into Lite. This script stops when the full source is not what it was written for
(a new file in the package, a patch anchor that moved, a preset key it does not know).

Lite coexists with the full Mistwright: its own extension id (mistwright_lite), Scene property, operator prefix,
class names, sidebar tab, collection, object names and ownership tag.

Nothing is published by this script. Usage: python3 tools/build_lite.py [paid git ref]   (plain python3, never
-O: the guards are asserts)
Only what it generates is replaced (the package, tests/scenes.py, tests/common.py, LICENSE); README.md,
LISTING-LITE.md, tests/test_lite.py, marketing/, docs/ and .git are never touched.
"""
import ast
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
PAID = os.path.join(os.path.dirname(OUT), "mistwright")
PAID_REF = sys.argv[1] if len(sys.argv) > 1 else "54a1c88"   # Mistwright 0.1.3
LITE_ID = "mistwright_lite"
LITE_NAME = "Mistwright Lite - Volumetric Fog & God Rays (Free)"
LITE_TAGLINE = "One-click fog fitted to your camera, EEVEE and Cycles"
VERSION = "1.0.3"
FULL_URL = "https://mendbox.gumroad.com/l/mistwright"   # the full version (live since 2026-11-27)
SITE = "https://github.com/mendbox/mistwright-lite"
PKG = os.path.join(OUT, LITE_ID)
LITE_PRESETS = ("MORNING_MIST", "GOD_RAYS")
# one fixed render setting, between the full version's Draft (16 / 32 / 16) and Final (64 / 128 / 128)
LITE_QUALITY = ('"STANDARD": dict(eevee_samples=32, tile_size="4", volume_samples=64, shadow_samples=8,\n'
                '                     cycles_samples=64, step_rate=2.0, max_steps=512),')
PAID_FILES = {"LICENSE", "__init__.py", "beam.py", "blender_manifest.toml", "core.py", "ops.py", "presets.py",
              "props.py", "ui.py"}
PRESET_KEYS = {"label", "description", "density", "falloff", "noise_scale", "noise_amount", "noise_contrast",
               "anisotropy", "wind_speed", "wind_rise", "churn", "color", "edge_fade", "sun"}
PRESET_DROPPED = ("wind_speed", "wind_rise", "churn")
HEADER = "# Mistwright Lite - one-click volumetric fog and god rays for Blender (free version of Mistwright).\n"
PAID_HEADER = "# Mistwright - fast volumetric fog and god rays for Blender.\n"


def git(*args):
    return subprocess.run(["git", "-C", PAID, *args], check=True, capture_output=True, text=True).stdout


def paid(path):
    return git("show", f"{PAID_REF}:{path}")


def sub(text, old, new):
    """Replace the anchor, which must be in the text exactly once."""
    assert text.count(old) == 1, "patch anchor found %d times, expected once: %r" % (text.count(old), old[:80])
    return text.replace(old, new)


def cut(text, start, end, new=""):
    """Replace text[start:end) (end not included); both anchors must be there exactly once, in this order."""
    for a in (start, end):
        assert text.count(a) == 1, "cut anchor found %d times, expected once: %r" % (text.count(a), a[:80])
    i, j = text.index(start), text.index(end)
    assert i < j, "cut anchors out of order: %r" % start[:80]
    return text[:i] + new + text[j:]


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def make_core():
    t = paid("mistwright/core.py")
    t = sub(t, PAID_HEADER, HEADER)
    t = sub(t, 'COLL_NAME = "Mistwright"\n', 'COLL_NAME = "Mistwright Lite"\n')
    t = sub(t, 'BOX_NAME = "Mistwright Fog"\n', 'BOX_NAME = "Mistwright Lite Fog"\n')
    t = sub(t, 'MAT_NAME = "Mistwright Fog"\n', 'MAT_NAME = "Mistwright Lite Fog"\n')
    t = sub(t, 'SUN_NAME = "Mistwright Sun"\n', 'SUN_NAME = "Mistwright Lite Sun"\n')
    # its own tag: the full version, enabled next to Lite, must not take (or remove) the fog of Lite as its own
    t = sub(t, 'TAG = "mistwright"   ', 'TAG = "mistwright_lite"')
    t = sub(t, 'KIND_FOG, KIND_SUN, KIND_BEAM, KIND_BEAM_CONE = "FOG", "SUN", "BEAM", "BEAM_CONE"\n'
               'KINDS = (KIND_FOG, KIND_SUN, KIND_BEAM, KIND_BEAM_CONE)\n',
            'KIND_FOG, KIND_SUN = "FOG", "SUN"\nKINDS = (KIND_FOG, KIND_SUN)\n')
    t = sub(t, "Delete the fog, the sun, the beams, their data", "Delete the fog, the sun, their data")
    t = sub(t, "# through our fog box or a beam cone", "# through our fog box")
    # no animation in Lite: the noise is a static 3D noise on the world position
    t = cut(t, '    "churn": 0.5,', '    "anisotropy": 0.4,')
    t = cut(t, "def _time_node(nt, x, y):", "def _volume_outputs(")
    t = cut(t, "    seconds = _time_node(", '    noise = nt.nodes.new("ShaderNodeTexNoise")')
    t = sub(t, 'noise.noise_dimensions = "4D"', 'noise.noise_dimensions = "3D"')
    t = sub(t, 'link(moved.outputs[0], noise.inputs["Vector"])', 'link(position, noise.inputs["Vector"])')
    t = sub(t, '    link(_math(nt, "MULTIPLY", seconds, _value(nt, "churn", -700, -350), -500, -350), noise.inputs["W"])\n', "")
    t = sub(t, "height falloff * animated noise * side fade", "height falloff * noise * side fade")
    t = sub(t, "def build_material(fps=24.0):", "def build_material():")
    t = sub(t, "build_material(scene.render.fps / scene.render.fps_base)", "build_material()")
    t = sub(t, "    set_time_driver(mat, fps)\n", "")
    t = cut(t, "def set_time_driver(mat, fps):", "def set_params(mat, color=None, **values):")
    # one quality
    t = cut(t, '    "DRAFT": dict(', "}\n\n# Every render setting apply_quality may write", "    " + LITE_QUALITY + "\n")
    t = sub(t, "QUALITY = {\n", 'LITE_QUALITY = "STANDARD"  # the only one in Lite; the full version has a '
                                "fast and a clean one\nQUALITY = {\n")
    t = sub(t, 'def apply_quality(scene, quality="DRAFT", fog_ob=None, self_shadow=True):',
            'def apply_quality(scene, quality=LITE_QUALITY, fog_ob=None, self_shadow=True):')
    t = cut(t, "# Without EEVEE volume shadows the thick fog of a beam", "def _render_owners(scene):")
    # the fog, sun and beams of the full Mistwright (enabled next to Lite, in the same scene) are no scene
    # geometry either: the box is not fitted around them and the rays that look for sunlight pass through them
    t = sub(t, "def owned_objects(scene):",
            'FULL_TAG = "mistwright"     # the ownership tag of the full version\n\n\n'
            "def is_fog_helper(ob):\n"
            '    """Ours, or an object the full Mistwright made."""\n'
            "    return is_ours(ob) or ob.get(FULL_TAG) is not None\n\n\n"
            "def owned_objects(scene):")
    t = sub(t, "if ob.type in _BOUND_TYPES and not is_ours(ob) and not ob.hide_render and ob.visible_get():",
            "if ob.type in _BOUND_TYPES and not is_fog_helper(ob) and not ob.hide_render and ob.visible_get():")
    t = sub(t, "if is_ours(source) or source.hide_render:", "if is_fog_helper(source) or source.hide_render:")
    t = sub(t, "if maker is not None and (is_ours(maker) or maker.hide_render or not maker.visible_get()):",
            "if maker is not None and (is_fog_helper(maker) or maker.hide_render or not maker.visible_get()):")
    t = sub(t, "if ob is None or not is_ours(ob.original):", "if ob is None or not is_fog_helper(ob.original):")
    low = t.lower()
    for word in ("beam", "draft", "set_time_driver", "driver_add"):
        assert word not in low, "the Lite core still mentions %r" % word
    names = {n.name for n in ast.parse(t).body if isinstance(n, ast.FunctionDef)}
    need = {"find_collection", "find_fog", "find_sun", "fog_material", "add_fog", "aim_sun", "pick_sun_direction",
            "scene_has_user_sun", "remove_all", "set_params", "get_params", "snapshot_render", "restore_render",
            "apply_quality", "volume_shadows_work", "eevee_engine_id", "scene_bounds", "frustum_points"}
    assert need <= names, "the full core lost functions Lite uses: %s" % sorted(need - names)
    return t


def make_presets():
    scope = {}
    exec(paid("mistwright/presets.py"), scope)  # plain data, no imports
    full = scope["FOG_PRESETS"]
    for pid, preset in full.items():
        assert set(preset) == PRESET_KEYS, "preset %s has keys this script does not know: %s" % (
            pid, sorted(set(preset) ^ PRESET_KEYS))
    assert scope["DEFAULT_FOG_PRESET"] == LITE_PRESETS[0]
    lines = [HEADER, "# Copyright (C) 2026 Mendbox Studio\n", "# SPDX-License-Identifier: GPL-3.0-or-later\n",
             '"""The two fog presets of Lite (the full version of Mistwright has 10, and fog beam presets). '
             'Angles are in\ndegrees. Generated by tools/build_lite.py from the full version\'s presets."""\n\n',
             "FOG_PRESETS = {\n"]
    for pid in LITE_PRESETS:
        preset = {k: v for k, v in full[pid].items() if k not in PRESET_DROPPED}
        assert preset["sun"] is not None, "Lite presets come with a sun"
        lines.append('    "%s": dict(\n' % pid)
        for key, value in preset.items():
            lines.append("        %s=%r,\n" % (key, value))
        lines.append("    ),\n")
    lines += ["}\n", 'DEFAULT_FOG_PRESET = "%s"\n' % LITE_PRESETS[0]]
    return "".join(lines)


def make_manifest():
    t = paid("mistwright/blender_manifest.toml")
    t = sub(t, 'id = "mistwright"', 'id = "%s"' % LITE_ID)
    version = [line for line in t.splitlines() if line.startswith("version = ")]
    assert len(version) == 1
    t = sub(t, version[0], 'version = "%s"' % VERSION)
    t = sub(t, 'name = "Mistwright - Fast Volumetric Fog & God Rays"', 'name = "%s"' % LITE_NAME)
    t = sub(t, 'tagline = "One-click fog fitted to your camera, Draft and Final switch"', 'tagline = "%s"' % LITE_TAGLINE)
    t = sub(t, 'website = "https://mendboxstudio.com"', 'website = "%s"' % SITE)
    assert 'license = ["SPDX:GPL-3.0-or-later"]' in t and "blender_version_max" not in t
    assert 'blender_version_min = "4.2.0"' in t
    assert len(LITE_TAGLINE) <= 64 and not LITE_TAGLINE.endswith(".")
    return t


def main():
    files = set(git("ls-tree", "--name-only", PAID_REF, "mistwright/").split())
    files = {os.path.basename(f) for f in files}
    assert files == PAID_FILES, "the full package has other files than this script knows: %s" % sorted(files ^ PAID_FILES)
    # the settings and operators the Lite sources mirror must still be in the full version
    props, ops = paid("mistwright/props.py"), paid("mistwright/ops.py")
    for anchor in ("density: FloatProperty(", "color: FloatVectorProperty(", "sun_elevation: FloatProperty(",
                   "sun_azimuth: FloatProperty(", 'values["density"] = settings.density * fog_ob.get("mw_density_scale", 1.0)'):
        assert anchor in props, "full props.py changed: %r" % anchor
    for anchor in ("def fit_fog(operator, context, mode):", "def _place_new_sun(context, fog):", "def on_load_post("):
        assert anchor in ops, "full ops.py changed: %r" % anchor

    generated = {"core.py": make_core(), "presets.py": make_presets(), "blender_manifest.toml": make_manifest()}
    shutil.rmtree(PKG, ignore_errors=True)  # only now: a patch that no longer fits has stopped the script above
    for name, text in generated.items():
        write(os.path.join(PKG, name), text)
    for name in ("__init__.py", "props.py", "ops.py", "ui.py", "feedback.py", "upsell.py"):
        with open(os.path.join(HERE, "lite_src", name)) as f:
            text = f.read()
        assert text.startswith(HEADER) or name == "upsell.py"
        if name == "ui.py":
            text = sub(text, "@FULL_URL@", FULL_URL)
        write(os.path.join(PKG, name), text)
    license_text = paid("mistwright/LICENSE")
    assert "GNU GENERAL PUBLIC LICENSE" in license_text and "Version 3" in license_text
    write(os.path.join(PKG, "LICENSE"), license_text)
    write(os.path.join(OUT, "LICENSE"), license_text)
    for name in ("scenes.py", "common.py"):
        write(os.path.join(OUT, "tests", name), paid("tests/" + name))
    for name in sorted(os.listdir(PKG)):
        if name.endswith(".py"):
            with open(os.path.join(PKG, name)) as f:
                text = f.read()
            compile(text, name, "exec")
            for word in ("bpy.types.Scene.mistwright =", '"mistwright.', "MISTWRIGHT_OT_", "MISTWRIGHT_PT_",
                         "scene.mistwright.", "scene.mistwright\n"):
                assert word not in text, "%s uses a name of the full version: %r" % (name, word)
    print("Mistwright Lite %s generated from mistwright@%s (%s) in %s" % (
        VERSION, PAID_REF, git("log", "-1", "--format=%h %s", PAID_REF).strip(), PKG))


if __name__ == "__main__":
    main()
