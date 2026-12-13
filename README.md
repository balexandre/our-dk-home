# Home design

A measured 2D plan and 3D model of the house, plot and furniture, built up from
estimates to real measurements.

![status](https://img.shields.io/badge/status-sale%20plan%20%2B%20estimates-7d9fc4)

## View it

Online, through GitHub Pages: <https://balexandre.github.io/our-dk-home/> (Settings → Pages →
deploy from the `master` branch, root folder).

Locally:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000/viewer/>.

- **2D plan**: rooms with area and size, walls, windows, doors, furniture, site.
  Click a room for its dimensions and furniture. `M` measures between two points
  (snaps to wall ends), `F` fits the view, `Esc` clears.
- **3D**: the same data extruded: walls with window and door openings, floors,
  furniture boxes, plot. "Dollhouse" lowers the walls to look inside.
- **3D** also has the roof (a gable at each end of the main wing, and one wide gable over
  the living room and covered terrace), built from the photos.
- Amber dashed lines mark **estimates**. The sidebar shows how sure each size is: measured,
  from the sale plan, or estimated.

## How it fits together

```
data/home.json      the model: rooms, walls, openings, furniture, site, roof (metres)
tools/build_home.py builds home.json: the house from the sale plan, the rest from HA
tools/import_ha.py  reads the Home Assistant dashboard plans (garage, site, furniture hints)
reference/          the sale plan (salgsplan.png) and an aerial photo
viewer/index.html   2D + 3D viewer, reads data/home.json
scans/              LiDAR room scans (USDZ), one per room
photos/<room>/      reference photos
CAPTURE.md          what to measure, scan and photograph, and in what order
```

Coordinates: `u` runs along the house from the west corner of the entrance wall
towards the south‑east, `v` from the entrance wall towards the garden, `z` up.
All in metres. Every item has a `source`: `scan`, `tape` and `product` are measured;
`plan` (a size written on the sale plan) and `drawing` (scaled off it) come from
the sale plan; `ha`, `aerial`, `photo` and `sketch` are estimates.

Names are in English. Reading the sale plan: Entré = entrance, Gang = hallway,
Køkken = kitchen, Stue = living room, Bryggers = utility room, Bad = bathroom,
Værelse = bedroom. The heat-recovery ventilation plan
([hr-ventilation-plan](https://github.com/balexandre/hr-ventilation-plan)) was
traced from the same drawing; its door positions agree with these to a few cm.

## Roadmap

1. **2D from the sale plan** (done): rooms, walls, doors with swings, windows,
   built-in cupboards and fixtures from the drawing; garage, driveway and yard
   from Home Assistant; plot boundary from a hand sketch (`reference/plot-sketch.png`);
   roof, chimney, patio, shrubs, bike shelter, fence and hedge from photos.
2. **Measure**: ground‑truth tape measurements and per‑room LiDAR scans replace
   the estimates (see [CAPTURE.md](CAPTURE.md)).
3. **Furniture**: real pieces with real sizes, from scans, photos and product names.
4. **3D look**: materials and colours from photos, lighting, a walk‑through camera.
5. **Redesign**: move and swap furniture, try layouts per room, export back.

Before pushing to GitHub: `photos/exterior/garden-summer.webp` shows family members,
and the aerial shows the street name; keep the repo private or leave those out.

The Home Assistant dashboard plan (`~/ha/ha-config/build_plan.py`) can later be
generated from `data/home.json` instead, so both stay in step.
