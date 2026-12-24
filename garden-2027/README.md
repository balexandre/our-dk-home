# Garden 2027

Three plans for the garden, drawn to scale on top of the measured model in
[`data/home.json`](../data/home.json), plus a sheet of the garden as it is today.
Drawn on 24 December 2026. Nothing is chosen yet and **nothing is priced yet**.

[See them as a web page](https://balexandre.github.io/our-dk-home/garden-2027/) (`index.html`).
Its areas, sizes and sun numbers are typed in by hand: update them when the plans change.

Print [plans/garden-plans-A3.pdf](plans/garden-plans-A3.pdf) on A3 at 100% and it is 1:125.

## The brief

- Clean and Nordic: few materials, calm lines.
- More places to sit: shade at midday, sun in the evening.
- Flowers and wildlife, above all bees and birds.
- The amount of lawn should differ between the plans.
- May move: the vegetable beds and the round box shrubs.
  Stays: the young fruit trees and the shrub border.

## The plans

| m² | Today | A | B | C |
|---|---|---|---|---|
| Mown lawn | 471 | 405 | 273 | 121 |
| Long grass and meadow | | | 80 | 133 |
| Flower planting | | 20 | 28 | 101 |
| Shade planting | | 34 | 34 | 34 |
| New gravel | | 7 | 50 | 95 |
| Timber deck | | 13 | 15 | |

All three turn the dark strip beside the west gable into a shade garden with stepping
stones, and keep the growing space at 7.6 m².

### Today

![The garden today](plans/plan-today.png)

### A: Lounge by the conifers

Most lawn, smallest change. A low 4.0 x 3.2 m deck with a lounge corner straight out from
the covered terrace, a 3.0 m gravel circle with a fire bowl, flower borders on both sides
of the deck. The compost bin moves to the vegetable beds. All box shrubs stay.

![Plan A](plans/plan-a.png)

### B: Two garden rooms

A 4.4 x 3.4 m deck with a light pergola over half of it and a 4.4 m fire circle on one
axis, with a tall border between them. Gravel paths 1.2 m wide, long grass with bulbs round
the fruit trees, a border in front of the shed wall. The vegetable beds and compost bin
stand in line on gravel. One box shrub goes.

![Plan B](plans/plan-b.png)

### C: Garden walk

Least lawn, most flowers. A loop of gravel paths past the patio, the 4.0 m fire circle, a
4.4 x 3.6 m gravel lounge with a built-in bench, and a small kitchen garden. Drifts of
grasses and perennials along the paths, a flower meadow round the hazel. Three box shrubs
go.

![Plan C](plans/plan-c.png)

### B+: Garden rooms with a gravel lounge

The favourite so far. Plan B, with the timber deck replaced by a lounge as in plan C: 4.4 x 3.6 m
of gravel with a built-in L-shaped bench, under B's pergola of 2.6 x 3.3 m. The pergola stands
3.4 m from the boundary. The two tall borders reach the paths, where B leaves 20 cm of lawn.
Mown lawn 270 m², flower planting 30 m², new gravel 66 m², no deck; the other areas, and the sun
times, are as in B.

**[Build plan and shopping list](https://balexandre.github.io/our-dk-home/garden-2027/build.html)**
(`build.html`, also as [PDF](plans/build-plan-b-plus.pdf)): materials, amounts and order of work,
without prices. The amounts come from `tools/amounts.py` and the lounge drawing from
`tools/lounge.py`; the page itself is typed by hand.

![Plan B+](plans/plan-b-plus.png)

From the west lawn, and from the garden with the trees in front of the lounge see-through:

![Plan B+ from the west lawn](illustrations/b-plus-west.svg)

![Plan B+ from the garden](illustrations/b-plus-garden.svg)

Plan B is illustrated too: [west lawn](illustrations/b-west.svg), [garden](illustrations/b-garden.svg).
Positions and sizes come from the plans; plant heights, flower colours and furniture are only an idea.

## What is there today

| Plant | Where | Id in `home.json` |
|---|---|---|
| Cherry, 2 | west lawn | `tree-1`, `tree-3` |
| Apple, 2 | west lawn | `tree-2`, `tree-4` |
| Nectarine | west lawn | `tree-5` |
| Old apple tree, with the bird feeder | by the east fence | `tree-apple` |
| Corkscrew hazel | in front of the garage | `tree-twisted` |
| Conifers, 3 | south-east boundary | `conifer-1` to `-3` |
| Weeping trees, 2 | near the west gable | `tree-weeping-1`, `-2` |
| Round box shrubs, 5 | patio and east fence | `shrub-*`, `box-strip-*` |

The five fruit trees were planted in summer 2026, have not fruited yet and stand in sun
all day. Keep grass away from their trunks: long grass competes with young trees.

| Bed | Size | How we know |
|---|---|---|
| Long bed + herbs + 2 strawberry beds, as a group | 2.70 m (long bed's outer edge to the stone strip) x 4.80 m (yard paving to the end of the beds) | taped |
| Herb bed, each strawberry bed | 1.20 x 0.80 m | taped |
| Black berry box | 1.20 x 0.80 m | taped; its position is estimated |
| Long bed: tomatoes, carrots, lettuce | 1.0 x 3.8 m | estimated |

How sure the rest is:

- **Taped:** house, garage, east fence, garden gate and the paving at the gate.
- **Sketched by hand:** the lawn edge of the bark bed on the west and south-west, the patio
  outline, the positions of the young trees, the south boundary.
- **Drawn too shallow:** where the boundary slants, in the south-east, the scripts offset beds
  along a direction that is not square to it, so beds there come out at about half the
  depth set in the script. This affects the slate bed by the shed wall, the south bark bed
  and the borders by the shed wall in B and C. Fix it when those depths are taped; the areas will change a
  little.
- **Estimated from photos:** conifers, weeping trees, compost bin, shed wall, slate beds,
  the bark bed's depth on the south side. The plot outline is good to about ±0.25 m.

## Sun

`tools/sun.py` works out the direct sun from the house, garage, hedges and big trees.

| Lounge on a clear 21 June | Shade 12:00 to 15:00 | Evening sun |
|---|---|---|
| A | about 85% of the time | 16:00 to 21:30 |
| B, under half a pergola | about 65%, pergola not counted | 15:30 to 21:15 |
| C | about 85% of the time | 16:00 to 21:30 |

**Limits.** The conifers' place and height are guesses, the neighbours' houses are left
out, and the location is rounded. For the strip beside the west gable the calculation gives
5 to 6 h a day in June, but on site it gets **at most 1 h a day in summer** and is damp in
winter. What is seen on site wins: that strip is planned as a shade garden. Treat the other
numbers as a guide too, and check them on a sunny day.

## Bees and birds

In every plan: a bee hotel on a post facing south, 1 m² of bare sand for ground-nesting
bees, a bird bath in the open that can be seen from the house, two nest boxes, and the
feeder where it is, in the old apple tree. Plan A also gets clover and self-heal in the
lawn by the fruit trees.

## Check with the municipality first

Not checked yet:

- garden fires: what is allowed, and the distances to buildings, trees and hedges
- how far the fire must be: the usual advice is 10 m from buildings and 15 m from conifers, less
  from buildings for a fire bowl under 80 cm; in B and B+ it is 8.2 m and 8.0 m
- a deck more than 30 cm high must be 2.5 m from the boundary (the decks in A and C's
  gravel lounge are closer, so A's deck has to stay low)
- the pergola: whether it counts as a building, and its distance to the boundary (3.4 m
  in plan B+; the deck in B is 2.58 m away)

## Open points

- [ ] Tape the long bed itself
- [ ] Distance from the conifer trunks to the boundary
- [ ] Depth of the bark bed at the west gable
- [ ] Rootstock of the cherries (decides how big they get)
- [ ] Plant lists
- [ ] Prices
- [ ] Illustrations of plans A and C
- [ ] A booklet that puts it all together

## Drawing them again

```bash
python3 tools/build_home.py --force     # only if the garden data changed
python3 garden-2027/tools/plans.py      # the five SVGs, with areas and checks
node garden-2027/tools/shot.js          # PNGs and the A3 PDF
python3 garden-2027/tools/illustrate.py --plan b-plus b   # isometric, garden and west lawn
```

- `plans.py` reads what stands in the garden today from `data/home.json`. The designs
  themselves are in the script (`D`). It prints the areas and must end each plan with
  `PROBLEMS: none`: it checks the distances from the fire and the deck, trees in the way and
  beds that overlap. Add a name (`today`, `a`, `b`, `b-plus`, `c`) to draw one.
- `sun.py` and `west.py` print the hours of sun. `GARDEN_LAT` and `GARDEN_LON` set an
  exact place; the default is only the region.
- `shot.js` runs from WSL and drives headless Microsoft Edge on Windows. It needs
  `playwright-core`, by default from `~/Repositories/daily-log/node_modules`; point
  `PLAYWRIGHT_CORE` at another copy if that one is missing.

## Photos

Taken in winter 2026 unless the name says summer or spring. Resized, and all metadata removed.

### Vegetable beds

| | |
|---|---|
| ![The bed group: herbs, two covered strawberry beds, long bed, berry box](photos/vegetable-beds-winter.webp)<br>The bed group: herbs, two covered strawberry beds, long bed, berry box | ![The same beds in summer, with the hazel on the left](photos/beds-overview-summer.webp)<br>The same beds in summer, with the hazel on the left |
| ![Long bed: lettuce, carrots, tomatoes](photos/long-bed-summer.webp)<br>Long bed: lettuce, carrots, tomatoes | ![Berry box behind the long bed](photos/long-bed-and-berry-box-summer.webp)<br>Berry box behind the long bed |
| ![Strawberry bed](photos/strawberry-bed-summer.webp)<br>Strawberry bed | ![Herb bed: thyme, onions, parsley](photos/herb-bed-summer.webp)<br>Herb bed: thyme, onions, parsley |
| ![Strawberry covers along the east fence](photos/strawberry-covers-winter.webp)<br>Strawberry covers along the east fence |  |

### East side

| | |
|---|---|
| ![Yard and east fence](photos/yard-and-east-fence.webp)<br>Yard and east fence | ![Corkscrew hazel and the beds](photos/corkscrew-hazel-and-beds.webp)<br>Corkscrew hazel and the beds |
| ![Corkscrew hazel with catkins](photos/corkscrew-hazel-winter.webp)<br>Corkscrew hazel with catkins | ![Old apple tree with the feeder](photos/old-apple-tree-and-beds.webp)<br>Old apple tree with the feeder |
| ![South-east corner: fence, slate, shed wall](photos/old-apple-tree-south-east-corner.webp)<br>South-east corner: fence, slate, shed wall | ![Slate bed along the shed wall](photos/shed-wall-slate-bed.webp)<br>Slate bed along the shed wall |
| ![Shed wall, conifers, compost bin](photos/conifers-and-shed-wall.webp)<br>Shed wall, conifers, compost bin | ![Compost bin in the shrub border](photos/compost-bin-in-shrub-border.webp)<br>Compost bin in the shrub border |
| ![East lawn towards the garage](photos/lawn-towards-garage.webp)<br>East lawn towards the garage |  |

### South and west

| | |
|---|---|
| ![House and patio from the south, spring](photos/house-from-south-spring.webp)<br>House and patio from the south, spring | ![South lawn, summer](photos/lawn-from-south-east-summer.webp)<br>South lawn, summer |
| ![Patio and the two box shrubs](photos/patio-and-box-shrubs.webp)<br>Patio and the two box shrubs | ![The five young fruit trees](photos/young-trees-from-patio.webp)<br>The five young fruit trees |
| ![Young trees towards the house](photos/young-trees-and-house.webp)<br>Young trees towards the house | ![Cherry `tree-3` in its bark ring](photos/cherry-tree-3.webp)<br>Cherry `tree-3` in its bark ring |
| ![West border and young trees](photos/west-border-and-young-trees.webp)<br>West border and young trees | ![Strip beside the west gable, looking south](photos/west-strip-from-corner.webp)<br>Strip beside the west gable, looking south |
| ![The same strip, looking north](photos/west-strip-towards-driveway.webp)<br>The same strip, looking north | ![Bark bed with rusty steel edging](photos/bark-bed-steel-edging.webp)<br>Bark bed with rusty steel edging |
| ![North end of the bark bed](photos/bark-bed-north-end.webp)<br>North end of the bark bed | ![Weeping tree in the north-west slate bed](photos/weeping-tree-and-slate-bed.webp)<br>Weeping tree in the north-west slate bed |
