# -*- coding: utf-8 -*-
"""Flare Lite Fast - flare de faros guiado por camara y Axis 3D, para Nuke.
El nodo creado es un Group comun: queda guardado en el .nk y no necesita este archivo para renderizar."""
import os
import nuke

VERSION = "0.5.0"
REPO_URL = "https://github.com/javibravo-vfx/FlareLiteFast-nuke"
KOFI_URL = "https://ko-fi.com/R6R51FQ52H"
SIGN = "<font color='#808080' size='2'>Flare Lite Fast %s &middot; Javi Bravo</font>"
KERNEL = "FlareLiteFast"
KERNEL_VOL = "FlareLiteFastVol"
INPUTS = ["FARO_1", "FARO_2", "ROJA_1", "ROJA_2"]
RED_WORDS = ("roja", "rojo", "red", "tail", "rear", "tras", "back", "stop", "freno")
N = 4

# Vive dentro del nodo (knobChanged): reconecta camara y Axis, y aplica presets.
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
            msg.append("Camara: " + c)
        else:
            for kn in ("cam_r0", "cam_r1", "cam_r2", "cam_t", "cam_focal", "cam_hap", "cam_wt", "cam_ws"):
                g[kn].clearAnimated()
            msg.append("Camara: FALTA" if cam is None else "Camara: %s no sirve (sin focal o world_matrix)" % cam.name())
        names = ["Faro 1", "Faro 2", "Roja 1", "Roja 2"]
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
                    flf_const(g["dir%d" % i], [0, 0, 0])   # visible desde todos lados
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
                    msg.append("%s: %s sin conectar" % (names[i], a.name()))
        if g["on0"].value() > .5 and g["on1"].value() > .5:
            # la separacion de los faros da la escala: no cambia aunque el vehiculo se mueva
            g["vol_upm"].setExpression("max(0.000001, sqrt(pow2(pos0.x-pos1.x)+pow2(pos0.y-pos1.y)+pow2(pos0.z-pos1.z)) / max(vol_sep, 0.01))")
        else:
            flf_const(g["vol_upm"], [100])
        g["depth_on"].setValue(1 if g.input(7) is not None else 0)
        g["mask_on"].setValue(1 if g.input(6) is not None else 0)
        for i in range(8):
            if "in_txt%d" % i in g.knobs():
                a = g.input(i)
                bad = a is not None and ((i == 1 and not ok) or (2 <= i <= 5 and g["on%d" % (i - 2)].value() < .5))
                g["in_txt%d" % i].setValue("-" if a is None else a.name() + ("  <b>(no sirve o falta la camara)</b>" if bad else ""))
        if "in_txt0" in g.knobs():
            msg = [] if ok else msg[:1]
        g["status"].setValue("   |   ".join(msg))
    LEJOS = dict(master=1, core_rad=4.6, glow_gain=3, veil_gain=.001, bl_gain=0, bl_len=45, ray_gain=1.1, ray_len=6,
                 st_gain=.35, tint=(.7, 1, 1.45), ar_gain=0, gh_gain=1, gh_blades=8, gh_cat=.4,
                 gh0_pos=-1.2, gh0_size=7, gh0_gain=.003, gh0_ring=0, gh1_gain=.006)
    PRESETS = {
        1: LEJOS,
        2: dict(LEJOS, master=12, core_rad=8, glow_gain=.6, veil_gain=.0004, bl_gain=.2, bl_len=41, ray_gain=.03, ray_len=18,
                st_gain=0, tint=(.85, 1, 1.22), ar_gain=.0045, ar_rad=165, ar_width=8, ar_disp=17, ar_pos=-.14, ar_break=.95,
                ar_fib=.45, ar_seed=10, ar_rot=-50, gh_blades=18, gh_cat=.5,
                gh0_pos=-1.48, gh0_size=27, gh0_gain=.009, gh0_ring=1, gh1_gain=0),
        3: dict(LEJOS, glow_gain=1, veil_gain=.0004, ray_gain=.35, ray_len=5, st_gain=.08, gh_gain=.5),
        4: dict(LEJOS, glow_gain=8, veil_gain=.005, ray_gain=2.6, ray_len=10, st_gain=.8, gh_gain=2.5),
    }
    def flf_preset(only):
        for n, v in PRESETS.get(int(g["preset"].getValue()), {}).items():
            if only is not None and n not in only:
                continue
            g[n].clearAnimated()
            for i, x in enumerate(v if isinstance(v, tuple) else (v,)):
                g[n].setValue(x, i)
    if event == "showPanel" and "ver_info" in g.knobs():
        try:
            import flare_lite_fast
            text = flare_lite_fast.version_text(g)
        except Exception:
            text = g["ver_info"].value()
        if g["ver_info"].value() != text:
            g["ver_info"].setValue(text)
    if event in ("inputChange", "forward", "red_forward", "relink"):
        flf_relink(g)
    elif event == "preset":
        flf_preset(None)
    elif event.startswith("preset_only:"):
        flf_preset(event.split(":", 1)[1].split(","))
