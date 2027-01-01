# -*- coding: utf-8 -*-
"""Flare Lite Fast - headlight flares and volumetric light driven by a 3D camera and one Axis per light, for Nuke.
The node is a plain Group: it is saved in the .nk and doesn't need this file to render."""
import os
import nuke

VERSION = "0.9.0"
REPO_URL = "https://github.com/javibravo-vfx/FlareLiteFast-nuke"
KOFI_URL = "https://ko-fi.com/R6R51FQ52H"
SIGN = "<font color='#808080' size='2'>Flare Lite Fast %s &middot; Javi Bravo</font>"
KERNEL = "FlareLiteFast"
KERNEL_VOL = "FlareLiteFastVol"
INPUTS = ["LIGHT_1", "LIGHT_2", "TAIL_1", "TAIL_2"]
RED_WORDS = ("roja", "rojo", "red", "tail", "rear", "tras", "back", "stop", "freno")
N = 4

# Lives in the node (knobChanged): links the camera and Axis nodes, applies presets, resets and slider defaults.
CALLBACK = r'''
def flf_main(g, event):
    import nuke
    def flf_up(n):
        for _ in range(50):
            if n is None or n.Class() not in ("Dot", "NoOp"):
                return n
            n = n.input(0)
        return n
    def flf_link(knob, exprs):
        for i, e in enumerate(exprs):
            knob.setExpression(e, i)
    def flf_const(knob, vals):
        knob.clearAnimated()
        for i, v in enumerate(vals):
            knob.setValue(v, i)
    def flf_relink(g):
        msg = []
        cam = flf_up(g.input(1))
        ok = cam is not None and "focal" in cam.knobs() and "world_matrix" in cam.knobs()
        if ok:
            c = cam.name()
            for r in range(3):
                flf_link(g["cam_r%d" % r], ["%s.world_matrix.%d" % (c, r * 4 + k) for k in range(3)])
            flf_link(g["cam_t"], ["%s.world_matrix.%d" % (c, k) for k in (3, 7, 11)])
            flf_link(g["cam_focal"], [c + ".focal"])
            flf_link(g["cam_hap"], [c + ".haperture"])
            for kn, src, d in (("cam_wt", "win_translate", 0), ("cam_ws", "win_scale", 1)):
                if src in cam.knobs():
                    flf_link(g[kn], ["%s.%s.%d" % (c, src, k) for k in range(2)])
                else:
                    flf_const(g[kn], [d, d])
            msg.append("Camera: " + c)
        else:
            for kn in ("cam_r0", "cam_r1", "cam_r2", "cam_t", "cam_focal", "cam_hap", "cam_wt", "cam_ws"):
                g[kn].clearAnimated()
            msg.append("Connect the 3D camera" if cam is None else "%s is not a usable camera (no focal or world_matrix)" % cam.name())
        names = ["Headlight 1", "Headlight 2", "Tail light 1", "Tail light 2"]
        for i in range(4):
            a = flf_up(g.input(2 + i))
            fw = int(g["forward" if i < 2 else "red_forward"].getValue())
            col, sign = [(2, "-"), (2, ""), (0, ""), (0, "-"), (1, ""), (1, "-"), (None, "")][fw]
            good = ok and a is not None and "world_matrix" in a.knobs()
            g["on%d" % i].setValue(1 if good else 0)
            if good:
                m = a.name() + ".world_matrix."
                flf_link(g["pos%d" % i], [m + str(k) for k in (3, 7, 11)])
                if col is None:
                    flf_const(g["dir%d" % i], [0, 0, 0])   # visible from every side
                else:
                    fwd = [sign + m + str(r * 4 + col) for r in range(3)]
                    if i < 2 and "aim_v" in g.knobs():
                        up, side = {2: (1, 0), 1: (2, 0), 0: (2, 1)}[col]
                        fwd = ["(%s)*cos(radians(aim_v))*cos(radians(aim_h))+%s%d*sin(radians(aim_v))+%s%d*sin(radians(aim_h))*cos(radians(aim_v))"
                               % (fwd[r], m, r * 4 + up, m, r * 4 + side) for r in range(3)]
                    flf_link(g["dir%d" % i], fwd)
                msg.append("%s: %s" % (names[i], a.name()))
            else:
                g["pos%d" % i].clearAnimated()
                g["dir%d" % i].clearAnimated()
                if a is not None:
                    msg.append("%s: %s not linked" % (names[i], a.name()))
        if g["on0"].value() > .5 and g["on1"].value() > .5:
            # the distance between the headlights gives the scale: it stays the same however the vehicle moves
            g["vol_upm"].setExpression("max(0.000001, sqrt(pow2(pos0.x-pos1.x)+pow2(pos0.y-pos1.y)+pow2(pos0.z-pos1.z)) / max(vol_sep, 0.01))")
        else:
            flf_const(g["vol_upm"], [100])
        g["depth_on"].setValue(1 if g.input(7) is not None else 0)
        g["mask_on"].setValue(1 if g.input(6) is not None else 0)
        for i in range(8):
            if "in_txt%d" % i in g.knobs():
                a = g.input(i)
                bad = a is not None and ((i == 1 and not ok) or (2 <= i <= 5 and g["on%d" % (i - 2)].value() < .5))
                g["in_txt%d" % i].setValue("-" if a is None else a.name() + ("  <b>(not usable, or no camera)</b>" if bad else ""))
        if "in_txt0" in g.knobs():
            msg = [] if ok else msg[:1]
        g["status"].setValue("   |   ".join(msg))
        g["status"].setVisible(bool(msg))
    # Lens presets, measured on linear plates. The first one is what a new node starts with. They only hold what belongs to the
    # lens: the burst by angle belongs to the lamp and to the shot.
    OPTIMO = dict(dist_auto=1, cen_x=0, cen_y=-.028, core_rad=6, glow_gain=34, glow_rad=6, veil_gain=.18, veil_rad=66,
                  bl_gain=0, bl_len=45, ray_gain=1, ray_len=11, ray_num=36, ray_thin=.22, st_gain=0, tint=(1.08, 1, .95),
                  ar_gain=.018, ar_rad=-9, ar_grow=1.17, ar_width=9, ar_disp=20, ar_pos=0, ar_break=.6, ar_fib=.35,
                  ar_seed=10, ar_rot=-50, gh_gain=1, gh_blades=18, gh_cat=.55,
                  gh0_pos=-1.62, gh0_size=20, gh0_gain=.06, gh0_ring=1, gh1_gain=0)
    PRESETS = {1: OPTIMO, 2: dict(OPTIMO, cen_y=0)}
    DEFAULTS = {}   # __DEFAULTS__
    SECTIONS = {}   # __SECTIONS__
    def flf_set(name, vals):
        g[name].clearAnimated()
        for i, x in enumerate(vals):
            g[name].setValue(x, i) if len(vals) > 1 else g[name].setValue(x)
    def flf_name():
        """Shows the lens whose values the node has, or Custom."""
        now = 0
        for k in sorted(PRESETS, reverse=True):
            if all(abs(g[n].getValue(i) - x) < 1e-5 for n, v in PRESETS[k].items()
                   for i, x in enumerate(v if isinstance(v, tuple) else (v,))):
                now = k
        if int(g["preset"].getValue()) != now:
            nuke._flf_busy = True
            try:
                g["preset"].setValue(now)
            finally:
                nuke._flf_busy = False
    def flf_sliders():
        """Double-click on a slider goes back to its default. Nuke doesn't save knobs that are at their default, and
        after reopening a script it would read 0, so this is only done if ALWAYS_SAVE works here (checked on flf_probe)."""
        import re
        flag = getattr(nuke, "ALWAYS_SAVE", None)
        probe = g["flf_probe"]
        if flag is None or not hasattr(probe, "setDefaultValue"):
            return False
        now = g["glow_rad"].defaultValue()
        if abs((now[0] if isinstance(now, (list, tuple)) else now) - DEFAULTS["glow_rad"][0]) < 1e-6:
            return True
        probe.setValue(.5)
        probe.setFlag(flag)
        probe.setDefaultValue([.5])
        text = g.writeKnobs(nuke.TO_SCRIPT | nuke.WRITE_NON_DEFAULT_ONLY)
        if not re.search(r"flf_probe\s+\{?0?\.5", text):
            probe.setDefaultValue([0])
            return False
        for name, vals in DEFAULTS.items():
            if isinstance(g[name], (nuke.Double_Knob, nuke.Color_Knob, nuke.Int_Knob)):
                g[name].setFlag(flag)
                g[name].setDefaultValue(list(vals))
        return True
    if event == "showPanel" and "ver_info" in g.knobs():
        try:
            import flare_lite_fast
            text = flare_lite_fast.version_text(g)
        except Exception:
            text = g["ver_info"].value()
        if g["ver_info"].value() != text:
            g["ver_info"].setValue(text)
        try:
            flf_sliders()
        except Exception as e:
            print("Flare Lite Fast: slider defaults not available here: %s" % e)
    if getattr(nuke, "_flf_busy", False):
        return   # a preset or a reset is being applied
    if event in OPTIMO or event == "name_preset":
        flf_name()
    elif event in ("inputChange", "forward", "red_forward", "relink"):
        flf_relink(g)
    elif event == "preset":
        nuke._flf_busy = True
        try:
            for n, v in PRESETS.get(int(g["preset"].getValue()), {}).items():
                flf_set(n, v if isinstance(v, tuple) else (v,))
        finally:
            nuke._flf_busy = False
    elif event.startswith("reset:"):
        what = event.split(":", 1)[1]
        nuke._flf_busy = True
        try:
            for n in (DEFAULTS if what == "all" else SECTIONS[what]):
                flf_set(n, DEFAULTS[n])
        finally:
            nuke._flf_busy = False
        flf_name()
        flf_relink(g)
flf_main(nuke.thisNode(), nuke.thisKnob().name() if nuke.thisKnob() else "")
'''

