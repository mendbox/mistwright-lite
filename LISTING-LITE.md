# Mistwright Lite - store listings (GitHub, Blendkit free, itch.io free, Gumroad $0)

Version 1.0.0, zip `dist/mistwright-lite-1.0.0.zip` (build: `python3 tools/build_lite.py && ./build.sh`).
Published 2026-11-27 on GitHub, Blendkit (in validation), itch.io and Gumroad: see "Status per store".

## Rules for every text here

- Display name is "Mistwright Lite - keyword phrase", never the bare brand.
- Full-version link, top and bottom of every page: **https://mendbox.gumroad.com/l/mistwright** on GitHub and Gumroad
  (also the button in the add-on, `FULL_URL` in `tools/build_lite.py`). itch.io: link the itch page of the full version,
  https://mendbox.itch.io/mistwright . Blendkit: no links to other stores in the text, say "the full Mistwright on
  Blendkit". Other live pages of the full version: Etsy https://www.etsy.com/listing/4626709045 , site
  https://mendbox.gumroad.com/l/mistwright .
- Platform line: **Blender 4.2+, Windows, macOS (Apple Silicon and Intel), Linux. Tested on Intel Mac and Windows x64.**
  Lite 1.0.0 test record (2026-11-27, tests/test_lite.py with the full 0.1.3 installed next to it): Apple Silicon
  5.2.2 / 4.2.23 / 4.5.14 130/130 each; Intel Mac (Radeon, real no-volume-shadows path) 4.2.23 / 4.5.14 130/130 each;
  Windows x64 VM without a GPU (MW_LITE_ENGINES=cycles) 4.2.23 / 4.5.14 / 5.2.2 116/116 each. Linux not run.
