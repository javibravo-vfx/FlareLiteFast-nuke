import nuke

_m = nuke.menu("Nodes").addMenu("Lite Fast")
_m.addCommand("Flare Lite Fast", "import flare_lite_fast; flare_lite_fast.create()")
_m.addCommand("Actualizar nodos de Flare Lite Fast", "import flare_lite_fast; flare_lite_fast.upgrade_script()")
