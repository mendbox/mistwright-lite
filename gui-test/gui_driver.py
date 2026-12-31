# GUI driver (copied from mistwright/gui-test). Runs inside a REAL GUI Blender, not -b: see gui-test/run_gui.sh
#   GUI_PLAN=gui-test/plan_main.py BL_GUI=1 tests/bl.sh 52 "gui 52" --enable-event-simulate \
#       -p 0 0 1600 1000 --python gui-test/gui_driver.py
# The plan file defines plan(D): a generator that yields seconds to wait; the driver steps it from a timer, so
# Blender draws between steps. D has: shot() (bpy.ops.screen.screenshot into gui-test/shots/), click() (three
# event-simulate ticks: move, press, release, native pixels, y from the bottom), key(), ctx() (VIEW_3D override),
# row() (writes a result line to gui-test/shots/results.jsonl). At the end Blender quits.
import json
import os
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(HERE, "shots")
os.makedirs(SHOTS, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "tests"))
RESULTS = os.path.join(SHOTS, os.environ.get("GUI_RESULTS", "results.jsonl"))


class Driver:
    def __init__(self):
        self.t0 = time.time()

    # ---------------------------------------------------------------- context
    @property
    def win(self):
        return bpy.context.window_manager.windows[0]

    def area(self, kind='VIEW_3D'):
        return next(a for a in self.win.screen.areas if a.type == kind)

    def region(self, kind='VIEW_3D', rtype='WINDOW'):
        return next(r for r in self.area(kind).regions if r.type == rtype)

    def ctx(self, kind='VIEW_3D', rtype='WINDOW'):
        return bpy.context.temp_override(window=self.win, area=self.area(kind), region=self.region(kind, rtype))

    def redraw(self):
        for a in self.win.screen.areas:
            a.tag_redraw()

    # ---------------------------------------------------------------- evidence
    def shot(self, name, area=None):
        path = os.path.join(SHOTS, name + ".png")
        self.redraw()
        if area is None:
            with bpy.context.temp_override(window=self.win):
                bpy.ops.screen.screenshot(filepath=path)
        else:
            a = self.area(area)
            with bpy.context.temp_override(window=self.win, area=a):
                bpy.ops.screen.screenshot_area(filepath=path)
        self.log("SHOT", path)
        return os.path.relpath(path, ROOT)

    def log(self, *a):
        print("GUI %6.1f" % (time.time() - self.t0), *a, flush=True)

    def row(self, n, ok, evidence, note=""):
        rec = dict(row=n, result="PASS" if ok else "FAIL", evidence=evidence, note=note, blender=bpy.app.version_string)
        with open(RESULTS, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        self.log("ROW", n, rec['result'], note)

    # ---------------------------------------------------------------- events (generators: yield from D.click(...))
    def move(self, x, y):
        self.win.event_simulate(type='MOUSEMOVE', value='NOTHING', x=int(x), y=int(y))

    def click(self, x, y, ctrl=False, shift=False, oskey=False):
        self.move(x, y)
        yield 0.15
        self.win.event_simulate(type='LEFTMOUSE', value='PRESS', x=int(x), y=int(y), ctrl=ctrl, shift=shift,
                                oskey=oskey)
        yield 0.1
        self.win.event_simulate(type='LEFTMOUSE', value='RELEASE', x=int(x), y=int(y), ctrl=ctrl, shift=shift,
                                oskey=oskey)
        yield 0.3

    def drag(self, x0, y0, x1, y1, steps=10):
        self.move(x0, y0)
        yield 0.15
        self.win.event_simulate(type='LEFTMOUSE', value='PRESS', x=int(x0), y=int(y0))
        yield 0.1
        for i in range(1, steps + 1):
            self.move(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps)
            yield 0.05
        self.win.event_simulate(type='LEFTMOUSE', value='RELEASE', x=int(x1), y=int(y1))
        yield 0.3

    def key(self, kind, x=None, y=None, ctrl=False, shift=False, oskey=False, alt=False):
        if x is not None:
            self.move(x, y)
            yield 0.1
        for v in ('PRESS', 'RELEASE'):
            self.win.event_simulate(type=kind, value=v, ctrl=ctrl, shift=shift, oskey=oskey, alt=alt)
            yield 0.1
        yield 0.2


D = Driver()


def _load_plan():
    path = os.environ["GUI_PLAN"]
    if not os.path.isabs(path):
        path = os.path.join(ROOT, path)
    ns = {"__file__": path, "__name__": "gui_plan", "D": D}
    exec(compile(open(path).read(), path, "exec"), ns)
    return ns["plan"](D)


GEN = None


def tick():
    global GEN
    try:
        if GEN is None:
            GEN = _load_plan()
        d = next(GEN)
        return max(0.01, float(d or 0.01))
    except StopIteration:
        D.log("PLAN DONE")
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        D.log("PLAN ERROR")
    if os.environ.get("GUI_KEEP") != "1":
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=0.5)
    return None




# ---- CleanQuad additions: coordinates as read off a screenshot (window pixels, y from the TOP)
def _H():
    return int(D.win.height * bpy.context.preferences.system.pixel_size)


def clickt(x, y, **kw):
    yield from D.click(x, _H() - y, **kw)


def movet(x, y):
    D.move(x, _H() - y)


def keyt(kind, x, y, **kw):
    yield from D.key(kind, x=x, y=_H() - y, **kw)


def wheelt(x, y, up=True, ctrl=True):
    D.move(x, _H() - y)
    yield 0.15
    D.win.event_simulate(type='WHEELUPMOUSE' if up else 'WHEELDOWNMOUSE', value='PRESS', x=int(x), y=int(_H() - y),
                         ctrl=ctrl)
    yield 0.4


D.clickt, D.movet, D.keyt, D.wheelt, D.H = clickt, movet, keyt, wheelt, _H


bpy.context.preferences.use_preferences_save = False
bpy.app.timers.register(tick, first_interval=2.0, persistent=True)   # survives File > Open (rows 11, 14)
