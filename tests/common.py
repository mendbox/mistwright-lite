"""Render and measure helpers shared by the suite, the calibration and the marketing renders."""
import os
import time

import bpy
import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def render(scene, path, res=(480, 270), exr=True):
    """Render one still to path (scene-linear EXR by default). Returns seconds."""
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    settings = scene.render.image_settings
    settings.file_format = "OPEN_EXR" if exr else "PNG"
    if exr:
        settings.color_depth = "32"
    scene.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t


def load_luminance(path):
    """Scene-linear luminance of a saved render, as a (height, width) array."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * img.channels, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape(h, w, -1)[:, :, :3] @ LUMA


def render_luminance(scene, path, res=(480, 270)):
    seconds = render(scene, path, res)
    return load_luminance(path), seconds


def compare(a, b):
    """Pixel correlation and energy ratio a / b of two luminance images."""
    return dict(corr=float(np.corrcoef(a.ravel(), b.ravel())[0, 1]),
                ratio=float(a.sum() / max(float(b.sum()), 1e-9)),
                mean_a=float(a.mean()), mean_b=float(b.mean()))


def out_dir(name):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", name)
    os.makedirs(path, exist_ok=True)
    return path
