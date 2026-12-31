# Mistwright Lite - Volumetric Fog & God Rays for Blender in One Click (free add-on, EEVEE and Cycles)

[![Blender 4.2+](https://img.shields.io/badge/Blender-4.2%2B-orange)](https://github.com/mendbox/mistwright-lite/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/mendbox/mistwright-lite)](https://github.com/mendbox/mistwright-lite/releases/latest)

![Mistwright Lite: free volumetric fog and god rays add-on for Blender](docs/media/mistwright-lite-cover.jpg)

Mistwright Lite is a free, open-source Blender add-on that puts volumetric fog and god rays into your shot with one button. Pick a preset, press **Fog to Camera**: the add-on places a fog box exactly around what your camera sees, builds the volume material, adds a sun for light shafts (in a room it finds the window by itself) and sets the render settings for EEVEE and Cycles together. **Remove Fog** takes it all away and puts your render settings back. For Blender 4.2 LTS, 4.5 LTS and 5.x.

**Works on Windows, macOS and Linux.**

[Download the latest release](https://github.com/mendbox/mistwright-lite/releases/latest)

**Get the full Mistwright: Draft/Final speed switch (Draft renders up to 45x faster in EEVEE), 22 presets, fog beams, god-ray aim through a window, wind animation and every look slider → [Gumroad](https://mendbox.gumroad.com/l/mistwright)**

## What Lite does

### One click: Fog to Camera

![Blender volumetric fog in one click: Fog to Camera fits the fog box to the camera view](docs/media/mistwright-fog_to_camera.webp)
*Fog in Blender usually means: add a cube, scale it by hand around the shot, build a volume shader, fix the render settings. Fog to Camera does all of it in one click and fits the box to the part of the scene the camera sees (up to 100 m), so a room keeps the fog inside its walls and a long street gets fog only where you look. Moved the camera? Press it again. **Fog to Scene** wraps all visible objects instead, for any camera angle. (The animations show the panel of the full version; the Lite panel has the same two buttons and fewer settings, see the screenshot below.)*

### Two presets: Morning Mist and God Rays

**Morning Mist** is a soft warm mist that thins out with height, under a low sun. **God Rays** is a thin even haze with a crisp sun: light shafts through windows and between trees. Density is scaled to the size of the fog box, so a preset looks the same in a small room and in a 100 m street. A preset adds a sun when your scene has none and puts it where its light reaches the fog: front right of the camera outdoors, through the window in a room.

### Density, Color and the sun, live

**Density** and **Color** of the fog, and the **Direction** and **Elevation** of the sun, are sliders on the panel (strength and color of the sun: Blender's own Light properties; picking a preset sets them again). The Rendered viewport follows while you drag.

![The Mistwright Lite panel in Blender's sidebar](docs/media/mistwright-lite-panel.png)
*The whole Lite panel: preset, two buttons, four sliders, Remove Fog.*

### EEVEE and Cycles from one material

![Blender fog that looks the same in EEVEE and Cycles](docs/media/mistwright-eevee_cycles.webp)
*One fog node tree drives both engines; switch the engine and the fog keeps its look. Measured with Lite on black surfaces (fog only), Blender 4.2, 4.5 and 5.2, Apple Silicon and Intel Mac: EEVEE / Cycles brightness 0.89 to 1.03, correlation 0.99. (Cycles adds bounce light on the walls; EEVEE has none.)*

### Remove Fog puts everything back

![Blender add-on that removes its fog and restores the render settings](docs/media/mistwright-remove_fog.webp)
*The fog, the sun, their collection and their data go, and the render settings you had before come back (EEVEE samples and volume settings, Cycles samples and steps). Your own objects are never touched. One Cmd+Z (Ctrl+Z on Windows and Linux) undoes Fog to Camera or Remove Fog in one step.*

## Lite vs Full

| Feature | Lite (free) | Full (paid) |
|---|:---:|:---:|
| Fog to Camera, Fog to Scene (auto-fit) | yes | yes, plus Re-fit and Max Distance |
| One fog material for EEVEE and Cycles | yes | yes |
| Presets | 2: Morning Mist, God Rays | 22 |
| Density and Color sliders | yes | yes |
| Automatic sun for light shafts, Direction and Elevation | yes | yes, plus Strength, Softness, Color |
| Remove Fog with the render settings restored, one-step undo | yes | yes |
| Render quality | one fixed setting (Standard) | **Draft / Final switch**: Draft up to 45x faster in EEVEE |
| Aim Through Selected (god rays through the window you pick) | - | yes |
| Fog beams (Stage Spot, Searchlight, Flashlight) | - | yes |
| Wind and churn animation | - (the fog stands still) | yes |
| Height falloff, noise, light glow, edge fade sliders | - (set by the preset) | yes |
| Fog Self-Shadow switch | - | yes |
| Windows, macOS, Linux | yes | yes |

## Only in the full version

Everything below is **paid**: it is in [the full Mistwright](https://mendbox.gumroad.com/l/mistwright), not in Lite.

### Draft / Final speed switch (full version)

![Mistwright Draft and Final render quality switch (full version)](docs/media/mistwright-draft_vs_final.webp)
*One switch sets the fog quality for both engines. Draft is for working, Final for the last render, and Draft already looks the same (pixel correlation 0.998 in EEVEE, 0.999 in Cycles). Measured with F12: EEVEE Draft 25x to 45x faster than Final, Cycles 6x to 12x. Lite has one fixed setting between the two.*

### 22 presets (full version)

![Mistwright fog presets for Blender (full version)](docs/media/mistwright-presets.webp)
*Morning Mist, Ground Fog, God Rays, Dusty Interior, Underwater, Smoke Haze, Night Fog, Desert Heat Haze, Forest Shafts, Cinematic Haze, Sunset Haze, Sandstorm, Swamp, Toxic Green, Snow Whiteout, Volcanic Ash, Neon Night, Stage Haze, Deep Sea, Blue Dawn, Graveyard, Warm Dust. Lite has Morning Mist and God Rays.*

### God-ray aim: Aim Through Selected (full version)

![Blender god rays aimed through a window in one click (full version)](docs/media/mistwright-aim_through.webp)
*Select a window, click once, and the sun turns so its light comes from outside through it. Strength, Softness and Color of the sun are sliders.*

### Fog beams (full version)

![Blender volumetric spot light beam with fog (full version)](docs/media/mistwright-fog_beam.webp)
*Add Fog Beam adds a spot light with its own cone of fog: Stage Spot, Searchlight or Flashlight. The beam follows when you move, rotate or animate the light.*

### Wind and churn (full version)

![Animated drifting fog in Blender (full version)](docs/media/mistwright-wind.webp)
*Wind Speed, Wind Direction, Rise and Churn move the fog when the animation plays. In Lite the fog stands still.*

### Every look slider (full version)

![Forest light shafts in Blender with tuned fog (full version)](docs/media/mistwright-forest.webp)
*Light Glow, Floor Height, Height Falloff (fog that hugs the ground), Noise Amount, Size and Contrast, Edge Fade. In Lite the preset sets them.*

**→ [Get the full Mistwright](https://mendbox.gumroad.com/l/mistwright)**

## Install (Blender 4.2 and newer)

1. Download the zip from [Releases](https://github.com/mendbox/mistwright-lite/releases/latest). **Do not unzip it.** Safari on macOS unzips downloads automatically: turn off "Open safe files after downloading" in Safari settings, or use another browser.
2. **Edit > Preferences > Get Extensions**, arrow menu at the top right, **Install from Disk**, pick the zip.
3. In the 3D Viewport press `N`, open the **Mistwright Lite** tab.
4. Pick a preset (God Rays for light shafts in a room, Morning Mist outdoors) and press **Fog to Camera**. Look in the Rendered viewport or press F12.

Also in the Add menu: Shift+A > Volume > Mistwright Lite Fog (Camera) / (Scene).

Lite and the full Mistwright can be installed at the same time: each has its own sidebar tab, its own collection and its own settings, and neither touches the fog of the other.

## Platforms

Blender 4.2 and newer (4.2 LTS, 4.5 LTS, 5.x) on Windows, macOS (Apple Silicon and Intel) and Linux. Pure Python, no compiled parts, no internet. Lite 1.0.0 was tested on Blender 4.2, 4.5 and 5.2 on macOS (Apple Silicon), on Blender 4.2 and 4.5 on an Intel Mac, and on Blender 4.2, 4.5 and 5.2 on Windows x64 (there with Cycles renders: the test machine has no graphics card for EEVEE).

## Honest limits

- **The fog of Lite does not move.** Wind and churn are in the full version.
- **One render quality.** Lite sets 32 EEVEE samples with 64 fog steps and 64 Cycles samples with denoising, and puts your own values back on Remove Fog. You can raise the samples by hand in the render properties; pressing Fog to Camera or Fog to Scene again sets the Standard values again. The Draft / Final switch is in the full version.
- **Intel Macs: no fog self-shadow.** On Intel Macs (AMD graphics) EEVEE renders no volume at all with volume shadows on, so Mistwright Lite keeps them off there and the panel says so. Thick fog is then slightly brighter in EEVEE; sun shafts look the same. Cycles is not affected.
- **No fog in EEVEE on another graphics card?** Switch off Render Properties > Volumes > Shadows by hand; Lite leaves it off when you fit the fog again (the full version has a switch for it).
- EEVEE has no bounce light: a closed room lit through one window is darker around the shaft than in Cycles. That is the lighting, not the fog.
- A room without any opening lets no sunlight in: open a window or add a light.
- A scene that already has a sun keeps it: Lite adds no second one, so the Direction and Elevation sliders do not show. Rotate your own sun.
- Lite and the full Mistwright in ONE scene: remove the fog in the reverse order you added it (last added, first removed), or the render settings of the one removed first come back instead of your own.
- Animated camera: fit the fog with the camera at its widest view, or use Fog to Scene.

## FAQ

**EEVEE or Cycles?** Both, from one material.
**Do I have to scale a box?** No. Fog to Camera fits it; press it again after the camera moves.
**Will it change my scene?** It adds a collection "Mistwright Lite" (fog box, sun) and sets render samples. Remove Fog deletes only that and restores your render settings.
**Is it really free?** Yes: GPL-3.0-or-later, no account, no time limit, commercial use allowed.
**Can I upgrade later?** Yes. Install the full Mistwright next to Lite, press Remove Fog in Lite and Fog to Camera in the full version.

## Development

The package `mistwright_lite/` is generated from the full version's source by `tools/build_lite.py` (the Lite-only files are in `tools/lite_src/`). `./build.sh` builds and validates the zip. `tests/run_all_versions.sh` installs the built zip (and the full version next to it) into a throwaway Blender profile and runs `tests/test_lite.py` on Blender 5.2, 4.2 and 4.5: fitting, presets, sliders, EEVEE and Cycles renders, the Intel Mac path, removal, undo, coexistence with the full version. `gui-test/run_gui.sh` clicks Fog to Camera in a real Blender window.

## License and support

GPL-3.0-or-later, see [LICENSE](LICENSE). Made by Mendbox Studio. Support: support@mendboxstudio.com

**Want Draft/Final, 22 presets, fog beams and god-ray aim? → [Get the full Mistwright](https://mendbox.gumroad.com/l/mistwright)**
