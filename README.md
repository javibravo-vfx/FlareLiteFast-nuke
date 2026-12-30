# Flare Lite Fast for Nuke

Headlight flares and volumetric beams driven by your 3D camera and one Axis per light.

## Install

**With [Studio Installer](https://github.com/javibravo-vfx/Studio-installer) 0.7 or newer** (recommended): tick *Flare Lite Fast* in
**Tools for Nuke** and press Install. It is loaded by [Studio Toolbar for Nuke](https://github.com/javibravo-vfx/StudioToolbar-nuke) 0.8 or newer.

**By hand:** unzip the release, copy the `FlareLiteFast` folder to your `.nuke` folder, add this line to `.nuke/init.py` and restart Nuke:

```python
nuke.pluginAddPath("./FlareLiteFast")
```

Creating the node needs **NukeX or Nuke Studio** (it uses BlinkScript). The node's labels are in Spanish.

## Use

Select the plate, the camera and the Axis nodes, press **Tab** and type *Flare Lite Fast*: it connects itself.

| Input | What goes there |
| :--- | :--- |
| `BG` | the plate, linear |
| `CAM` | the 3D camera |
| `FARO_1`, `FARO_2` | the headlights' Axis nodes |
| `ROJA_1`, `ROJA_2` | the tail lights' Axis nodes |
| `MASK` | alpha of what covers the lights (1 = hidden) |
| `DEPTH` | depth pass (`depth.Z`), so objects cover the volumetric beam |

1. **ver › guias** shows a cross on each lamp: green when it points at the camera, red when it doesn't. If it is the other way round, change **el haz sale por**.
2. On the frame where it has to burst, press **Maximo en este cuadro**. **caida** sets how fast it fades as the lamp turns.
3. **Luz volumetrica › activar** adds the beams. Set the real distance between the headlights: it gives the scale of the scene.

To update a node made with an older version, select only that node and create a new one: it takes its inputs and settings.

## What is physical and what isn't

Position, direction, distance falloff and the volumetric beams are computed from the scene. The look of the flare (starburst, ring,
ghosts) is art directed: it doesn't trace a real lens. Objects cover the beams but don't cast shadows inside them.

Created by **Javi Bravo** · [Support me on Ko-fi](https://ko-fi.com/R6R51FQ52H)