LENSES = ["Custom", "Angenieux Optimo Ultra Compact 37-102mm", "Angenieux Optimo Ultra Compact 37-102mm (centered axis)"]

RELINK = """n = nuke.thisNode()
ns = {}
exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
ns["flf_main"](n, "relink")"""

UPGRADE = """try:
    import flare_lite_fast
except ImportError:
    nuke.message("Flare Lite Fast is not installed in this Nuke. Install it with Studio Installer.")
else:
    flare_lite_fast.upgrade_button(nuke.thisNode())"""

# Nuke only draws the first arrows of a node with many inputs: the rest are connected from the panel.
SLOTS = [(0, "Plate", "The plate or render, linear."),
         (1, "Camera", "The shot's 3D camera."),
         (2, "Headlight 1", "Axis of one headlight."),
         (3, "Headlight 2", "Axis of the other headlight."),
         (4, "Tail light 1", "Axis of one tail light."),
         (5, "Tail light 2", "Axis of the other tail light."),
         (6, "Occlusion matte", "Alpha of what covers the lights: 1 = covered. Turns off the flare of the light behind it."),
         (7, "Depth", "Pass with a depth.Z channel. Lets objects cover the volumetric light.")]

CONNECT = """n = nuke.thisNode()
path = n.fullName().rsplit(".", 1)
with (nuke.toNode(path[0]) if len(path) > 1 else nuke.root()):
    sel = [x for x in nuke.selectedNodes() if x.fullName() != n.fullName()]
if len(sel) != 1:
    nuke.message("Select a single node in the Node Graph and press Connect again.")
elif not n.canSetInput(%d, sel[0]):
    nuke.message("%%s can't be connected: it would make a loop." %% sel[0].name())
else:
    n.setInput(%d, sel[0])
    ns = {}
    exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
    ns["flf_main"](n, "relink")"""

DISCONNECT = """n = nuke.thisNode()
n.setInput(%d, None)
ns = {}
exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
ns["flf_main"](n, "relink")"""

