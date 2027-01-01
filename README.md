# Flare Lite Fast for Nuke

Headlight flares and volumetric beams driven by your 3D camera and one Axis per light.

## Install

**With [Studio Installer](https://github.com/javibravo-vfx/Studio-installer) 0.7 or newer** (recommended): tick *Flare Lite Fast* in
**Tools for Nuke** and press Install. It is loaded by [Studio Toolbar for Nuke](https://github.com/javibravo-vfx/StudioToolbar-nuke) 0.8 or newer.

**By hand:** unzip the release, copy the `FlareLiteFast` folder to your `.nuke` folder, add this line to `.nuke/init.py` and restart Nuke:

```python
nuke.pluginAddPath("./FlareLiteFast")
```

Creating the node needs **NukeX or Nuke Studio** (it uses BlinkScript).

## Use

Select the plate, the camera and the Axis nodes, press **Tab** and type *Flare Lite Fast*: it connects itself.

Nuke only draws the first input arrows until they are used: connect the rest from the panel's **Inputs** section (select a node, press **Connect**).

| Input | What goes there |
| :--- | :--- |
| `BG` | the plate, linear |
| `CAM` | the 3D camera |
| `LIGHT_1`, `LIGHT_2` | the headlights' Axis nodes |
| `TAIL_1`, `TAIL_2` | the tail lights' Axis nodes |
| `MASK` | alpha of what covers the lights (1 = hidden) |
| `DEPTH` | depth pass (`depth.Z`), so objects cover the volumetric beam |

1. **View › Guides** shows a cross on each lamp: green when it points at the camera, red when it doesn't. If the beam comes out the wrong way, change **Volumetric › Light exits along**; the flare uses that direction too.
2. In **Burst by Angle**, go to the frame where it has to burst and press **Peak on This Frame**. **Falloff** sets how fast it fades as the lamp turns. The default (10 degrees) was measured on real headlights.
   The default look expects an ACEScg script; if a camera sensor clips the lamp, clamp the result at the same value.
3. In **Distance**, set the real **Headlight spacing**. With that, the camera gives the brightness of the flare on every frame. The camera needs its real focal length and horizontal aperture.
4. **Volumetric › Enable volumetric light** adds the beams. The scale comes from **Flare › Distance › Headlight spacing**.

Every section has its own **Reset** button, and **Reset All** is at the top.

A node keeps its own code in the script, so installing a new version doesn't change the ones you already have. Update them with **Lite Fast › Update Flare Lite Fast Nodes** (the selected ones, or all), or from the node's **About** tab.

## What is physical and what isn't

Position, direction, distance falloff and the volumetric beams are computed from the scene. The look of the flare (starburst, ring,
ghosts) is art directed: it doesn't trace a real lens. Objects cover the beams but don't cast shadows inside them.

Created by **Javi Bravo** · [Support me on Ko-fi](https://ko-fi.com/R6R51FQ52H)