- Only measured numbers (tests/out/run/*.log NUMBERS lines; the Draft / Final numbers are the full version's, from
  `../mistwright/LISTING.md`, and are always labelled "full version").
- Every feature paragraph has its GIF right under it. Paid features are in their own block with "(full version)" in
  every heading: nobody may think Lite has them.
- No .zip file names in buyer text on stores (GitHub README is the exception: it tells which file to download).

## What is in Lite, what is paid

| | Lite (free) | Full (paid) |
|---|---|---|
| Fog to Camera, Fog to Scene (auto-fit) | yes | yes, plus Re-fit and Max Distance |
| One fog material for EEVEE and Cycles | yes | yes |
| Presets | 2: Morning Mist, God Rays | 10 |
| Density and Color sliders | yes | yes |
| Automatic sun for light shafts, Direction and Elevation | yes | yes, plus Strength, Softness, Color |
| Remove Fog with the render settings restored, one-step undo | yes | yes |
| Render quality | one fixed setting (Standard) | Draft / Final switch |
| Aim Through Selected | - | yes |
| Fog beams | - | yes |
| Wind and churn animation | - | yes |
| Height falloff, noise, light glow, edge fade sliders | - | yes |
| Fog Self-Shadow switch | - | yes |

## Titles

| Store | Title |
|---|---|
| GitHub (repo description) | Mistwright Lite - free Blender add-on: volumetric fog and god rays in one click, fitted to your camera. EEVEE + Cycles, Blender 4.2+ |
| Blendkit | Mistwright Lite - Volumetric Fog & God Rays (Free) |
| itch.io | Mistwright Lite - Volumetric Fog & God Rays (free Blender add-on) |
| Gumroad | Mistwright Lite - Free Volumetric Fog & God Rays for Blender |

Tagline (<= 64): `One-click fog fitted to your camera, EEVEE and Cycles`

Short description (itch short text, Gumroad summary, Blendkit first line):
`Free: one click puts volumetric fog and god rays into your shot, fitted to the camera. 2 presets, EEVEE + Cycles, Remove Fog restores your render settings.`

## Tags

- GitHub topics (20): blender, blender-addon, blender-extension, blender-python, volumetric-fog, fog, god-rays,
  light-shafts, volumetrics, atmosphere, mist, haze, eevee, cycles, lighting, rendering, 3d, b3d, free-addon, vfx
- Blendkit (single words, max 10): fog, volumetric, godrays, atmosphere, mist, haze, lighting, eevee, cycles, free
- itch.io: blender, addon, fog, volumetric, god-rays, atmosphere, lighting, 3d, blender-addon, free
- Gumroad: blender addon, volumetric fog, god rays, light shafts, atmosphere, blender, eevee, cycles, mist, free

## Media

- Covers (`marketing/cover/`, made by `marketing/make_cover.py`): `cover_square_1024.jpg` (Blendkit thumbnail, Gumroad
  thumbnail), `cover_itch_630x500.jpg` (itch cover), `cover_1280x720.jpg` (GitHub social preview, Gumroad first
  cover). `contact_300.jpg` shows all three at 300 px.
- GIFs: the full version's gallery, `../mistwright/marketing/gallery/*.gif` (WebP copies in `docs/media/`).
  They show the panel of the full version; the caption under the first one says so.
  - Lite features: `fog_to_camera`, `eevee_cycles`, `remove_fog`
  - Full version only (always under a "(full version)" heading): `draft_vs_final`, `presets`, `aim_through`,
    `fog_beam`, `wind`, `forest`
- Lite panel screenshot: `docs/media/mistwright-lite-panel.png` (real Blender 5.2 GUI, gui-test/run_gui.sh).
- Video: the full version's trailer https://youtu.be/dSjXNSHcNJg , captioned "Trailer of the full version".

---

## Long description (master; Gumroad and itch use it as is, Blendkit is cut from it, GitHub = README.md)

`[GIF: x]` = put `../mistwright/marketing/gallery/x.gif` right there.

### Free volumetric fog and god rays in one click, fitted to your camera

**Want the Draft/Final speed switch, 10 presets, fog beams and god-ray aim? Get the full Mistwright: https://mendbox.gumroad.com/l/mistwright**

Fog in Blender usually means: add a cube, scale it by hand around the shot, build a volume shader, then fix the render settings. And after every camera move you scale the cube again.

**Mistwright Lite does it in one click, for free.** Pick a preset, press **Fog to Camera**. Mistwright Lite puts a fog box exactly around what your camera sees, sets up the volume material, adds a sun for light shafts (it finds the window by itself in a room) and sets the render settings for EEVEE and Cycles at once.

[GIF: fog_to_camera]

*The animations show the panel of the full version. The Lite panel has the same two buttons and fewer settings.*

**Blender 4.2+, Windows, macOS (Apple Silicon and Intel), Linux.** Tested on Intel Mac and Windows x64. Pure Python, no account, no internet. GPL-3.0-or-later: free for personal and commercial work.

### What you get in Lite

**Fog to Camera, Fog to Scene.** Fog to Camera fits the fog box to the part of the scene the camera sees (from the camera out to the far end of the scene, at most 100 m), so a room keeps the fog inside its walls and a long street gets fog only where you look. Fog to Scene wraps all visible objects, for any camera angle. Moved the camera? Press the button again. Collection instances, Geometry Nodes scatter and modifiers count when the box is fitted.

**2 presets: Morning Mist and God Rays.** Morning Mist is a soft warm mist that thins out with height, under a low sun. God Rays is a thin even haze with a crisp sun: light shafts through windows and between trees. Density is scaled to the size of the fog box, so a preset looks the same in a small room and in a 100 m street.

**A sun for the shafts, placed for you.** A preset adds a sun when your scene has none and puts it where its light reaches the fog: front right of the camera outdoors, through the window in a room. **Direction** and **Elevation** are sliders.

**Density and Color, live.** Two sliders for the fog. The Rendered viewport follows while you drag.

**EEVEE and Cycles from one material.** One fog node tree drives both engines. Measured with Lite on black surfaces (fog only), Blender 4.2, 4.5 and 5.2, Apple Silicon and Intel Mac: EEVEE / Cycles brightness 0.89 to 1.03, correlation 0.99. Switch the engine and the fog keeps its look. (Cycles adds bounce light on the walls; EEVEE has none.)

[GIF: eevee_cycles]

**Remove Fog puts everything back.** The fog, the sun, their collection and their data go, and the render settings you had before come back (EEVEE samples, volume settings, Cycles samples and steps). Your own objects are never touched. One Cmd+Z (Ctrl+Z on Windows and Linux) undoes Fog to Camera or Remove Fog in one step.

[GIF: remove_fog]

**Also in the Add menu:** Shift+A > Volume > Mistwright Lite Fog (Camera) / (Scene).

### Only in the full version (paid)

The features below are **not in Lite**. They are in the full Mistwright: https://mendbox.gumroad.com/l/mistwright

**Draft / Final speed switch (full version).** One switch sets the fog quality for both engines. Draft is for working, Final for the last render, and Draft already looks the same (pixel correlation 0.998 in EEVEE, 0.999 in Cycles). Measured with F12: EEVEE Draft 25x to 45x faster than Final, Cycles 6x to 12x. Lite has one fixed setting between the two.

[GIF: draft_vs_final]

**10 presets (full version).** Morning Mist, Ground Fog, God Rays, Dusty Interior, Underwater, Smoke Haze, Night Fog, Desert Heat Haze, Forest Shafts, Cinematic Haze.

[GIF: presets]

**God-ray aim: Aim Through Selected (full version).** Select a window (or any object the light should come through), click once, and the sun turns so its light comes from outside through it. Strength, Softness and Color of the sun are sliders too.

[GIF: aim_through]

**Fog beams (full version).** Add Fog Beam adds a spot light with its own cone of fog: Stage Spot, Searchlight or Flashlight. The beam follows when you move, rotate or animate the light.

[GIF: fog_beam]

**Wind and churn (full version).** Wind Speed, Wind Direction, Rise and Churn move the fog when the animation plays. In Lite the fog stands still.

[GIF: wind]

**Every look slider (full version).** Light Glow, Floor Height, Height Falloff (fog that hugs the ground), Noise Amount, Size and Contrast, Edge Fade, Re-fit with Max Distance, Fog Self-Shadow. In Lite the preset sets them.

[GIF: forest]

### How to use

1. Install: **Edit > Preferences > Get Extensions**, arrow menu top-right, **Install from Disk...**, pick the downloaded file (do not unzip it).
2. In the 3D Viewport press **N**, open the **Mistwright Lite** tab.
3. Pick a preset (God Rays for light shafts in a room, Morning Mist outdoors).
4. Press **Fog to Camera**. Look in the Rendered viewport or press F12.
5. Tune Density and Color; turn the sun with Direction and Elevation.

Lite and the full Mistwright can be installed at the same time: each has its own sidebar tab, collection and settings.

### Honest limits

- **The fog of Lite does not move.** Wind and churn are in the full version.
- **One render quality.** Lite sets 32 EEVEE samples with 64 fog steps and 64 Cycles samples with denoising, and puts your own values back on Remove Fog. You can raise the samples by hand; pressing Fog to Camera or Fog to Scene again sets the Standard values again.
- **Intel Macs: no fog self-shadow.** On Intel Macs (AMD graphics) EEVEE renders no volume at all with volume shadows on, so Mistwright Lite keeps them off there and the panel says so. Thick fog is then slightly brighter in EEVEE; sun shafts look the same. Cycles is not affected.
- EEVEE has no bounce light: a closed room lit through one window is darker around the shaft than in Cycles. That is the lighting, not the fog.
- A room without any opening lets no sunlight in: open a window or add a light.
- A scene that already has a sun keeps it: Lite adds no second one.
- No fog in EEVEE on some other graphics card? Switch off Render Properties > Volumes > Shadows by hand; Lite leaves it off when you fit the fog again.
- Lite and the full Mistwright in ONE scene: remove the fog in the reverse order you added it, or the render settings of the one removed first come back instead of your own.

### FAQ

**Is it really free?** Yes. GPL-3.0-or-later, no account, no time limit, commercial use allowed.
**EEVEE or Cycles?** Both, from one material.
**Do I have to scale a box?** No. Fog to Camera fits it; press it again after the camera moves.
**Will it change my scene?** It adds a collection "Mistwright Lite" (fog box, sun) and sets render samples. Remove Fog deletes only that and restores your render settings.
**Can I upgrade later?** Yes. Install the full Mistwright next to Lite, press Remove Fog in Lite and Fog to Camera in the full version.
**Windows / Linux?** Yes. Pure Python, no compiled parts. Blender 4.2 and newer, including 5.x.

Support: support@mendboxstudio.com . Made by Mendbox Studio.

**Draft/Final speed switch, 10 presets, fog beams, god-ray aim: get the full Mistwright → https://mendbox.gumroad.com/l/mistwright**

---

## Per-store notes

- **GitHub** (`mendbox/mistwright-lite`, public). README.md is the page. Description and 20 topics above, homepage =
  the Gumroad link. Release `v1.0.0` with `mistwright-lite-1.0.0.zip` attached; release notes: "First release.
  Fog to Camera, Fog to Scene, 2 presets (Morning Mist, God Rays), Density and Color, automatic sun, Remove Fog with
  render settings restored. Blender 4.2+. Full version: <link>". Social preview: `cover_1280x720.jpg`.
  Before any push: `gh auth switch -u dynamic-flower`.
- **Blendkit (free add-on).** Mirror the other Lites (AssetBake Lite, ReQuad Lite): price free, category Lighting (or
  Render), thumbnail `cover_square_1024.jpg`, Text block = the master with tables as lists and without outside links
  ("the full Mistwright on Blendkit" once the paid one is listed there), Images block = the 9 GIFs in the order of the
  master, YouTube block = the trailer, captioned "Trailer of the full version".
- **itch.io (free).** Tools / Downloadable / Released, price $0 with donations off ("No payments"), file labelled
  "Mistwright Lite 1.0.0 (Blender extension, install from disk)", Windows/macOS/Linux ticked, every full-version link = https://mendbox.itch.io/mistwright , cover
  `cover_itch_630x500.jpg`, screenshots = the 9 GIFs (all under 5 MB), trailer link. Add it to the free Lites
  collection next to the other 8.
- **Gumroad ($0).** Name-your-price off, price $0 ("0+" is not wanted: no pay-what-you-want). Rich text = the master
  with the GIFs inline. Covers: `cover_1280x720.jpg`, the trailer, fog_to_camera, eevee_cycles, remove_fog,
  draft_vs_final, presets, fog_beam (max 8). Thumbnail `cover_square_1024.jpg`. Content tab: the zip + the install
  steps + the full-version link. Category 3D > 3D Assets > Blender.

## Status per store

Published 2026-11-27 (Pavel: "Да, выкладывай Лайт"), zip dist/mistwright-lite-1.0.0.zip sha256 cee36632...a407 everywhere.

- **GitHub**: https://github.com/mendbox/mistwright-lite (public, branch main, 20 topics, homepage
  https://mendboxstudio.com/addons/mistwright). Release v1.0.0 with the zip:
  https://github.com/mendbox/mistwright-lite/releases/tag/v1.0.0 (download hash checked). README images render.
  Social preview image NOT set (GitHub UI only: Settings > Social preview > cover_1280x720.jpg).
- **Blendkit**: SUBMITTED, status "uploaded" (awaiting validation). Asset c6494aff-2824-4c4a-93eb-9347c00cfc47 (id 278016),
  edit https://www.blendkit.com/creators/addons/update/c6494aff-2824-4c4a-93eb-9347c00cfc47/ , page after validation
  https://www.blendkit.com/asset-gallery-detail/c6494aff-2824-4c4a-93eb-9347c00cfc47/ . Free, category Render, 10 tags
  (Lighting, Render, fog, volumetric, godrays, atmosphere, mist, eevee, cycles, free), thumbnail cover_square_1024.
  45 blocks via /api/v1/page-blocks/: YouTube trailer, heading + intro + Lite panel image, per Lite feature heading/text
  (+ GIF: fog_to_camera, eevee_cycles, remove_fog), "Lite vs full version" list, 6 "(full version)" sections each with
  its GIF, How to use, Honest limits, FAQ, "Get the full Mistwright" (no outside links: "here on Blendkit").
- **itch.io**: PUBLIC https://mendbox.itch.io/mistwright-lite (edit https://itch.io/game/edit/5458679). No payments,
  Tool, noun add-on, file "Mistwright Lite 1.0.0 (Blender extension, install from disk)" Win/macOS/Linux, not hidden,
  cover cover_itch_630x500, 11 screenshots (cover_1280x720, 9 GIFs, Lite panel), trailer, 10 tags, brand theme,
  full-version links -> https://mendbox.itch.io/mistwright . Logged-out page shows the download button and Platforms row.
- **Gumroad**: LIVE https://mendbox.gumroad.com/l/mistwright-lite (product id dibhoy), USD, $0 (Gumroad forces "$0+"
  pay-what-you-want at $0, same as the other Lites), 8 covers (cover_1280x720, trailer_final.mp4, fog_to_camera,
  eevee_cycles, remove_fog, draft_vs_final, presets, fog_beam), thumbnail cover_square_1024, description = master with
  9 inline GIFs, Content = zip + install steps + full-version link, category 3D > 3D Assets > Blender, 10 tags.