RESET = """n = nuke.thisNode()
ns = {}
exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
ns["flf_main"](n, "reset:%s")"""

RESET_ALL = """if nuke.ask("Set every control back to its default?\\n\\nConnections don't change. Ctrl+Z undoes it."):
    """ + (RESET % "all").replace("\n", "\n    ")

PEAK = """n = nuke.thisNode()
a = [n["ang%d" % i].value() for i in range(2) if n["on%d" % i].value() > .5]
a = [x for x in a if x < 90]
if a:
    n["beam_full"].setValue(round(max(a) + .05, 1))
else:
    nuke.message("No headlight points at the camera on this frame. Check 'Light exits along' in the Volumetric tab.")"""

# name, label, value, min, max, kernel parameter, tooltip
LOOK = [
    ("Core", [("core_gain", "Intensity", 20, 0, 100, "CoreGain", "The lamp's disc. Set it to 0 if the render already has the light on."),
              ("core_rad", "Radius", 6, 0, 30, "CoreRad", "In thousandths of the image width.")]),
    ("Glow and Veil", [("glow_gain", "Glow", 34, 0, 100, "GlowGain", "Its shape was measured on real headlights: it keeps falling with the square of the distance to the lamp."), ("glow_rad", "Glow radius", 6, 0, 50, "GlowRad", ""),
                     ("veil_gain", "Veil", .18, 0, .5, "VeilGain", "Wide haze that lifts the blacks."),
                     ("veil_rad", "Veil radius", 66, 10, 600, "VeilRad", ""),
                     ("bl_gain", "Bloom", 0, 0, 2, "BlGain", "Large soft blob of a lamp that is close and facing the camera."),
                     ("bl_len", "Bloom size", 45, 1, 300, "BlLen", "")]),
    ("Starburst", [("ray_gain", "Intensity", 1, 0, 6, "RayGain", ""), ("ray_len", "Length", 11, 0, 60, "RayLen", ""),
                   ("ray_num", "Rays", 36, 3, 80, "RayNum", ""), ("ray_thin", "Thickness", .22, .02, 1, "RayThin", ""),
                   ("ray_rnd", "Randomness", .6, 0, 1, "RayRnd", ""), ("ray_seed", "Seed", 3, 0, 50, "RaySeed", ""),
                   ("ray_rot", "Rotation", 0, -180, 180, "RayRot", "")]),
    ("Streak", [("st_gain", "Intensity", 0, 0, 4, "StGain", ""), ("st_up", "Length up", 8, 0, 200, "StLenUp", ""),
                ("st_dn", "Length down", 16, 0, 200, "StLenDn", ""), ("st_thin", "Thickness", 1.1, .1, 10, "StThin", ""),
                ("st_ang", "Angle", -5, -180, 180, "StAng", "0 = vertical. 90 = horizontal, anamorphic style.")]),
    ("Rainbow Ring", [("ar_gain", "Intensity", .018, 0, .05, "ArGain", ""),
                      ("ar_rad", "Base radius", -9, -50, 600, "ArRad", "Radius with the lamp on the optical center."),
                      ("ar_grow", "Grow off center", 1.17, 0, 3, "ArGrow", "How much the ring opens as the lamp moves away from the optical center. Around 1 the ring passes next to the lamp, as on real plates. 0 = fixed size."), ("ar_width", "Thickness", 9, .5, 60, "ArWidth", ""),
                      ("ar_disp", "Color spread", 20, 0, 80, "ArDisp", "Distance between blue (inside) and red (outside)."),
                      ("ar_pos", "Position", 0, -2, 2, "ArPos", "1 = on the lamp, 0 = optical center, negative = opposite side."),
                      ("ar_break", "Breakup", .6, 0, 1, "ArBreak", "0 = full ring. Higher = parts of it fade out."),
                      ("ar_fib", "Fibers", .35, 0, 1, "ArFib", ""), ("ar_seed", "Seed", 10, 0, 50, "ArSeed", "Changes where it breaks."),
                      ("ar_rot", "Rotation", -50, -180, 180, "ArRot", "")]),
]
VOL = [
    ("Beam", [("vol_gain", "Intensity", 5, 0, 50, "VolGain", ""),
              ("vol_dens", "Density", .04, 0, .5, "Dens", "Per meter. Higher = more dust, and the beam dies sooner."),
              ("vol_cone", "Cone angle", 13, 1, 60, "Cone", "Half angle of the cone, in degrees."),
              ("vol_spill", "Spill", .02, 0, .3, "Spill", "Light outside the cone."),
              ("vol_g", "Forward scatter", .55, -.9, .9, "Aniso", "How much brighter it gets when the beam comes towards the camera. 0 = the same from every side.")]),
    ("3D Noise", [("vol_namt", "Amount", .7, 0, 1, "NAmt", "0 = smooth beam."),
                  ("vol_nsize", "Size (m)", 1.2, .05, 10, "NSize", ""),
                  ("vol_nsharp", "Contrast", 1.6, .2, 5, "NSharp", ""),
                  ("vol_wx", "Wind X (m/s)", .4, -10, 10, "WindX", ""),
                  ("vol_wy", "Wind Y (m/s)", .1, -10, 10, "WindY", ""), ("vol_wz", "Wind Z (m/s)", 0, -10, 10, "WindZ", "")]),
    ("Scale", [("vol_upm", "Units per meter", 100, .01, 1000, "UPM", "Worked out from the two headlights and their real spacing, in Flare > Distance."),
               ("vol_lamp", "Lamp radius (m)", .09, .01, .5, "LampR", ""),
               ("vol_max", "Max distance (m)", 150, 5, 500, "MaxDist", "")]),
    ("Quality", [("vol_steps", "Steps", 24, 4, 128, "Steps", "More = cleaner and slower."),
                 ("vol_jit", "Dither", .5, 0, 1, "Jit", "Breaks up banding with grain. Lower it if you raise the steps.")]),
]
REF_SIZE = 0.127
GHOSTS = [(-1.62, 20, .06, (1, .25, .7)), (2.3, 6, 0, (.1, .9, 1)), (.5, 4, 0, (1, .7, .4)),
          (-.6, 12, 0, (.4, .6, 1)), (1.5, 9, 0, (.5, 1, .6)), (-2.0, 22, 0, (.7, .5, 1))]


