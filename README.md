# Home design

A measured 2D plan and 3D model of the house, plot and furniture, built up from
estimates to real measurements.

![status](https://img.shields.io/badge/status-sale%20plan%20%2B%20estimates-7d9fc4)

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
data/home.json      the model: rooms, walls, openings, furniture, site, roof (metres), appearance
tools/build_home.py builds home.json: the house from the sale plan, the rest from HA
tools/import_ha.py  reads the Home Assistant dashboard plans (garage, site, furniture hints)
tools/draw_isometric.py  isometric illustration from home.json (--view garden|west|street|east|all)
illustration/       the drawn SVGs, one per corner
reference/          the sale plan (salgsplan.png) and the old plot sketch (the plot now comes from an aerial)
viewer/index.html   2D + 3D viewer, reads data/home.json
icons/              app icon (icon.svg, 180/192/512 PNG) and manifest.webmanifest at the root
scans/              LiDAR room scans (USDZ), one per room
photos/<room>/      reference photos
garden-2027/        three plans for a new garden (index.html shows them), the scripts that draw them, and garden photos
CAPTURE.md          what to measure, scan and photograph, and in what order
```

Coordinates: `u` runs along the house from the west corner of the entrance wall
towards the south‑east, `v` from the entrance wall towards the garden, `z` up.
All in metres. Every item has a `source`: `scan`, `tape` and `product` are measured;
`plan` (a size written on the sale plan) and `drawing` (scaled off it) come from
the sale plan; `ha`, `aerial`, `photo` and `sketch` are estimates; `observed` is seen on site.

Names are in English. Reading the sale plan: Entré = entrance, Gang = hallway,
Køkken = kitchen, Stue = living room, Bryggers = utility room, Bad = bathroom,
Værelse = bedroom. The heat-recovery ventilation plan
([hr-ventilation-plan](https://github.com/balexandre/hr-ventilation-plan)) was
traced from the same drawing; its door positions agree with these to a few cm.

## Rendering it

Anything that draws the house (the viewer here, a dashboard, a render) takes the
shapes from `data/home.json` and the look from its `appearance` section: what
each part is made of, its colour, and which photos show it. Read that section
before drawing; don't guess materials. The main points:

- Outer walls, the garage and the garden wall are light grey-white **brick**,
  with a **dark grey band** from 2.35 m up to the eave.
- The **gables** (east and west of the main wing, south of the living room) are
  **white vertical wooden boards**, never brick. Over the covered terrace the
  gable is open, and you see its white panelled ceiling.
- **Roof** dark grey, black fascias, white soffits. The garage roof is flat.
- **Arched garden gate** in black wrought iron between the house and the garage.
  It is the only way into the garden: hedges, the fence and the garage close the
  plot all round.
- **Hedges**: on the north side (driveway, bike shelter) dense and clipped flat,
  about 2 m; round the garden a looser, thinner border of mixed shrubs
  (`style: "informal"`, `width`) on one continuous **bark bed** (area `bark-bed`,
  rusty steel edge; `lawnEdge` is the hand-drawn line). The east **fence** is
  green-grey stained wood with a lattice top. From its south end the boundary is
  the neighbour's brown **shed wall** (fence kind `wall`) for about 8 m, with a
  slate bed in front; the shrubs start after it.
- **Trees** carry a `species`: two cherries, two apples and a nectarine, all
  planted in summer 2026, an old apple tree with the bird feeder, a corkscrew
  hazel, two weeping trees by the west gable and three tall conifers.
- **Beds** (`site.planters`, x and y are the centre): herbs, two strawberry beds
  with covers, one long vegetable bed, a black berry box, and the compost bin.
  The sizes taped on 2026-12-24 are in [garden-2027/](garden-2027/).
- `site.sun` holds what is seen on site: the strip beside the west gable gets at
  most about 1 h of sun a day in summer.
- `appearance.notModelled` lists what is really there but not in the model
  (street conifers, kerb walls, the low dog fence).

Colours there are picked from photos. Change them in `tools/build_home.py`
(`APPEARANCE`), not in the JSON.

## Roadmap

1. **2D from the sale plan** (done): rooms, walls, doors with swings, windows,
   built-in cupboards and fixtures from the drawing; garage, driveway and yard
   from Home Assistant; plot boundary traced on an aerial photo fitted to the roofs
   (south and west, `AERIAL` in `tools/build_home.py`), east fence from the tape;
   roof, chimney, patio, shrubs, bike shelter, fence and hedge from photos;
   the terrace ceiling, the arched garden gate (the only way into the garden:
   hedges, fence and garage close the plot all round) and the driveway hedge.
2. **Measure**: ground‑truth tape measurements and per‑room LiDAR scans replace
   the estimates (see [CAPTURE.md](CAPTURE.md)).
3. **Furniture**: real pieces with real sizes, from scans, photos and product names.
4. **3D look**: materials and colours from photos, lighting, a walk‑through camera.
5. **Garden 2027**: three plans to choose from, see [garden-2027/](garden-2027/).
6. **Redesign**: move and swap furniture, try layouts per room, export back.

Kept out of git (`.gitignore`): `photos/exterior/garden-summer.webp`, which shows
family members, and `reference/aerial-google.webp`, which shows the street name.
They stay on the local disk only; the model doesn't need them to build or display.

The Home Assistant dashboard plan (`~/ha/ha-config/build_plan.py`) can later be
generated from `data/home.json` instead, so both stay in step.
