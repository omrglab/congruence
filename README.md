# Congruence

Interactive light installation. 16 motorized mirrors in a ring, 1 laser beam each. The beams pass through exact points in space. 2 visitors shape the pattern by hand. Sound comes from the same values.

Interactive version (simulated): https://omrglab.com/congruence

![Rendering of the ring](images/ring_render.jpg)
*Rendering. The installation is not built yet.*

## Status, December 2026
- Mirror unit, revision 4: designed. No unit of this revision has been built.
- Firmware and show control: tested in simulation only. Not run on real boards.

## Safety
**The laser is dangerous to eyes.** Nothing in this repository has been tested with a laser. The interlock and the other protections are designs, not proven safety functions. The normal firmware has no aiming limits: a unit points wherever it is told. Do not fit the printed pan and tilt stops with this firmware; it homes by turning up to a full turn.
A show with an audience needs its own permits, measurements and a qualified operator.

## Contents
| Folder | What |
|---|---|
| `cad/` | mirror unit: STEP, STL for printing, CAD source in Python (build123d), parts list, assembly manual |
| `electronics/` | base board R4 and yoke board R2: gerbers, netlists (IPC-356), STEP, pinout |
| `firmware/` | RP2350 firmware, configurator page, 16 simulated units for a PC, tests, protocols |
| `touchdesigner/` | show control: mirrors, sound, visuals |
| `web_demo/` | the interactive version as 1 HTML file, with source |
| `motion/` | beam and hand motion as JSON, 60 frames per second for the videos |
| `blender/` | installation scene, textures, scripts |
| `unreal/Show` | Unreal 5.7 project for the video, without people |
| `unreal/Live` | Unreal 5.7 live monitor, source |

![Exploded view of the mirror unit](images/exploded_view.jpg)
*CAD drawing.*

## Notes
- TouchDesigner 2025.33230 or newer. Start with `touchdesigner/start_show.bat`. `sound.toe` needs 2 free synths: TAL-NoiseMaker and Surge XT.
- Blender 5.2: `blender/congruence_scene.blend`.
- Some scripts have fixed paths under `C:/Congruence` from the original folder layout. Change them before use.
- Left out because their licenses don't allow sharing: characters and clothes in the Unreal scene.
- `web_demo/` contains three.js (MIT license).

## License
- Code (firmware, scripts, web version, TouchDesigner projects, Unreal source): MIT, see `LICENSE`.
- Designs, documents, scenes, pictures and sounds (`cad/`, `electronics/`, `motion/`, Blender and Unreal scenes): Creative Commons Attribution 4.0, see `LICENSE-DESIGNS.txt`. Credit: "Congruence by OMRG, omrglab.com".
- Source scripts inside the design folders are code: MIT.