# Every control a reset or an update deals with, and the ones with three channels
COLORS = ["tint", "col0", "col1", "red_col", "vol_col"] + ["gh%d_col" % i for i in range(6)]
LOOK_KNOBS = (["master", "size", "use_beam", "forward", "aim_v", "aim_h", "beam", "beam_full", "leak", "dist_auto", "vol_sep", "dist_ref", "gh_gain", "gh_size",
               "gh_blades", "gh_soft", "gh_chroma", "gh_cat", "cen_x", "cen_y", "mask_rad", "mb_samples", "mb_shutter",
               "gain0", "gain1", "red_gain", "red1", "red2", "red_core", "red_rad", "red_glow", "red_grad", "red_forward",
               "red_beam", "vol_on", "depth_mode"] + COLORS
              + [i[0] for _, items in LOOK + VOL for i in items if i[0] != "vol_upm"]
              + ["gh%d_%s" % (i, k) for i in range(6) for k in ("pos", "size", "gain", "ring")])


def _load_kernel(blink, kernel=KERNEL, first="CoreGain"):
    """Load and compile the kernel. True if its parameters showed up."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), kernel + ".rpp").replace("\\", "/")
    probe = kernel + "_" + first

    def ready():
        return probe in blink.knobs()

    def load():
        blink["kernelSourceFile"].setValue(path)
        blink["reloadKernelSourceFile"].execute()

    def compile_():
        blink["recompile"].execute()

    def show():
        if nuke.GUI:
            nuke.show(blink)

    def paste():
        with open(path) as f:
            blink["kernelSource"].setValue(f.read())
        blink["recompile"].execute()

    for step in (load, compile_, show, load, compile_, paste):
        try:
            step()
        except Exception as e:
            print("Flare Lite Fast: %s: %s" % (step.__name__, e))
        if ready():
            print("Flare Lite Fast: %s ready (%s)" % (kernel, step.__name__))
            return True
    return False


def _report(blink):
    info = ["Flare Lite Fast: the BlinkScript didn't compile.",
            "Nuke %s | NukeX: %s | Studio: %s | Non-commercial: %s | GPU: %s" % (
                nuke.NUKE_VERSION_STRING, nuke.env.get("nukex"), nuke.env.get("studio"), nuke.env.get("nc"), nuke.env.get("gpu"))]
    if not (nuke.env.get("nukex") or nuke.env.get("studio")):
        info.append("This Nuke is neither NukeX nor Studio: loading a new kernel needs NukeX. Create the node once in NukeX and copy it.")
    ks = [k for k in blink.knobs() if "_" in k and k.split("_")[0] not in ("note",)][:12]
    info.append("Kernel loaded: %s characters | knobs: %s" % (len(str(blink["kernelSource"].value())), ", ".join(ks)))
    info.append("The Flare node was left open: press Recompile in it to see the error.")
    return "\n".join(info)


def _tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def is_flare(n):
    return n.Class() == "Group" and "gh0_pos" in n.knobs() and "beam" in n.knobs()


def node_version(n):
    """Version the node was made with ("" = before 0.4.0, which didn't keep it)."""
    return n["flf_version"].value() if "flf_version" in n.knobs() else ""


def is_old(n):
    return _tuple(node_version(n) or "0") < _tuple(VERSION)


def version_text(n):
    if is_old(n):
        return SIGN % node_version(n) + "  <b>Newer version installed: %s</b>" % VERSION
    return SIGN % node_version(n)


def _parent(n):
    path = n.fullName().rsplit(".", 1)
    return nuke.toNode(path[0]) if len(path) > 1 else nuke.root()


def upgrade(old):
    """Replace a node with one of this version: same name, place, connections and settings."""
    name, pos = old.name(), (old.xpos(), old.ypos())
    undo = nuke.Undo()
    undo.begin("Update " + name)
    try:
        with _parent(old):
            new = create(old)
            if new is None:                     # didn't compile: the old node stays as it was
                return None
            for d in old.dependent(nuke.INPUTS, forceEvaluate=False):
                for i in range(d.inputs()):
                    if d.input(i) is not None and d.input(i).fullName() == old.fullName():
                        d.setInput(i, new)
            for k in ("label", "disable", "tile_color", "view"):
                if k in old.knobs() and k in new.knobs():
                    new[k].fromScript(old[k].toScript())
            nuke.delete(old)
            new.setName(name)
            new.setXYpos(*pos)
            return new
    finally:
        undo.end()


def upgrade_button(node):
    """The node's button. Deferred: a node can't be deleted while its own button is running."""
    path = node.fullName()
    if not is_old(node):
        nuke.message("This node already is the installed version (%s)." % VERSION)
        return
    if nuke.ask("Update %s from %s to %s?\n\nIt keeps its connections and settings. Ctrl+Z undoes it." % (
            node.name(), node_version(node) or "an older version", VERSION)):
        nuke.executeDeferred(lambda: upgrade(nuke.toNode(path)))


def upgrade_script():
    """Menu: update the selected old nodes or, with none selected, every old one in the script."""
    picked = [n for n in nuke.selectedNodes() if is_flare(n)]
    nodes = picked or [n for n in nuke.allNodes("Group", nuke.root(), recurseGroups=True) if is_flare(n)]
    old = [n for n in nodes if is_old(n)]
    if not old:
        nuke.message("No old Flare Lite Fast nodes (%d checked, version %s)." % (len(nodes), VERSION))
        return
    lines = ["%s  (%s)" % (n.fullName(), node_version(n) or "before 0.4.0") for n in old]
    if not nuke.ask("Update to %s?\n\n%s\n\nThey keep their connections and settings. Check the look: "
                    "a detail may change between versions." % (VERSION, "\n".join(lines))):
        return
    done = [n for n in (upgrade(nuke.toNode(q)) for q in [n.fullName() for n in old]) if n is not None]
    nuke.message("Updated: %d of %d." % (len(done), len(old)))


def _copy_settings(old, new):
    """Take the inputs and settings (animation included) of a node made with an older version."""
    for i in range(8):
        new.setInput(i, old.input(i))
    for name in LOOK_KNOBS:
        if name not in old.knobs():
            continue
        a, b = old[name], new[name]
        try:
            if a.isAnimated() or a.hasExpression() or not isinstance(b, (nuke.Double_Knob, nuke.Color_Knob, nuke.Int_Knob)):
                b.fromScript(a.toScript())
            elif name in COLORS:
                for c in range(3):
                    b.setValue(a.getValue(c), c)
            else:
                b.setValue(a.getValue())
        except Exception as e:
            print("Flare Lite Fast: couldn't copy %s: %s" % (name, e))
    if "ar_grow" not in old.knobs():
        new["ar_grow"].setValue(0)   # before 0.7.0 the ring had a fixed size
    if "dist_auto" not in old.knobs():
        new["dist_auto"].setValue(False)   # before 0.9.0 the distance did nothing by itself
        if abs(new["vol_sep"].value() - 1.2) < 1e-6:
            new["vol_sep"].setValue(1.08)   # the old default was a guess
    ns = {}
    exec(new["knobChanged"].value().rsplit("\nflf_main(", 1)[0], ns)
    ns["flf_main"](new, "name_preset")
    try:
        new.setXYpos(old.xpos() + 120, old.ypos())
    except Exception:
        pass


def create(old=None):
    sel = [old] if old else nuke.selectedNodes()
    old = [n for n in sel if is_flare(n)]
    old = old[0] if old else None
    if old:
        sel = []
    cams = [n for n in sel if "focal" in n.knobs() and "world_matrix" in n.knobs()]
    axes = sorted([n for n in sel if n not in cams and "world_matrix" in n.knobs() and n.Class().startswith("Axis")],
                  key=lambda n: n.name())
    others = [n for n in sel if n not in cams and n not in axes]
    reds = [n for n in axes if any(w in n.name().lower() for w in RED_WORDS)]
    front = [n for n in axes if n not in reds]
    front, reds = front[:2], (reds + front[2:])[:2]
    axes = (front + [None, None])[:2] + (reds + [None, None])[:2]
    bg = others[0] if others else None

    undo = nuke.Undo()
    undo.begin("Flare Lite Fast")
    g = None
    try:
        g = nuke.nodes.Group(name="FlareLiteFast1")
        link = {}
        vlink = {}
        with g:
            ins = [nuke.nodes.Input(name=n) for n in ["BG", "CAM"] + INPUTS + ["MASK", "DEPTH"]]
            for i, n in enumerate(ins):
                n["number"].setValue(i)
            black = nuke.nodes.Constant(name="Black", channels="rgba")
            canvas = nuke.nodes.Reformat(name="Canvas", type="to box", box_fixed=True, resize="distort", inputs=[black])
            canvas["box_width"].setExpression("BG.width")
            canvas["box_height"].setExpression("BG.height")
            mask = nuke.nodes.Merge2(name="Occlusion", operation="plus", bbox="B", inputs=[canvas, ins[6]])
            blink = nuke.nodes.BlinkScript(name="Flare", inputs=[mask])
            compiled = _load_kernel(blink)
            depth = nuke.nodes.Expression(name="DepthToAlpha", expr0="0", expr1="0", expr2="0", expr3="depth.Z", inputs=[ins[7]])
            dcanvas = nuke.nodes.Merge2(name="DepthCanvas", operation="plus", bbox="B", inputs=[canvas, depth])
            vol = nuke.nodes.BlinkScript(name="Volume", inputs=[dcanvas])
            vol_ok = compiled and _load_kernel(vol, KERNEL_VOL, "VolGain")
            vsum = nuke.nodes.Merge2(name="AddVolume", operation="plus", bbox="B", inputs=[blink, vol])
            vsw = nuke.nodes.Switch(name="VolumeSwitch", inputs=[blink, vsum])
            tb = nuke.nodes.TimeBlur(name="MotionBlur", inputs=[vsw])
            comp = nuke.nodes.Merge2(name="AddFlare", operation="plus", bbox="B", inputs=[ins[0], tb])
            sw = nuke.nodes.Switch(name="ViewSwitch", inputs=[comp, tb])
            nuke.nodes.Output(name="Output1", inputs=[sw])
        if not compiled:
            text = _report(blink)
            print(text)
            if nuke.GUI:
                nuke.show(blink)
                nuke.message(text)
            return None   # nothing is deleted, so the error can be seen
        blink["kernelSourceFile"].setValue("")   # the code is saved in the node
        if vol_ok:
            vol["kernelSourceFile"].setValue("")
        else:
            text = "Flare Lite Fast: the flare works, but the volumetric light didn't compile. See the Volume node inside the Group."
            print(text)
            if nuke.GUI:
                nuke.message(text)

        defaults, sections, current = {}, {}, []

        def add(k, tip="", nl=True):
            if tip:
                k.setTooltip(tip)
            if not nl:
                k.clearFlag(nuke.STARTLINE)
            g.addKnob(k)
            return k

        def setting(k, vals, tip="", nl=True):
            """A control with a default: a reset puts it back."""
            add(k, tip, nl)
            for i, v in enumerate(vals):
                k.setValue(v, i) if len(vals) > 1 else k.setValue(v)
            defaults[k.name()] = tuple(vals)
            if current:
                sections[current[0]].append(k.name())
            return k

        def dbl(name, label, v, lo, hi, param=None, tip="", nl=True):
            k = nuke.Double_Knob(name, label)
            k.setRange(lo, hi)
            if name in LOOK_KNOBS:
                setting(k, (v,), tip, nl)
            else:
                add(k, tip, nl)
                k.setValue(v)
            if param:
                link[param] = name

        def color(name, label, vals, params=(), to=None, tip=""):
            setting(nuke.Color_Knob(name, label), vals, tip)
            for p in params:
                for c in range(3):
                    (link if to is None else to)[p + "RGB"[c]] = "%s.%s" % (name, "rgb"[c])

        def tab(name, label):
            g.addKnob(nuke.Tab_Knob(name, label))

        def line():
            line.n += 1
            add(nuke.Text_Knob("line%d" % line.n, ""))
        line.n = 0

        def title(name, label):
            add(nuke.Text_Knob(name, "", "<b>%s</b>" % label))

        def reset(name, label):
            """Starts a section with its reset button."""
            current[:] = [name]
            sections[name] = []
            add(nuke.PyScript_Knob("reset_" + name, "Reset " + label, RESET % name), "Every control of this section back to its default.")

        def begin(name, label, closed=True, resets=True):
            g.addKnob(nuke.Tab_Knob(name, label, nuke.TABBEGINCLOSEDGROUP if closed else nuke.TABBEGINGROUP))
            if resets:
                reset(name, label)

        def end(name):
            current[:] = []
            g.addKnob(nuke.Tab_Knob(name + "_end", "", nuke.TABENDGROUP))

        # ---- Flare
        tab("flare", "Flare")
        add(nuke.Text_Knob("ver_info", "", SIGN % VERSION))
        add(nuke.Text_Knob("status", "", "Connect the camera and the lights' Axis nodes"))
        line()
        add(nuke.Enumeration_Knob("view", "View", ["Comp", "Flare only", "Guides", "Volume only"]),
            "Guides: green cross = the light points at the camera, red = it doesn't.")
        add(nuke.Enumeration_Knob("preset", "Lens", LENSES),
            "The look of a real lens, measured on linear plates. It turns to Custom when you change it. "
            "Centered axis: for a plate from another camera. It turns on Distance > Scale with the camera. Intensity, burst by angle and volumetric light aren't changed.")
        add(nuke.PyScript_Knob("reset_all", "Reset All", RESET_ALL), "Every control of the node back to its default. Connections don't change.")
        add(nuke.PyScript_Knob("relink", "Reload Camera and Lights", RELINK), "Reads the camera and the Axis nodes again.", False)
        line()

        begin("g_in", "Inputs", False, False)
        for i, label, tip in SLOTS:
            add(nuke.Text_Knob("in_lbl%d" % i, label, " "), tip)
            add(nuke.PyScript_Knob("in_set%d" % i, "Connect", CONNECT % (i, i)), "Connects the node selected in the Node Graph. " + tip, False)
            add(nuke.PyScript_Knob("in_del%d" % i, "Clear", DISCONNECT % i), "Disconnects this input.", False)
            add(nuke.Text_Knob("in_txt%d" % i, "", "-"), tip, False)
        end("g_in")
        line()

        title("t_flare", "Overall")
        dbl("master", "Intensity", 1, 0, 10, "Master", "Of the headlights' flare. The tail lights and the volumetric light have their own.")
        dbl("size", "Size", 1, .1, 5, "Size")
        line()

        title("t_lights", "Lights")
        begin("g_lamps", "Headlights")
        for i in range(2):
            dbl("gain%d" % i, "Headlight %d" % (i + 1), 1, 0, 5, "Gain%d" % i)
            color("col%d" % i, "Color %d" % (i + 1), (1, 1, 1), ["Col%d" % i])
        end("g_lamps")

        begin("g_reds", "Tail Lights")
        dbl("red_gain", "Intensity", 1, 0, 10, "RedGain", "Independent from the flare intensity.")
        dbl("red1", "Tail light 1", 1, 0, 5, "Gain2")
        dbl("red2", "Tail light 2", 1, 0, 5, "Gain3")
        color("red_col", "Color", (1, .13, .15), ["Col2", "Col3"])
        line()
        dbl("red_core", "Core", 9, 0, 40, "RedCore", "Set it to 0 if the render already has the light on.")
        dbl("red_rad", "Core radius", 3, 0, 20, "RedRad")
        dbl("red_glow", "Glow", .2, 0, 3, "RedGlow")
        dbl("red_grad", "Glow radius", 2.5, 0, 60, "RedGlowRad")
        line()
        setting(nuke.Enumeration_Knob("red_forward", "Light exits along", ["-Z", "+Z", "+X", "-X", "+Y", "-Y", "All directions"]), (0,),
                "The Axis direction that points to the back of the vehicle.")
        dbl("red_beam", "Falloff (degrees)", 70, .5, 180, "RedBeam", "Tail lights are diffuse: they show from a wide angle.")
        end("g_reds")

        begin("g_beam", "Burst by Angle")
        setting(nuke.Boolean_Knob("use_beam", "Use the Axis rotation"), (True,),
                "The flare bursts when the light points at the camera. The direction is set in the Volumetric tab, also with the volume off.")
        link["UseBeam"] = "use_beam"
        for i in range(2):
            dbl("ang%d" % i, "Headlight %d angle" % (i + 1), 0, 0, 180, None,
                "Read only: degrees between the light and the camera on this frame. 0 = straight at the camera.")
        line()
        dbl("beam_full", "Full up to (degrees)", 0, 0, 90, "BeamFull", "Up to this angle the flare stays at 100%.")
        add(nuke.PyScript_Knob("peak", "Peak on This Frame", PEAK), "Go to the frame where it has to burst and press this.")
        dbl("beam", "Falloff (degrees)", 10, .5, 90, "BeamWidth", "Degrees it takes to drop to 37% past the full part. Smaller = shorter burst.")
        dbl("leak", "Side leak", .025, 0, 1, "BeamLeak", "What is left outside the beam. It is 0 from 90 degrees on.")
        end("g_beam")

        begin("g_dist", "Distance")
        setting(nuke.Boolean_Knob("dist_auto", "Scale with the camera"), (True,),
                "The flare gets as bright as the plates it was measured on, for the distance and the focal length of the camera: "
                "twice as far is a quarter of the light. Needs both headlights, and the camera's real horizontal aperture.")
        dbl("vol_sep", "Headlight spacing (m)", 1.08, .3, 3, None, "Real distance between the headlights, center to center. It gives the scale, whatever the units of the scene.")
        dbl("dist_now", "Distance now (m)", 0, 0, 100, None, "Read only: from the camera to headlight 1 on this frame.")
        dbl("dist_gain", "Brightness now", 1, 0, 10, None, "Read only: what the distance does to the intensity on this frame. 1 = as on the measured plates.")
        line()
        dbl("dist_ref", "Manual reference", 0, 0, 100, "", "Only with the option above off, in scene units. The intensity is 1 at this distance. 0 = the distance changes nothing.")
        end("g_dist")
        line()

        title("t_elements", "Elements")
        for gi, (label, items) in enumerate(LOOK):
            begin("g_look%d" % gi, label)
            for name, text, v, lo, hi, param, tip in items:
                if name in ("veil_gain", "bl_gain"):
                    line()
                dbl(name, text, v, lo, hi, param, tip)
            if gi == 1:
                line()
                color("tint", "Color", (1.08, 1, .95), ["Glow"], None, "Also of the starburst and the streak.")
            end("g_look%d" % gi)

        begin("g_ghosts", "Ghosts")
        dbl("gh_gain", "Intensity", 1, 0, 10, "GhGain")
        dbl("gh_size", "Size", 1, .1, 5, "GhSize")
        dbl("gh_blades", "Iris blades", 18, 3, 18, "GhBlades")
        dbl("gh_soft", "Softness", 1.1, .02, 2, "GhSoft")
        dbl("gh_chroma", "Aberration", .06, 0, .5, "GhChroma")
        dbl("gh_cat", "Cat's eye", .55, 0, 1, "GhCat", "Squashes them more the farther they are from the center.")
        line()
        dbl("cen_x", "Optical center X", 0, -.5, .5, "CenX", "Offset of the lens center if the plate was reframed (fraction of the width).")
        dbl("cen_y", "Optical center Y", -.028, -.5, .5, "CenY", "Fraction of the height. The default was measured on real plates; set it to 0 for a centered lens.")
        for i, (p, s, gg, col) in enumerate(GHOSTS):
            line()
            title("t_gh%d" % i, "Ghost %d" % (i + 1))
            dbl("gh%d_gain" % i, "Intensity", gg, 0, .05, "GG%d" % i)
            dbl("gh%d_pos" % i, "Position", p, -4, 4, "GP%d" % i, "1 = on the light, 0 = center, negative = opposite side.")
            dbl("gh%d_size" % i, "Size", s, 0, 80, "GS%d" % i)
            dbl("gh%d_ring" % i, "Color rings", 1 if i == 0 else 0, 0, 1, "GT%d" % i, "1 = blue, purple and red rings, as in the close-up reference. 0 = the color below.")
            color("gh%d_col" % i, "Color", col, ["GC%d" % i])
        end("g_ghosts")
        line()

        title("t_render", "Render")
        begin("g_mb", "Occlusion and Motion Blur")
        dbl("mask_rad", "Occlusion radius", 5, 0, 40, "MaskRad", "Area of the matte averaged over each light. Alpha 1 = covered.")
        line()
        setting(nuke.Int_Knob("mb_samples", "Motion blur samples"), (1,), "1 = off. Each sample renders the flare again.")
        dbl("mb_shutter", "Shutter", .5, 0, 1)
        end("g_mb")

        # ---- Volumetric: one section, one reset
        tab("vol_tab", "Volumetric")
        reset("volumetric", "Volumetric Light")
        line()
        setting(nuke.Boolean_Knob("vol_on", "Enable volumetric light"), (False,), "The headlights' beams in dust or fog. Uses the position and direction of the Axis nodes.")
        line()
        title("t_dir", "Direction")
        setting(nuke.Enumeration_Knob("forward", "Light exits along", ["-Z", "+Z", "+X", "-X", "+Y", "-Y"]), (0,),
                "The Axis direction that points to the front of the vehicle. The flare's burst by angle uses it too.")
        dbl("aim_v", "Aim vertical", 0, -45, 45, None, "Degrees. Corrects the beam if the Axis isn't aligned with the lamp. It turns with the vehicle.")
        dbl("aim_h", "Aim horizontal", 0, -45, 45, None, "Degrees. Depending on how the Axis is oriented, vertical and horizontal may be swapped.")
        for label, items in VOL:
            line()
            title("t_" + items[0][0], label)
            for name, text, v, lo, hi, param, tip in items:
                dbl(name, text, v, lo, hi, None, tip)
                if param:
                    vlink[param] = name
            if label == "Beam":
                color("vol_col", "Dust color", (.8, 1, 1.25), ["Tint"], vlink)
        line()
        title("t_depth", "Depth")
        setting(nuke.Enumeration_Knob("depth_mode", "Depth is", ["Z distance", "1/Z (ScanlineRender)", "Distance to camera"]), (0,),
                "The depth.Z channel of the Depth input, in scene units. Lets objects cover the beam.")
        vlink["DepthMode"] = "depth_mode"
        current[:] = []

        # ---- 3D data, filled in by the callback
        tab("data_tab", "3D Data")
        title("t_auto", "Filled in from the camera and the Axis nodes")
        line()
        for r in range(3):
            add(nuke.XYZ_Knob("cam_r%d" % r, "Camera row %d" % r))
            g["cam_r%d" % r].setValue(1, r)
            for c in range(3):
                link["M%d%d" % (r, c)] = "cam_r%d.%s" % (r, "xyz"[c])
        add(nuke.XYZ_Knob("cam_t", "Camera position"))
        dbl("cam_focal", "Focal", 50, 1, 300, "Focal")
        dbl("cam_hap", "Horizontal aperture", 24.576, 1, 60, "HAp")
        for kn, d, pa in (("cam_wt", 0, "WinT"), ("cam_ws", 1, "WinS")):
            k = add(nuke.XY_Knob(kn, "Window translate" if d == 0 else "Window scale"))
            for c in range(2):
                k.setValue(d, c)
                link[pa + "XY"[c]] = "%s.%s" % (kn, "xy"[c])
        for c in range(3):
            link["CT" + "XYZ"[c]] = "cam_t." + "xyz"[c]
        for i in range(N):
            line()
            label = ("Headlight %d", "Tail light %d")[i // 2] % (i % 2 + 1)
            dbl("on%d" % i, label + " linked", 0, 0, 1, "On%d" % i)
            for kn, pa, what in (("pos", "P", "position"), ("dir", "D", "direction")):
                add(nuke.XYZ_Knob("%s%d" % (kn, i), what.capitalize()))
                for c in range(3):
                    link["%s%d%s" % (pa, i, "XYZ"[c])] = "%s%d.%s" % (kn, i, "xyz"[c])
        line()
        dbl("dist_use", "Distance for intensity 1", 0, 0, 100, "DistRef")
        dbl("mask_on", "Matte connected", 0, 0, 1, "MaskOn")
        dbl("depth_on", "Depth connected", 0, 0, 1)
        vlink["DepthOn"] = "depth_on"

        # ---- About
        tab("about", "About")
        add(nuke.Text_Knob("about_text", "", "<b>Flare Lite Fast %s</b><br>Headlight flares and volumetric light driven by the 3D camera."
                           "<br>Created by Javi Bravo." % VERSION))
        line()
        add(nuke.Text_Knob("about_upd", "", "The node keeps its own code in the script: installing a new version<br>"
                           "doesn't change the nodes you already have. Update them here."))
        add(nuke.PyScript_Knob("upgrade", "Update This Node", UPGRADE), "Replaces it with the installed version, keeping its connections and settings.")
        line()
        add(nuke.PyScript_Knob("web", "Release Notes", "import webbrowser; webbrowser.open('%s/releases')" % REPO_URL))
        add(nuke.PyScript_Knob("kofi", "Ko-fi", "import webbrowser; webbrowser.open('%s')" % KOFI_URL), "", False)
        for k, v in ((nuke.String_Knob("flf_version", "version"), VERSION), (nuke.Double_Knob("flf_probe", "probe"), .5)):
            add(k)
            k.setValue(v)
            k.setVisible(False)
        g["preset"].setValue(1)
        code = CALLBACK.replace("{}   # __DEFAULTS__", repr(defaults)).replace("{}   # __SECTIONS__", repr(sections))

        with g:
            for param, target in link.items():
                blink["%s_%s" % (KERNEL, param)].setExpression("parent." + target)
            blink[KERNEL + "_View"].setExpression("parent.view")
            blink[KERNEL + "_Width"].setExpression("BG.width")
            blink[KERNEL + "_Height"].setExpression("BG.height")
            blink[KERNEL + "_PA"].setExpression("BG.pixel_aspect")
            tb["divisions"].setExpression("max(1, parent.mb_samples)")
            tb["shutter"].setExpression("parent.mb_shutter")
            tb["shutteroffset"].setValue("centred")
            tb["disable"].setExpression("parent.mb_samples < 2")
            sw["which"].setExpression("parent.view == 1 || parent.view == 3")
            vsw["which"].setExpression("parent.vol_on && (parent.view == 0 || parent.view == 3)" if vol_ok else "0")
            if vol_ok:
                shared = [q for q in link if KERNEL_VOL + "_" + q in vol.knobs()]
                for param in shared:
                    vol["%s_%s" % (KERNEL_VOL, param)].setExpression("parent." + link[param])
                for param, target in vlink.items():
                    vol["%s_%s" % (KERNEL_VOL, param)].setExpression("parent." + target)
                vol[KERNEL_VOL + "_Width"].setExpression("BG.width")
                vol[KERNEL_VOL + "_Height"].setExpression("BG.height")
                vol[KERNEL_VOL + "_PA"].setExpression("BG.pixel_aspect")
                vol[KERNEL_VOL + "_Time"].setExpression("frame / root.fps")

        for i in range(2):
            v = ["(pos%d.%s-cam_t.%s)" % (i, c, c) for c in "xyz"]
            d = ["dir%d.%s" % (i, c) for c in "xyz"]
            dot = "+".join("%s*%s" % q for q in zip(v, d))
            size = "sqrt(%s)*sqrt(%s)" % ("+".join("%s*%s" % (q, q) for q in v), "+".join("%s*%s" % (q, q) for q in d))
            g["ang%d" % i].setExpression("on%d > 0.5 ? degrees(acos(max(-1, min(1, -(%s)/max(%s, 0.000001))))) : 0" % (i, dot, size))
        # The light of a flare follows (focal / distance)^2, which is the size the vehicle has in the frame. REF_SIZE is that size
        # on the measured plates: the part of the frame's width that one meter takes.
        g["dist_use"].setExpression("dist_auto && on0 > 0.5 && on1 > 0.5 ? cam_focal / max(cam_hap * cam_ws.x, 0.0001) / %s * vol_upm : dist_ref" % REF_SIZE)
        now = "sqrt(%s)" % "+".join("pow2(pos0.%s-cam_t.%s)" % (c, c) for c in "xyz")
        g["dist_now"].setExpression("on0 > 0.5 && on1 > 0.5 ? %s / vol_upm : 0" % now)
        g["dist_gain"].setExpression("dist_use > 0 && on0 > 0.5 ? pow2(dist_use / max(%s, 0.000001)) : 1" % now)
        g["knobChanged"].setValue(code)
        for i, n in enumerate([bg, cams[0] if cams else None] + axes):
            if n is not None:
                g.setInput(i, n)
        if old:
            _copy_settings(old, g)
        ns = {}
        exec(code.rsplit("\nflf_main(", 1)[0], ns)
        ns["flf_main"](g, "relink")
        return g
    except Exception:
        if g is not None:
            nuke.delete(g)
        raise
    finally:
        undo.end()
