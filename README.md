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

- **2D plan**: rooms with area and size, walls, windows, doors, fixtures, site.
  Click a room for its dimensions and fixtures. The sidebar gives the gross area
  (to the outside of the walls, as BBR counts it) and the floor area inside the rooms. `M` measures between two points
  (snaps to wall ends), `F` fits the view, `Esc` clears.
- **3D**: the same data extruded: walls with window and door openings, floors,
  built-in fixtures, plot. "Dollhouse" lowers the walls to look inside.
- **3D** also has the roof (a gable at each end of the main wing, and one wide gable over
  the living room and covered terrace), built from the photos.
- Amber dashed lines mark **estimates**. The sidebar shows how sure each size is: measured,
  from the sale plan, or estimated.

## Scanning with LiDAR

Loose furniture (beds, sofas, tables, desks) is left out of the model until the
scans arrive; only the built-in fixtures from the sale plan are drawn
(`LOOSE_FURNITURE = False` in `tools/build_home.py`). The scans bring it back
with real sizes.

### Which device

Both devices we have can scan:

| Device | LiDAR? | Best for |
|---|---|---|
| iPad Pro 12.9" 4th generation (2020, A12Z) | Yes | Room scans: the big screen shows what's been missed while you walk |
| iPhone 13 Pro | Yes | Tight spots (WC, utility room, behind furniture) and quick checks |

Scan a room with one device from start to finish; the two give slightly different
results, so don't mix them within one room. (For reference: Apple lists LiDAR on
the 12.9" iPad Pro from the 4th generation on, and on the 11" from the 2nd.)

### Which apps

Pick an app built on Apple's **RoomPlan**. It recognises walls, doors, windows
and furniture and exports them as separate, labelled boxes with real sizes, which
is what `data/home.json` needs. A raw LiDAR mesh is a lumpy surface instead, and
much harder to turn into walls and furniture.

| App | Use it for | Export to ask for |
|---|---|---|
| **Polycam**, *Room* mode | Main choice: one scan per room, RoomPlan-based | **USDZ** |
| **Room(Scan)** | Alternative if Polycam's export is behind a subscription | **USDZ** (it also makes a PDF floor plan) |
| **3D Scanner App** (Laan Labs) or **Scaniverse** | Detailed mesh of one awkward object or corner, if RoomPlan gets it wrong | OBJ or USDZ |
| Apple **Measure** (built in) | Quick checks: wall thickness at a window reveal, a single distance | Write it in `data/measurements.md` |

Free tiers and prices change. If one app hides the USDZ export behind a paywall,
try the next. Name each file after its room (`kitchen.usdz`, `living.usdz`, …;
the full list is in [CAPTURE.md](CAPTURE.md)) and put it in `scans/`. The
importer will be written around the first file that arrives.

## How it fits together

```
data/home.json      the model: rooms, walls, openings, furniture, site, roof (metres)
tools/build_home.py builds home.json: the house from the sale plan, the rest from HA
tools/import_ha.py  reads the Home Assistant dashboard plans (garage, site, furniture hints)
reference/          the sale plan (salgsplan.png) and the plot sketch
viewer/index.html   2D + 3D viewer, reads data/home.json
icons/              app icon (icon.svg, 180/192/512 PNG) and manifest.webmanifest at the root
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

Kept out of git (`.gitignore`): `photos/exterior/garden-summer.webp`, which shows
family members, and `reference/aerial-google.webp`, which shows the street name.
They stay on the local disk only; the model doesn't need them to build or display.

The Home Assistant dashboard plan (`~/ha/ha-config/build_plan.py`) can later be
generated from `data/home.json` instead, so both stay in step.