flf_main(nuke.thisNode(), nuke.thisKnob().name() if nuke.thisKnob() else "")
'''

RELINK = """n = nuke.thisNode()
ns = {}
exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
ns["flf_main"](n, "relink")"""

UPGRADE = """try:
    import flare_lite_fast
except ImportError:
    nuke.message("Flare Lite Fast no esta instalado en este Nuke. Instalalo desde Studio Installer.")
else:
    flare_lite_fast.upgrade_button(nuke.thisNode())"""

# Nuke solo dibuja las primeras flechas de un nodo con muchas entradas: el resto se conecta desde el panel.
SLOTS = [(0, "plate (BG)", "El plate o render, lineal."),
         (1, "camara (CAM)", "La camara 3D del plano."),
         (2, "faro 1", "El Axis de un faro."),
         (3, "faro 2", "El Axis del otro faro."),
         (4, "luz roja 1", "El Axis de una luz trasera."),
         (5, "luz roja 2", "El Axis de la otra luz trasera."),
         (6, "matte de oclusion (MASK)", "Alfa de lo que tapa las luces: 1 = tapado. Apaga el flare del faro que queda detras."),
         (7, "profundidad (DEPTH)", "Pase con el canal depth.Z. Hace que los objetos tapen el haz volumetrico.")]

CONNECT = """n = nuke.thisNode()
path = n.fullName().rsplit(".", 1)
with (nuke.toNode(path[0]) if len(path) > 1 else nuke.root()):
    sel = [x for x in nuke.selectedNodes() if x.fullName() != n.fullName()]
if len(sel) != 1:
    nuke.message("Selecciona un solo nodo en el Node Graph y volve a tocar Conectar.")
elif not n.canSetInput(%d, sel[0]):
    nuke.message("No se puede conectar %%s: haria un ciclo." %% sel[0].name())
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

# Vuelve una lista de ajustes a sus valores: los del preset elegido o, sin preset, los de fabrica.
RESET = """n = nuke.thisNode()
values = %r
for k, v in values.items():
    n[k].clearAnimated()
    n[k].fromScript(v)
ns = {}
exec(n["knobChanged"].value().rsplit("\\nflf_main(", 1)[0], ns)
ns["flf_main"](n, "preset_only:" + ",".join(values))
ns["flf_main"](n, "relink")"""

RESET_ALL = """if nuke.ask("Volver todos los ajustes a los valores de fabrica?\\n\\nLas conexiones no cambian. Se puede deshacer con Ctrl+Z."):
    nuke.thisNode()["preset"].setValue(0)
""" + "    " + RESET.replace("\n", "\n    ")

PEAK = """n = nuke.thisNode()
a = [n["ang%d" % i].value() for i in range(2) if n["on%d" % i].value() > .5]
a = [x for x in a if x < 90]
if a:
    n["beam_full"].setValue(round(max(a) + .05, 1))
else:
    nuke.message("Ningun faro mira hacia la camara en este cuadro. Revisa 'el haz sale por' en Luz volumetrica.")"""

# nombre, texto, valor, min, max, parametro del kernel, ayuda
LOOK = [
    ("Nucleo", [("core_gain", "intensidad", 20, 0, 100, "CoreGain", "Disco del faro. Bajalo a 0 si el render ya trae el faro encendido."),
                ("core_rad", "radio", 4.6, 0, 30, "CoreRad", "En milesimas del ancho de imagen.")]),
    ("Halo y velo", [("glow_gain", "halo", 3, 0, 10, "GlowGain", ""), ("glow_rad", "radio halo", 6, 0, 50, "GlowRad", ""),
                     ("veil_gain", "velo", .001, 0, .05, "VeilGain", "Lavado amplio que levanta los negros."),
                     ("veil_rad", "radio velo", 180, 10, 600, "VeilRad", ""),
                     ("bl_gain", "resplandor", 0, 0, 2, "BlGain", "Mancha suave y grande del faro cerca y de frente."),
                     ("bl_len", "largo resplandor", 45, 1, 300, "BlLen", "")]),
    ("Destello", [("ray_gain", "intensidad", 1.1, 0, 6, "RayGain", ""), ("ray_len", "largo", 6, 0, 60, "RayLen", ""),
                  ("ray_num", "cantidad", 24, 3, 80, "RayNum", ""), ("ray_thin", "grosor", .32, .02, 1, "RayThin", ""),
                  ("ray_rnd", "irregularidad", .6, 0, 1, "RayRnd", ""), ("ray_seed", "semilla", 3, 0, 50, "RaySeed", ""),
                  ("ray_rot", "rotacion", 0, -180, 180, "RayRot", "")]),
    ("Raya", [("st_gain", "intensidad", .35, 0, 4, "StGain", ""), ("st_up", "largo arriba", 8, 0, 200, "StLenUp", ""),
              ("st_dn", "largo abajo", 16, 0, 200, "StLenDn", ""), ("st_thin", "grosor", 1.1, .1, 10, "StThin", ""),
              ("st_ang", "angulo", -5, -180, 180, "StAng", "0 = vertical. 90 = horizontal, tipo anamorfico.")]),
    ("Aro arcoiris", [("ar_gain", "intensidad", 0, 0, .05, "ArGain", "Referencia de cerca: 0.0045 con la intensidad general en 12."),
                      ("ar_rad", "radio", 165, 5, 600, "ArRad", ""), ("ar_width", "grosor", 8, .5, 60, "ArWidth", ""),
                      ("ar_disp", "separacion de colores", 17, 0, 80, "ArDisp", "Distancia entre el azul (adentro) y el rojo (afuera)."),
                      ("ar_pos", "posicion", -.14, -2, 2, "ArPos", "1 = centrado en el faro, 0 = centro optico, negativo = lado opuesto."),
                      ("ar_break", "cortado", .95, 0, 1, "ArBreak", "0 = aro completo. Mas alto = tramos que se apagan."),
                      ("ar_fib", "fibras", .45, 0, 1, "ArFib", ""), ("ar_seed", "semilla", 10, 0, 50, "ArSeed", "Cambia donde se corta."),
                      ("ar_rot", "rotacion", -50, -180, 180, "ArRot", "")]),
]
VOL = [
    ("Haz", [("vol_gain", "intensidad", 5, 0, 50, "VolGain", ""),
             ("vol_dens", "densidad", .04, 0, .5, "Dens", "Por metro. Mas alto = mas polvo, y el haz se apaga antes."),
             ("vol_cone", "apertura del haz", 13, 1, 60, "Cone", "Medio angulo del cono, en grados."),
             ("vol_spill", "luz fuera del haz", .02, 0, .3, "Spill", ""),
             ("vol_g", "brillo hacia camara", .55, -.9, .9, "Aniso", "Cuanto mas brilla cuando el haz viene hacia camara. 0 = igual desde todos lados.")]),
    ("Ruido 3D", [("vol_namt", "cantidad", .7, 0, 1, "NAmt", "0 = haz liso."),
                  ("vol_nsize", "tamano (m)", 1.2, .05, 10, "NSize", ""),
                  ("vol_nsharp", "contraste", 1.6, .2, 5, "NSharp", ""),
                  ("vol_wx", "viento x (m por seg)", .4, -10, 10, "WindX", ""),
                  ("vol_wy", "viento y", .1, -10, 10, "WindY", ""), ("vol_wz", "viento z", 0, -10, 10, "WindZ", "")]),
    ("Escala y calidad", [("vol_upm", "unidades por metro", 100, .01, 1000, "UPM", "Sale sola de la separacion entre los dos faros."),
                          ("vol_lamp", "radio del faro (m)", .09, .01, .5, "LampR", ""),
                          ("vol_max", "distancia maxima (m)", 150, 5, 500, "MaxDist", ""),
                          ("vol_steps", "pasos", 24, 4, 128, "Steps", "Mas = mas limpio y mas lento."),
                          ("vol_jit", "grano", .5, 0, 1, "Jit", "Rompe las bandas. Bajalo si subis los pasos.")]),
]
GHOSTS = [(-1.2, 7, .003, (1, .25, .7)), (2.3, 6, .006, (.1, .9, 1)), (.5, 4, 0, (1, .7, .4)),
          (-.6, 12, 0, (.4, .6, 1)), (1.5, 9, 0, (.5, 1, .6)), (-2.0, 22, 0, (.7, .5, 1))]


LOOK_KNOBS = (["master", "size", "use_beam", "forward", "aim_v", "aim_h", "beam", "beam_full", "leak", "dist_ref", "tint", "gh_gain", "gh_size",
               "gh_blades", "gh_soft", "gh_chroma", "gh_cat", "cen_x", "cen_y", "mask_rad", "mb_samples", "mb_shutter"]
              + [i[0] for _, items in LOOK for i in items]
              + ["gain0", "gain1", "col0", "col1", "red_gain", "red1", "red2", "red_col", "red_core", "red_rad", "red_glow",
                 "red_grad", "red_forward", "red_beam", "vol_on", "vol_sep", "vol_col", "depth_mode"]
              + [i[0] for _, items in VOL for i in items if i[0] != "vol_upm"]
              + ["gh%d_%s" % (i, k) for i in range(6) for k in ("pos", "size", "gain", "ring", "col")])


def _load_kernel(blink, kernel=KERNEL, first="CoreGain"):
    """Carga y compila el kernel. Devuelve True si aparecieron sus parametros."""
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
            print("Flare Lite Fast: %s listo (%s)" % (kernel, step.__name__))
            return True
    return False


def _report(blink):
    info = ["Flare Lite Fast: el BlinkScript no compilo.",
            "Nuke %s | NukeX: %s | Studio: %s | No comercial: %s | GPU: %s" % (
                nuke.NUKE_VERSION_STRING, nuke.env.get("nukex"), nuke.env.get("studio"), nuke.env.get("nc"), nuke.env.get("gpu"))]
    if not (nuke.env.get("nukex") or nuke.env.get("studio")):
        info.append("Este Nuke no es NukeX ni Studio: cargar un kernel nuevo requiere NukeX. Crealo una vez en NukeX y copia el nodo.")
    ks = [k for k in blink.knobs() if "_" in k and k.split("_")[0] not in ("note",)][:12]
    info.append("Kernel cargado: %s caracteres | knobs: %s" % (len(str(blink["kernelSource"].value())), ", ".join(ks)))
    info.append("Deje el nodo Flare a la vista: abrilo y toca Recompile para ver el error.")
    return "\n".join(info)


def _tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def is_flare(n):
    return n.Class() == "Group" and "gh0_pos" in n.knobs() and "beam" in n.knobs()


def node_version(n):
    """Version con la que se creo el nodo ("" = anterior a 0.4.0, no la guardaba)."""
    return n["flf_version"].value() if "flf_version" in n.knobs() else ""


def is_old(n):
    return _tuple(node_version(n) or "0") < _tuple(VERSION)


def version_text(n):
    if is_old(n):
        return SIGN % node_version(n) + "  <b>Hay una version mas nueva: %s</b>" % VERSION
    return SIGN % node_version(n)


def _parent(n):
    path = n.fullName().rsplit(".", 1)
    return nuke.toNode(path[0]) if len(path) > 1 else nuke.root()


def upgrade(old):
    """Reemplaza un nodo por uno de esta version: mismo nombre, lugar, conexiones y ajustes."""
    name, pos = old.name(), (old.xpos(), old.ypos())
    undo = nuke.Undo()
    undo.begin("Actualizar " + name)
    try:
        with _parent(old):
            new = create(old)
            if new is None:                     # no compilo: el nodo viejo queda como estaba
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
    """Boton del nodo. Se difiere: el nodo no puede borrarse mientras corre su propio boton."""
    path = node.fullName()
    if not is_old(node):
        nuke.message("Este nodo ya es de la ultima version instalada (%s)." % VERSION)
        return
    if nuke.ask("Actualizar %s de %s a %s?\n\nConserva conexiones y ajustes. Se puede deshacer con Ctrl+Z." % (
            node.name(), node_version(node) or "una version anterior", VERSION)):
        nuke.executeDeferred(lambda: upgrade(nuke.toNode(path)))


def upgrade_script():
    """Menu: actualiza los nodos viejos seleccionados o, sin ninguno seleccionado, todos los del script."""
    picked = [n for n in nuke.selectedNodes() if is_flare(n)]
    nodes = picked or [n for n in nuke.allNodes("Group", nuke.root(), recurseGroups=True) if is_flare(n)]
    old = [n for n in nodes if is_old(n)]
    if not old:
        nuke.message("No hay nodos viejos de Flare Lite Fast (%d revisados, version %s)." % (len(nodes), VERSION))
        return
    lines = ["%s  (%s)" % (n.fullName(), node_version(n) or "anterior a 0.4.0") for n in old]
    if not nuke.ask("Actualizar a %s?\n\n%s\n\nConservan conexiones y ajustes. Revisa el look: "
                    "entre versiones puede cambiar algun detalle." % (VERSION, "\n".join(lines))):
        return
    done = [n for n in (upgrade(nuke.toNode(q)) for q in [n.fullName() for n in old]) if n is not None]
    nuke.message("Actualizados: %d de %d." % (len(done), len(old)))


def _copy_settings(old, new):
    """Pasa entradas y ajustes (con animacion) de un nodo de una version anterior."""
    for i in range(8):
        new.setInput(i, old.input(i))
    names = [k for k in new.knobs() if k in LOOK_KNOBS and k in old.knobs()]
    for k in names:
        try:
            new[k].fromScript(old[k].toScript())
        except Exception as e:
            print("Flare Lite Fast: no pude copiar %s: %s" % (k, e))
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
            black = nuke.nodes.Constant(name="Negro", channels="rgba")
            canvas = nuke.nodes.Reformat(name="Lienzo", type="to box", box_fixed=True, resize="distort", inputs=[black])
            canvas["box_width"].setExpression("BG.width")
            canvas["box_height"].setExpression("BG.height")
            mask = nuke.nodes.Merge2(name="Oclusion", operation="plus", bbox="B", inputs=[canvas, ins[6]])
            blink = nuke.nodes.BlinkScript(name="Flare", inputs=[mask])
            compiled = _load_kernel(blink)
            depth = nuke.nodes.Expression(name="Profundidad", expr0="0", expr1="0", expr2="0", expr3="depth.Z", inputs=[ins[7]])
            dcanvas = nuke.nodes.Merge2(name="LienzoProfundidad", operation="plus", bbox="B", inputs=[canvas, depth])
            vol = nuke.nodes.BlinkScript(name="Volumen", inputs=[dcanvas])
            vol_ok = compiled and _load_kernel(vol, KERNEL_VOL, "VolGain")
            vsum = nuke.nodes.Merge2(name="SumarVolumen", operation="plus", bbox="B", inputs=[blink, vol])
            vsw = nuke.nodes.Switch(name="ConVolumen", inputs=[blink, vsum])
            tb = nuke.nodes.TimeBlur(name="MotionBlur", inputs=[vsw])
            comp = nuke.nodes.Merge2(name="Sumar", operation="plus", bbox="B", inputs=[ins[0], tb])
            sw = nuke.nodes.Switch(name="Vista", inputs=[comp, tb])
            nuke.nodes.Output(name="Output1", inputs=[sw])
        if not compiled:
            text = _report(blink)
            print(text)
            if nuke.GUI:
                nuke.show(blink)
                nuke.message(text)
            return None   # no se borra nada, para poder ver el error
        blink["kernelSourceFile"].setValue("")   # el codigo ya queda guardado en el nodo
        if vol_ok:
            vol["kernelSourceFile"].setValue("")
        else:
            text = "Flare Lite Fast: el flare anda, pero la luz volumetrica no compilo. Mira el nodo Volumen dentro del Group."
            print(text)
            if nuke.GUI:
                nuke.message(text)

        section, everything = [], []        # ajustes de la seccion abierta / de todo el nodo

        def add(k, tip="", nl=True):
            if tip:
                k.setTooltip(tip)
            if not nl:
                k.clearFlag(nuke.STARTLINE)
            g.addKnob(k)
            if k.name() in LOOK_KNOBS:
                section.append(k)
            return k

        def dbl(name, label, v, lo, hi, param=None, tip="", nl=True):
            k = nuke.Double_Knob(name, label)
            k.setRange(lo, hi)
            add(k, tip, nl)
            k.setValue(v)
            if param:
                link[param] = name

        def begin(name, label, closed=False):
            everything.extend(section)
            del section[:]
            k = nuke.Tab_Knob(name, label, nuke.TABBEGINCLOSEDGROUP if closed else nuke.TABBEGINGROUP)
            g.addKnob(k)

        def end(name):
            if section:
                defaults = {k.name(): k.toScript() for k in section}
                add(nuke.PyScript_Knob("reset_" + name, "Resetear seccion", RESET % defaults),
                    "Vuelve esta seccion a los valores del preset elegido o, sin preset, a los de fabrica.")
                everything.extend(section)
                del section[:]
            g.addKnob(nuke.Tab_Knob(name + "_end", "", nuke.TABENDGROUP))

        add(nuke.Tab_Knob("flare", "Flare Lite Fast"))
        add(nuke.Text_Knob("ver_info", "", SIGN % VERSION))
        add(nuke.Text_Knob("status", "", "Conecta CAM y los Axis de las luces"))
        add(nuke.Enumeration_Knob("view", "ver", ["comp", "solo flare", "guias", "solo volumen"]),
            "Guias: cruz verde = la optica apunta a camara, roja = no.")
        add(nuke.Enumeration_Knob("preset", "preset", ["-", "Faro lejos", "Faro cerca (aro)", "Faro suave", "Fogonazo"]), nl=False)
        add(nuke.PyScript_Knob("relink", "Reconectar", RELINK), "Vuelve a leer la camara y los Axis.", False)
        add(nuke.PyScript_Knob("reset_all", "Resetear todo", ""), "Vuelve todos los ajustes a los valores de fabrica. Las conexiones no cambian.")
        begin("g_in", "Conexiones")
        for i, label, tip in SLOTS:
            add(nuke.Text_Knob("in_txt%d" % i, label, "-"), tip)
            add(nuke.PyScript_Knob("in_set%d" % i, "Conectar", CONNECT % (i, i)), "Conecta el nodo seleccionado en el Node Graph. " + tip, False)
            add(nuke.PyScript_Knob("in_del%d" % i, "Quitar", DISCONNECT % i), "Desconecta esta entrada.", False)
        end("g_in")
        dbl("master", "intensidad", 1, 0, 10, "Master")
        dbl("size", "tamano", 1, .1, 5, "Size")

        begin("g_beam", "Disparo por angulo")
        k = add(nuke.Boolean_Knob("use_beam", "usar rotacion del Axis"), "Dispara el flare cuando la optica apunta a camara. La direccion se elige en Luz volumetrica > el haz sale por, tambien con el volumen apagado.")
        k.setValue(True)
        link["UseBeam"] = "use_beam"
        for i in range(2):
            dbl("ang%d" % i, "angulo faro %d" % (i + 1), 0, 0, 180, None,
                "Solo lectura: grados entre el haz y la camara en este cuadro. 0 = apunta justo a camara.", i % 2 == 0)
        dbl("beam_full", "a pleno hasta (grados)", 0, 0, 90, "BeamFull", "Hasta este angulo el flare queda al 100%.")
        add(nuke.PyScript_Knob("peak", "Maximo en este cuadro", PEAK),
            "Parate en el cuadro donde tiene que explotar y toca aca.", False)
        dbl("beam", "caida (grados)", 30, .5, 90, "BeamWidth", "Grados que tarda en caer al 37% despues del tramo a pleno. Mas chico = fogonazo mas corto.")
        dbl("leak", "resto de costado", .01, 0, 1, "BeamLeak", "Intensidad que queda fuera del haz. Es 0 desde los 90 grados.")
        dbl("dist_ref", "distancia de referencia", 0, 0, 100, "DistRef", "0 = apagado. Si no, la intensidad cae con el cuadrado de la distancia y vale 1 a esta distancia. El disco del faro tambien crece al acercarse.")
        end("g_beam")

        begin("g_lamps", "Faros")
        for i in range(2):
            dbl("gain%d" % i, "faro %d" % (i + 1), 1, 0, 5, "Gain%d" % i)
            k = add(nuke.Color_Knob("col%d" % i, "color"), "", False)
            for c in range(3):
                k.setValue(1, c)
                link["Col%d%s" % (i, "RGB"[c])] = "col%d.%s" % (i, "rgb"[c])
        end("g_lamps")

        begin("g_reds", "Luces rojas traseras")
        dbl("red_gain", "intensidad", 1, 0, 10, "RedGain", "Independiente de la intensidad general de los faros.")
        dbl("red1", "roja 1", 1, 0, 5, "Gain2")
        dbl("red2", "roja 2", 1, 0, 5, "Gain3", "", False)
        k = add(nuke.Color_Knob("red_col", "color"))
        for c, v in enumerate((1, .13, .15)):
            k.setValue(v, c)
            link["Col2" + "RGB"[c]] = link["Col3" + "RGB"[c]] = "red_col." + "rgb"[c]
        dbl("red_core", "nucleo", 9, 0, 40, "RedCore", "Ponelo en 0 si el render ya trae la luz encendida.")
        dbl("red_rad", "radio nucleo", 3, 0, 20, "RedRad")
        dbl("red_glow", "halo", .2, 0, 3, "RedGlow")
        dbl("red_grad", "radio halo", 2.5, 0, 60, "RedGlowRad")
        add(nuke.Enumeration_Knob("red_forward", "el haz sale por", ["-Z", "+Z", "+X", "-X", "+Y", "-Y", "todos lados"]),
            "Eje del Axis que mira hacia atras del vehiculo.")
        dbl("red_beam", "caida (grados)", 70, .5, 180, "RedBeam", "Las traseras son difusas: se ven desde un angulo amplio.")
        end("g_reds")

        for gi, (title, items) in enumerate(LOOK):
            begin("g_look%d" % gi, title, gi > 1)
            for name, label, v, lo, hi, param, tip in items:
                dbl(name, label, v, lo, hi, param, tip)
            if title == "Halo y velo":
                k = add(nuke.Color_Knob("tint", "color (halo, rayos, raya)"))
                for c, v in enumerate((.7, 1, 1.45)):
                    k.setValue(v, c)
                    link["Glow" + "RGB"[c]] = "tint." + "rgb"[c]
            end("g_look%d" % gi)

        begin("g_ghosts", "Ghosts", True)
        dbl("gh_gain", "intensidad", 1, 0, 10, "GhGain")
        dbl("gh_size", "tamano", 1, .1, 5, "GhSize")
        dbl("gh_blades", "hojas del diafragma", 8, 3, 18, "GhBlades")
        dbl("gh_soft", "suavidad", 1.1, .02, 2, "GhSoft")
        dbl("gh_chroma", "aberracion", .06, 0, .5, "GhChroma")
        dbl("gh_cat", "ovalado hacia el borde", .4, 0, 1, "GhCat", "Los aplasta mas cuanto mas lejos estan del centro.")
        dbl("cen_x", "centro optico x", 0, -.5, .5, "CenX", "Corrimiento del centro del lente si el plate fue reencuadrado (fraccion del ancho).")
        dbl("cen_y", "centro optico y", 0, -.5, .5, "CenY", "Fraccion del alto.")
        for i, (p, s, gg, col) in enumerate(GHOSTS):
            dbl("gh%d_pos" % i, "ghost %d posicion" % (i + 1), p, -4, 4, "GP%d" % i, "1 = sobre el faro, 0 = centro, negativo = lado opuesto.")
            dbl("gh%d_size" % i, "tamano", s, 0, 80, "GS%d" % i)
            dbl("gh%d_gain" % i, "intensidad", gg, 0, .05, "GG%d" % i)
            dbl("gh%d_ring" % i, "anillos de color", 0, 0, 1, "GT%d" % i, "1 = anillos azul, violeta y rojo como en la referencia de cerca. 0 = usa el color de abajo.")
            k = add(nuke.Color_Knob("gh%d_col" % i, "color"))
            for c, v in enumerate(col):
                k.setValue(v, c)
                link["GC%d%s" % (i, "RGB"[c])] = "gh%d_col.%s" % (i, "rgb"[c])
        end("g_ghosts")

        begin("g_vol", "Luz volumetrica")
        k = add(nuke.Boolean_Knob("vol_on", "activar"), "Haz de los faros en el polvo o la niebla. Usa la posicion y la direccion de los Axis.")
        k.setValue(False)
        add(nuke.Enumeration_Knob("forward", "el haz sale por", ["-Z", "+Z", "+X", "-X", "+Y", "-Y"]),
            "Eje del Axis que mira hacia adelante del vehiculo. El disparo por angulo del flare usa la misma direccion.")
        dbl("aim_v", "ajuste vertical", 0, -45, 45, None, "Grados. Corrige el haz si el Axis no quedo alineado con la optica. Gira con el vehiculo.")
        dbl("aim_h", "ajuste horizontal", 0, -45, 45, None, "Grados. Segun como este orientado el Axis, vertical y horizontal pueden quedar cambiados.")
        dbl("vol_sep", "separacion real entre faros (m)", 1.2, .3, 3, None, "Medida real del vehiculo, para saber la escala de la escena.")
        for title, items in VOL:
            add(nuke.Text_Knob("vt_" + title.split()[0].lower(), "", "<b>%s</b>" % title))
            for name, label, v, lo, hi, param, tip in items:
                dbl(name, label, v, lo, hi, None, tip)
                vlink[param] = name
        k = add(nuke.Color_Knob("vol_col", "color del polvo"))
        for c, v in enumerate((.8, 1, 1.25)):
            k.setValue(v, c)
            vlink["Tint" + "RGB"[c]] = "vol_col." + "rgb"[c]
        add(nuke.Enumeration_Knob("depth_mode", "DEPTH viene como", ["distancia Z", "1/Z (ScanlineRender)", "distancia a camara"]),
            "Canal depth.Z de la entrada DEPTH, en unidades de la escena. Hace que los objetos tapen el haz.")
        vlink["DepthMode"] = "depth_mode"
        end("g_vol")

        begin("g_mb", "Oclusion y motion blur")
        dbl("mask_rad", "radio de oclusion", 5, 0, 40, "MaskRad", "Zona del alfa de MASK que se promedia sobre cada faro. Alfa 1 = tapado.")
        k = add(nuke.Int_Knob("mb_samples", "muestras de motion blur"), "1 = apagado. Cada muestra recalcula el flare.")
        k.setValue(1)
        dbl("mb_shutter", "obturador", .5, 0, 1)
        end("g_mb")

        begin("g_3d", "Datos 3D (automatico)", True)
        for r in range(3):
            add(nuke.XYZ_Knob("cam_r%d" % r, "camara fila %d" % r))
            g["cam_r%d" % r].setValue(1, r)
            for c in range(3):
                link["M%d%d" % (r, c)] = "cam_r%d.%s" % (r, "xyz"[c])
        add(nuke.XYZ_Knob("cam_t", "camara posicion"))
        dbl("cam_focal", "focal", 50, 1, 300, "Focal")
        dbl("cam_hap", "apertura horizontal", 24.576, 1, 60, "HAp")
        for kn, d, pa in (("cam_wt", 0, "WinT"), ("cam_ws", 1, "WinS")):
            k = add(nuke.XY_Knob(kn, "win_translate" if d == 0 else "win_scale"))
            for c in range(2):
                k.setValue(d, c)
                link[pa + "XY"[c]] = "%s.%s" % (kn, "xy"[c])
        for c in range(3):
            link["CT" + "XYZ"[c]] = "cam_t." + "xyz"[c]
        for i in range(N):
            dbl("on%d" % i, "luz %d activa" % (i + 1), 0, 0, 1, "On%d" % i)
            for kn, pa in (("pos", "P"), ("dir", "D")):
                add(nuke.XYZ_Knob("%s%d" % (kn, i), "%s %d" % (kn, i + 1)))
                for c in range(3):
                    link["%s%d%s" % (pa, i, "XYZ"[c])] = "%s%d.%s" % (kn, i, "xyz"[c])
        dbl("depth_on", "profundidad conectada", 0, 0, 1)
        vlink["DepthOn"] = "depth_on"
        dbl("mask_on", "mascara conectada", 0, 0, 1, "MaskOn")
        end("g_3d")

        g["reset_all"].setValue(RESET_ALL % {k.name(): k.toScript() for k in everything})
        add(nuke.Tab_Knob("about", "Acerca de"))
        add(nuke.Text_Knob("about_text", "", "<b>Flare Lite Fast %s</b><br>Flares de faros y luz volumetrica guiados por la camara 3D."
                           "<br>Creado por Javi Bravo.<br><br>El nodo guarda su propio codigo en el script: instalar una version"
                           "<br>nueva no cambia los nodos que ya existen. Actualizalos con este boton." % VERSION))
        add(nuke.PyScript_Knob("upgrade", "Actualizar este nodo", UPGRADE), "Lo reemplaza por la version instalada, con sus conexiones y ajustes.")
        add(nuke.PyScript_Knob("web", "Novedades", "import webbrowser; webbrowser.open('%s/releases')" % REPO_URL))
        add(nuke.PyScript_Knob("kofi", "Ko-fi", "import webbrowser; webbrowser.open('%s')" % KOFI_URL), "", False)
        k = add(nuke.String_Knob("flf_version", "version"))
        k.setValue(VERSION)
        k.setVisible(False)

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
        g["knobChanged"].setValue(CALLBACK)
        for i, n in enumerate([bg, cams[0] if cams else None] + axes):
            if n is not None:
                g.setInput(i, n)
        if old:
            _copy_settings(old, g)
        ns = {}
        exec(CALLBACK.rsplit("\nflf_main(", 1)[0], ns)
        ns["flf_main"](g, "relink")
        return g
    except Exception:
        if g is not None:
            nuke.delete(g)
        raise
    finally:
        undo.end()
