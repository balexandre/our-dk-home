# Capture plan: getting real measurements into the model

The model starts from the Home Assistant dashboard plan. Every item in it is an
**estimate** until a scan or a tape measurement replaces it. The viewer marks
estimates with an amber dashed line, and the sidebar shows how much is measured.

Work in this order. Each step is useful by itself, so you can stop after any of them.

## 0. Check the iPad first (1 minute)

The 1st‑generation 12.9" iPad Pro (2015) has **no LiDAR**. LiDAR arrived with the
12.9" 4th generation (2020) and the 11" 2nd generation.

Settings → General → About → **Model Name**.

(Ceilings are 2.30 m, written on the sale plan, so no need to measure them.)

| Model name says | What to do |
|---|---|
| iPad Pro (12.9-inch) (4th generation) or later | LiDAR route, steps 1–4 below |
| iPad Pro (12.9-inch) (1st/2nd/3rd generation) | No LiDAR. Skip step 2, do steps 1, 3 and 4 with a laser measure. An iPhone Pro (12 Pro or later) has LiDAR and works for step 2. |

## 1. Ground truth with a tape or laser measure (15 minutes)

The rooms now come from the sizes written on the sale plan, so most of the inside
is already right. What the plan doesn't say is how thick the **outer walls** are,
and that one number moves the whole outline. Write the results in
`data/measurements.md` (any format, just say from where to where).

1. **Outer wall thickness**, at the front door or a window reveal, inside face to
   outside face. The clues disagree: 0.28 m if the house is 16.34 m long (old HA
   notes), 0.43 m if the BBR area of 159 m² is exact. The model uses 0.35 m.
2. **House outside, long side** (the entrance wall). The model says 16.48 m.
3. **Living room extension outside**: how far it sticks out into the garden, and
   its width. The model says 3.36 m and 5.99 m.
4. **Garage + office outside**, long and short side, and where the garage's
   corner sits relative to the house's north-east corner.
5. **Covered terrace**: width (the model guesses 2.0 m) and where the post stands.
6. **WC shower:** where is it, and how big?

## 2. LiDAR room scans (2–3 minutes per room)

Use an app built on Apple's **RoomPlan**: it gives walls, doors, windows and
furniture as clean boxes with real dimensions, which is exactly what the model
needs. Good candidates: **Polycam** (Room mode), **3D Scanner App**,
**RoomScan LiDAR**. What matters is the export: we want **USDZ** (best), or
OBJ/GLB. Try a free one first; if its export is paywalled, try the next. Send me
whatever file you get and I'll write the importer around it.

How to scan each room:

- Lights on, interior doors open, nothing leaning against the walls if possible.
- Start in a corner, walk the room's edge slowly about 1 m from the walls, and
  sweep up to the ceiling line and down to the floor line as you go.
- Look straight at every door and window for a second so it is detected.
- Close the loop where you started. One room per scan.
- Export and name the file after the room id: `catarina`, `andre`, `tiago`, `wc`,
  `entrance`, `hallway`, `kitchen`, `utility`, `living`, `bathroom`, `bedroom`,
  `garage`, `office`.
  Put it in `scans/`.

If the app offers a **multi‑room / whole‑home** scan, do one of those too: it
shows how the rooms sit next to each other.

Outdoors (driveway, garden, plot) LiDAR only reaches about 5 m. The plot outline
already comes from the aerial photo; step 1's tape measurements are enough there.

## 3. Photos (30 seconds per room, 10 seconds per piece of furniture)

For the 3D look (colours, materials) and for anything the scan missed:

- **Each room:** one photo from each corner, looking across the room.
- **Each piece of furniture you want in the model:** one photo from the front at
  an angle. If it's from IKEA or another shop, its product name is even better:
  exact dimensions come from the product page.
- **Materials:** a close‑up of each floor type, the wall colour, kitchen fronts
  and worktop.

Put them in `photos/<room-id>/`. File names don't matter.

## 4. Furniture the scan doesn't catch

RoomPlan recognises beds, sofas, tables, chairs, storage, appliances, bath, toilet,
sink and TV. Anything else (desks, shelves, rugs, plants), list it in
`data/furniture.csv` with width × depth × height in cm and the room:

```csv
room,name,w_cm,d_cm,h_cm,notes
andre,Gaming desk,140,70,75,IKEA UPPSPEL
living,Bookshelf,80,28,202,IKEA BILLY
```

## What I do with each delivery

| You send | I update |
|---|---|
| `data/measurements.md` | overall scale, wall thickness, ceiling height; the plan snaps to them |
| `scans/<room>.usdz` | that room's walls, doors, windows and furniture, marked `scan` |
| `photos/` | colours and materials in the 3D view, missing furniture |
| `data/furniture.csv` | furniture boxes, marked `product` or `tape` |
