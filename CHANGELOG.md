# Changelog — Flare Lite Fast

## 0.9.0
- **The intensity now comes out of the camera**: new **Distance** section, on by default. The flare has the brightness of the
  measured plates for the distance and focal length of each frame, whatever the units of the scene. It needs both headlights,
  their real spacing and the camera's real horizontal aperture
- The section shows the distance in meters and the resulting brightness on the current frame
- **Headlight spacing** moved there from Volumetric; its default is now 1.08 m
- Burst by angle measured again with a 3D solve of the vehicle: falloff 10 degrees (was 16)
- Updated nodes keep their brightness: choose the lens, or turn on **Scale with the camera**, to use it

## 0.8.0
- **The preset menu is now Lens**, and it names the lens the look was measured on: **Angenieux Optimo Ultra Compact 37-102mm**.
  There is a version with a centered optical axis, for plates from another camera
- It turns to **Custom** when a control of the look changes, and shows the lens again if you go back to its values
- Removed the old presets (Far, Close, Soft, Burst): they were matched by eye to graded video, not to linear plates
- The lens no longer changes the intensity or the burst by angle, which belong to the lamp and the shot

## 0.7.0
- **New look measured on linear plates of real headlights** (ACEScg). It is what a new node starts with, and it is also the
  **Measured headlights** preset: halo shape and color, starburst, ring, ghosts, optical center and burst by angle
- **The rainbow ring opens and closes**: on real lenses it is centered on the optical axis and passes next to the lamp, so it
  shrinks as the lamp crosses the center of the frame. New control **Grow off center** (0 = fixed size, as before)
- The ghost with a blue center and a red rim is on by default, one per headlight
- The previous presets look the same as before. Nodes updated from an older version keep their look

## 0.6.0
- **Everything in English**: panel, tooltips, messages, menus and input names
- **Panel reorganized** in tabs (Flare, Volumetric, 3D Data, About) with dividers; every element folds away
- **A reset button at the top of each section** (Core, Glow and Veil, Starburst, Streak, Rainbow Ring, Ghosts, Headlights…) and one
  for the whole Volumetric tab. They always go back to the defaults, whatever the preset
- **Double-click on a slider goes back to its default** instead of 0. The node first checks that Nuke still saves those values

## 0.5.0
- **Resetear seccion** at the end of every section: back to the chosen preset's values or, without a preset, to the factory
  ones. Animation on those controls is removed; connections aren't touched
- **Resetear todo** at the top: the whole node back to factory values (asks first)

## 0.4.2
- **Fixed a dark, noisy hole behind each headlight** in the volumetric beams, seen when the lamp points away from the camera.
  The beams are also cleaner with the same number of steps
- **Conexiones** section: every input (plate, camera, headlights, tail lights, occlusion matte and depth) with what is plugged
  in it, and a button to connect the node selected in the graph. Nuke only draws the first arrows of a node with this many inputs
- The Axis direction (**el haz sale por**) and its vertical / horizontal correction are now in **Luz volumetrica**. The flare's
  burst by angle still uses that same direction

## 0.4.0
- **los faros apuntan a** is now at the top of the panel: the Axis direction (X, Y, Z or their negatives) the light leaves by,
  for the volumetric beams and the flare. With **ajuste vertical / horizontal** to correct the aim in degrees
- **The node shows its version and author** at the top of its panel, and says when a newer one is installed
- **Acerca de** tab: version, release notes and **Actualizar este nodo**, which replaces the node in place: same name,
  connections and settings (Ctrl+Z undoes it)
- **Lite Fast › Actualizar nodos de Flare Lite Fast** updates the selected nodes, or every old one in the script, also those
  made before 0.4.0. A node keeps its own code in the script, so old scripts need this to get new features

## 0.3.0
First public release.
- **Headlight flare driven by 3D**: connect the plate, the camera and one Axis per light. It follows each lamp, bursts when it
  points at the camera and fades as it turns away
- Core, glow, veil, starburst, streak, rainbow ring and up to 6 ghosts, with presets
- **Tail lights** with their own inputs and look
- **Volumetric beams** (off by default): the headlights' light in dust or fog, with 3D noise and wind. A DEPTH input lets
  objects cover the beam
- Occlusion mask, motion blur, optical centre offset for reframed plates
