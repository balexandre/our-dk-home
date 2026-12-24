"""Build data/home.json: the house from the sale plan, the rest from Home Assistant.

House: reference/salgsplan.png, the estate agent's drawing with written interior
room sizes (metres) and 2.30 m ceilings. The written sizes add up exactly:
  front row   3.12 + 0.10 + 1.42 + 0.10 + 1.80 = 6.54
  garden row  3.24 + 0.10 + 3.21               = 6.55
  every room on the right-hand side reaches 7.45 m from the front wall
so rooms and walls are placed from those numbers (source "plan"). Doors, windows
and built-in furniture that have no written size are scaled off the drawing at
about 71 px/m (source "drawing"), checked against the tracing in the
hr-ventilation-plan repo, which agrees to within a few centimetres.

Garage, office, garden wall, driveway, yard and plot still come from the Home
Assistant plans (tools/import_ha.py), as do the loose furniture positions.

Frame, in metres: u along the house from the outer west corner of the entrance
wall towards the south-east, v from that wall towards the garden, z up.
The script works in interior coordinates (i, j) measured from the inner faces of
the west and front walls, and adds EXT to get (u, v).

Run with --force to overwrite data/home.json.
"""
import json, math, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import import_ha as ha  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The one unknown that moves everything: outer wall thickness. Clues so far:
#   0.28  if the house is 16.34 m long (HA plan notes)
#   0.35  typical Danish cavity wall of the period
#   0.43  if the BBR area of 159 m² (measured to the outside) is exact  <- used
# 0.43 m makes the gross area 158.9 m², matching BBR. A tape measure at a window reveal
# confirms it (CAPTURE.md, step 1).
EXT = 0.43
INT = 0.10
CEILING = 2.30          # written on the plan (Kitchen, Living)
EAVE = 2.50             # top of the outer walls, under the roof edge (estimate)

# Loose furniture (beds, sofas, tables...) is left out until the LiDAR scans replace the
# guesses from Home Assistant and photos. Built-in fixtures from the sale plan stay.
LOOSE_FURNITURE = False


def P(i, j):
    return [round(EXT + i, 3), round(EXT + j, 3)]


def poly(*pts):
    return [P(i, j) for i, j in pts]


def rect(i0, j0, i1, j1):
    return poly((i0, j0), (i1, j0), (i1, j1), (i0, j1))


# ------------------------------------------------------------------ rooms (interior coordinates)
W = 15.78   # inside length: 3.12+1.42+1.80+5.29+3.75 plus four 0.10 walls
D = 7.45    # inside depth of the main wing
ROOMS = [
    # id, Danish name, English, type, floor, polygon
    ('catarina', "Catarina's room", None, 'bedroom', 'wood',
     poly((0, 0), (3.12, 0), (3.12, 3.40), (1.65, 3.40), (1.65, 4.05), (0, 4.05))),
    ('wc', 'WC', None, 'bathroom', 'tiles',
     poly((3.22, 0), (4.64, 0), (4.64, 1.90), (4.25, 1.90), (4.25, 2.80), (3.22, 2.80))),
    ('entrance', 'Entrance', None, 'hall', 'stone',      # with the coat niche, open towards it
     poly((4.74, 0), (6.54, 0), (6.54, 3.50), (4.74, 3.50), (4.74, 3.40), (4.35, 3.40), (4.35, 2.00), (4.74, 2.00))),
    ('hallway', 'Hallway', None, 'hall', 'wood',
     poly((1.75, 3.50), (3.22, 3.50), (3.22, 2.90), (4.25, 2.90), (4.25, 3.50),
          (6.54, 3.50), (6.54, 4.70), (1.75, 4.70))),
    ('andre', "André's room", None, 'bedroom', 'wood',
     poly((0, 4.15), (1.65, 4.15), (1.65, 4.80), (3.24, 4.80), (3.24, D), (0, D))),
    ('tiago', "Tiago's room", None, 'bedroom', 'wood', rect(3.34, 4.80, 6.54, D)),
    ('kitchen', 'Kitchen', None, 'kitchen', 'tiles', rect(6.64, 0, 11.93, 2.52)),
    ('living', 'Living room', None, 'living', 'wood', rect(6.64, 2.62, 11.93, 2.62 + 8.19)),
    ('utility', 'Utility room', None, 'utility', 'tiles', rect(12.03, 0, W, 2.30)),
    ('bathroom', 'Bathroom', None, 'bathroom', 'tiles',
     poly((12.03, 2.40), (W, 2.40), (W, 4.10), (12.78, 4.10), (12.78, 3.45), (12.03, 3.45))),
    ('bedroom', 'Main bedroom', None, 'bedroom', 'wood', rect(12.03, 4.20, W, D)),
]
STUE_END = 2.62 + 8.19   # 10.81: inner face of the garden wall of the living room

# Outer walls, as centre lines (interior coords; the wall is EXT thick)
h = EXT / 2
OUTLINE = [(-h, -h), (W + h, -h), (W + h, D + h), (11.93 + h, D + h), (11.93 + h, STUE_END + h),
           (6.64 - h, STUE_END + h), (6.64 - h, D + h), (-h, D + h)]

# Inner walls, centre lines, INT thick
INNER = [
    ((3.17, 0), (3.17, 3.45)),      # Catarina | WC
    ((4.69, 0), (4.69, 1.95)),      # WC | Entrance; stops at the coat niche, which is open to the entrance
    ((3.17, 2.85), (4.30, 2.85)),   # WC | cupboard below it
    ((4.30, 1.95), (4.30, 3.45)),   # back of the coat niche: WC notch, then the hallway cupboard
    ((4.30, 1.95), (4.69, 1.95)),
    ((1.70, 3.45), (3.17, 3.45)),   # Catarina | Hallway
    ((1.70, 3.45), (1.70, 4.75)),   # Hallway, west end
    ((0, 4.10), (1.70, 4.10)),      # Catarina | André (wardrobes back to back)
    ((1.70, 4.75), (6.59, 4.75)),   # Hallway | André, Tiago
    ((3.29, 4.75), (3.29, D)),      # André | Tiago
    ((6.59, 0), (6.59, D)),         # Entrance, Hallway, Tiago | Kitchen, Living
    ((6.59, 2.57), (11.98, 2.57)),  # Kitchen | Living (open arch)
    ((11.98, 0), (11.98, D)),       # one straight line: Kitchen|Utility, Living|Bathroom, Living|Main bedroom
    ((11.98, 2.35), (W, 2.35)),     # Utility | Bathroom
    ((11.98, 4.15), (W, 4.15)),     # Bathroom | Main bedroom, closed all the way: the cupboard at 12.03–12.78 is inside the bathroom
]
# Added later; built after all the other walls so the existing wall ids keep their numbers
INNER_LATE = [
    ((4.30, 3.45), (4.69, 3.45)),   # coat niche | Hallway
]

# ------------------------------------------------------------------ openings
# kind, wall line, from, to (along the wall), sill, head, extra
# hinge: which end ('a' = lower coordinate) carries the hinges; side: +1 swings towards
# +j on a wall along i, towards -i on a wall along j (the left of a -> b)
def along_i(j, i0, i1):
    return P(i0, j), P(i1, j)


def along_j(i, j0, j1):
    return P(i, j0), P(i, j1)


FRONT, EAST, BACK, EXT_E, EXT_S = -h, W + h, D + h, 11.93 + h, STUE_END + h
OPENINGS = [
    # front wall
    ('window', along_i(FRONT, 0.78, 2.13), 0.85, 2.10, {'room': 'catarina'}),
    ('window', along_i(FRONT, 3.73, 4.26), 1.20, 2.10, {'room': 'wc'}),
    ('window', along_i(FRONT, 4.80, 5.08), 0.30, 2.10, {'room': 'entrance', 'note': 'side light'}),
    ('front-door', along_i(FRONT, 5.18, 6.03), 0, 2.05, {'hinge': 'a', 'side': 1}),
    ('window', along_i(FRONT, 6.10, 6.43), 0.30, 2.10, {'room': 'entrance', 'note': 'side light'}),
    ('window', along_i(FRONT, 7.58, 8.83), 1.00, 2.10, {'room': 'kitchen'}),
    ('window', along_i(FRONT, 10.15, 11.47), 1.00, 2.10, {'room': 'kitchen'}),
    ('door', along_i(FRONT, 12.76, 13.61), 0, 2.05, {'hinge': 'a', 'side': 1, 'note': 'utility room, outside door'}),
    # east gable
    ('window', along_j(EAST, 0.42, 1.76), 0.90, 2.10, {'room': 'utility'}),
    ('window', along_j(EAST, 2.53, 3.94), 0.90, 2.10, {'room': 'bathroom'}),
    ('window', along_j(EAST, 5.21, 6.55), 0.90, 2.10, {'room': 'bedroom'}),
    # garden side of the main wing
    ('window', along_i(BACK, 0.92, 2.06), 0.85, 2.10, {'room': 'andre'}),
    ('window', along_i(BACK, 4.04, 5.04), 0.85, 2.10, {'room': 'tiago'}),
    # living room extension
    # Two glass doors, both opening out onto the covered terrace; the leaf nearest the main wing folds back
    # against its garden wall. The sale plan drew a door and a window here. Width estimated from photos.
    ('door', along_j(EXT_E, 7.93, 9.75), 0, 2.05, {'hinge': 'a', 'side': -1, 'leaves': 2, 'glazed': True,
                                                   'note': 'double glass door to the covered terrace', 'source': 'photo'}),
    None,   # was the window next to that door; the gap keeps the later opening ids where they were
    ('window', along_i(EXT_S, 7.52, 10.99), 0.25, 2.20, {'room': 'living', 'note': 'glass front to the garden'}),
    # inside
    ('door', along_j(4.69, 0.30, 1.00), 0, 2.00, {'hinge': 'b', 'side': 1, 'note': 'WC'}),
    ('door', along_i(3.45, 2.13, 2.90), 0, 2.00, {'hinge': 'b', 'side': -1, 'note': 'Catarina'}),
    ('door', along_i(4.75, 2.27, 3.02), 0, 2.00, {'hinge': 'b', 'side': 1, 'note': 'André'}),
    ('door', along_i(4.75, 3.58, 4.33), 0, 2.00, {'hinge': 'a', 'side': 1, 'note': 'Tiago'}),
    ('door', along_j(6.59, 3.17, 3.95), 0, 2.00, {'hinge': 'b', 'side': -1, 'note': 'hallway to living room, glazed'}),
    # taped 2026-12-20: 1.03 m wide, 1.95 m to the crown of the round arch, ceiling 2.30 (photos/living/arch-to-kitchen.webp)
    ('arch', along_i(2.57, 8.585 - 0.515, 8.585 + 0.515), 0, 1.95, {'arch': True, 'surround': True, 'source': 'tape',
                                                                  'note': 'open round brick arch, no door; white-painted bricks set on end round it'}),
    ('door', along_j(11.98, 1.45, 2.15), 0, 2.00, {'hinge': 'b', 'side': -1, 'note': 'kitchen to utility room'}),
    ('door', along_j(11.98, 4.30, 5.08), 0, 2.00, {'hinge': 'a', 'side': -1, 'note': 'living room to main bedroom'}),
    ('door', along_i(4.15, 12.92, 13.65), 0, 2.00, {'hinge': 'a', 'side': -1, 'note': 'main bedroom to bathroom'}),
]

# ------------------------------------------------------------------ built-in furniture (drawing)
# id, name, room, kind, (i0, j0, i1, j1), height, z
BUILT_IN = [
    ('kitchen-run-front', 'Counter', 'kitchen', 'counter', (7.24, 0, 10.02, 0.60), 0.90, 0),
    ('kitchen-run-side', 'Counter', 'kitchen', 'counter', (6.64, 0, 7.24, 2.52), 0.90, 0),  # dishwasher, oven
    ('kitchen-sink', 'Sink', 'kitchen', 'sink', (7.93, 0.08, 8.56, 0.52), 0.02, 0.90),
    ('hob', 'Hob', 'kitchen', 'hob', (8.90, 0.05, 9.52, 0.55), 0.02, 0.90),
    ('bryggers-tall', 'Tall cupboards', 'utility', 'storage', (12.03, 0, 12.48, 1.13), 2.10, 0),
    ('washer', 'Washing machine', 'utility', 'appliance', (15.18, 0.05, W, 0.62), 0.85, 0),
    ('utility-sink', 'Sink', 'utility', 'counter', (15.18, 0.65, W, 1.30), 0.90, 0),
    ('dryer', 'Dryer', 'utility', 'appliance', (15.18, 1.70, W, 2.30), 0.85, 0),
    ('loft-hatch', 'Loft hatch 65 × 117', 'utility', 'hatch', (12.95, 1.60, 14.12, 2.25), 0.01, CEILING - 0.01),
    ('wc-basin', 'Basin', 'wc', 'sink', (3.22, 0.30, 3.62, 0.75), 0.85, 0),
    ('wc-toilet', 'Toilet', 'wc', 'toilet', (3.22, 1.10, 3.87, 1.48), 0.40, 0),
    # built into the hallway wall, floor to ceiling, flush with the wall face: two tall doors, two small ones above
    ('gang-cupboard-1', 'Cupboard', 'hallway', 'storage', (3.22, 2.90, 4.25, 3.50), CEILING, 0),
    # coat niche: open below for jackets and shoes, cupboards above (height from a photo)
    ('gang-cupboard-2', 'Cupboards over the coat niche', 'entrance', 'storage', (4.35, 2.00, 4.74, 3.40), 0.45, 1.85),
    ('wardrobe-catarina', 'Wardrobe', 'catarina', 'storage', (0, 3.45, 1.62, 4.05), 2.10, 0),
    ('wardrobe-andre', 'Wardrobe', 'andre', 'storage', (0, 4.15, 1.62, 4.75), 2.10, 0),
    ('wardrobe-tiago', 'Wardrobe', 'tiago', 'storage', (3.34, 6.25, 3.90, D), 2.10, 0),
    ('wardrobe-main', 'Wardrobe', 'bedroom', 'storage', (12.03, 5.25, 12.63, D), 2.10, 0),
    ('bad-cupboard', 'Cupboard', 'bathroom', 'storage', (12.03, 3.45, 12.78, 4.10), CEILING, 0),
    ('bad-basin', 'Basin', 'bathroom', 'sink', (13.61, 2.40, 14.21, 2.85), 0.85, 0),
    ('bad-toilet', 'Toilet', 'bathroom', 'toilet', (14.38, 2.40, 14.76, 3.05), 0.40, 0),
    ('bathtub', 'Bathtub', 'bathroom', 'bath', (15.08, 2.45, W, 4.08), 0.55, 0),
    ('stove', 'Wood stove (unused)', 'living', 'stove', (6.64, 9.10, 7.24, 10.20), 1.20, 0),
]

# Cupboard fronts with visible doors (photos): the face they are on (+u, -u, +v, -v), the number of
# door leaves side by side, and the height where the top row of doors starts, if there are two rows.
# A single door also says which end of the front carries its hinges ('lo' or 'hi' along u or v).
DOORS = {
    'gang-cupboard-1': {'face': '+v', 'leaves': 2, 'split': 1.85},
    'gang-cupboard-2': {'face': '+u', 'leaves': 2},
    'bad-cupboard': {'face': '+u', 'leaves': 1, 'split': 1.85, 'hinge': 'hi'},   # hinged on the bedroom wall side
}

# Loose furniture seen in photos (position estimated, size from the product)
PHOTO = [
    dict(id='kallax', name='KALLAX 2×2', room='living', kind='storage', i=7.49, j=2.82, w=0.77, d=0.39, h=0.77,
         note='IKEA KALLAX 77×39×77 cm; left of the arch (photos/living/arch-to-kitchen.webp)'),
    dict(id='wing-chair', name='Wing chair', room='living', kind='chair', i=11.05, j=3.30, w=0.82, d=0.96, h=1.01,
         rot=-30, note='grey wing chair, looks like IKEA STRANDMON 82×96×101 cm'),
]

# Plot boundary, as drawn by hand in red on a screenshot of the plan (reference/plot-sketch.png):
# 15.65 px per metre, the house's outer north-west corner at (193, 192). Squiggles marked the side
# to cut away. West: a straight line at x 123. South: flat, then curving up to the east.
# East: just past the office, leaving room for bicycles.
SKETCH = dict(scale=15.65, origin=(193, 192), west_x=123, north_y=78, east_x=717,
              east=[(717, 315), (710, 330), (706, 345), (701, 360), (692, 375), (679, 390), (670, 401)],
              south=[(645, 425), (620, 445), (595, 459), (570, 468), (545, 479), (520, 489), (495, 495),
                     (470, 499), (445, 500), (395, 500), (345, 505), (295, 511), (245, 513), (195, 516),
                     (123, 516)])


# Plot boundary from a Bing aerial photo (screenshot 685 x 604 px, 2026-12-20; not in the repo, it shows the street name
# and house number). Fitted to the model on five roof-eave corners (main roof's three outer corners, garage roof's west
# end): every corner within 3 px (~0.25 m). The fit is affine, not a plain scale: the photo comes out at 12.2 px/m along
# the house and 10.7 px/m across it. AERIAL['m'] maps model (u, v) -> photo (x, y) = (a u + b v + c, d u + e v + f).
# 'line' is the outer edge of the hedges, traced on the photo from the east fence's south end, west along the hedge by
# the neighbour's garage, round the curve and north along the street hedge. Same line as the one drawn by hand on a
# Google aerial. The east fence itself stays where the tape put it (bike shelter + 1 m stones).
AERIAL = dict(m=((10.0049, -6.5092, 270.0315), (6.8946, 8.4932, 191.9668)),
              line=[(464.7, 523), (378, 516), (290, 514), (212.4, 511.4), (188.4, 505.9), (155.7, 500.4), (133.8, 483),
                    (116.4, 461), (98.9, 430.6), (101, 370), (109.2, 309.2), (115.7, 285.6), (128.5, 255.6),
                    (154.3, 221.2), (184.3, 171.9)])


# The south hedge, as the user traced it by hand on paper held over the 2D plan (2026-12-20). Converted to metres on
# the house walls in the photo of the tracing (16.5-16.8 px/m). From the east fence's south end round the south-west
# curve to about level with the house; north of that the aerial line above agrees with it within half a metre.
# The hedge sits 1-3 m further north than the aerial trace there, which ran along the outer edge of overhanging trees.
HAND_SOUTH = [(30.28, 14.23), (26.88, 15.67), (23.64, 17.92), (20.1, 19.88), (17.74, 20.78), (14.5, 22.59), (11.26, 25.44),
              (8.6, 26.5), (5.65, 27.4), (3.29, 27.64), (0.64, 26.65), (-2.01, 24.39), (-4.08, 21.08), (-5.55, 18.08),
              (-6.14, 14.77), (-6.44, 10.25)]

def aerial(x, y):
    (a, b, c), (d, e, f) = AERIAL['m']
    det = a * e - b * d
    return [round((e * (x - c) - b * (y - f)) / det, 2), round((-d * (x - c) + a * (y - f)) / det, 2)]


def chaikin(pts, n=2):
    """Round off a traced polyline, keeping its two ends."""
    for _ in range(n):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out += [[round(.75 * p[0] + .25 * q[0], 2), round(.75 * p[1] + .25 * q[1], 2)],
                    [round(.25 * p[0] + .75 * q[0], 2), round(.25 * p[1] + .75 * q[1], 2)]]
        pts = out[:1] + out[2:-1] + [pts[-1]]
    return pts


def sketch(x, y):
    sc, (ox, oy) = SKETCH['scale'], SKETCH['origin']
    return [round((x - ox) / sc, 2), round((y - oy) / sc, 2)]


# Gross floor area the way BBR counts it: outer faces of the outside walls, all walls included.
# Main wing plus the living room's extension towards the garden. With EXT = 0.43 this gives 158.9 m²,
# which matches BBR's 159; the tape measurement at a window reveal will settle it.
GROSS = (W + 2 * EXT) * (D + 2 * EXT) + (11.93 - 6.64 + 2 * EXT) * (STUE_END - D)


# HA furniture, moved with its room: HA room box -> new room box
HA_ROOM = {'catarina': ('catarina', (0, 0, 200, 265)), 'andre': ('andre', (0, 265, 205, 470)),
           'tiago': ('tiago', (205, 300, 405, 470)), 'main': ('bedroom', (740, 270, 985, 470)),
           'living': ('living', (405, 170, 740, 690)), 'office': ('office', (1605, -428, 1833, -120))}
HA_NAMES = {}   # HA furniture names are already English
HA_SKIP = {'bath', 'counter-back', 'counter-side'}   # the sale plan has these


# ------------------------------------------------------------------ appearance (photos/exterior/*)
# What each part looks like, for anything that renders the model (the viewer, the Front dashboard's 3D card, future
# renders). Colours are sRGB hex picked from the photos; sizes in metres. `applies` says which part of home.json
# it is for. Everything here is an estimate from photos (source "photo") unless it says otherwise.
APPEARANCE = {
    'brick': {'applies': "walls of kind 'exterior', 'garage' and 'garden' (outside face, up to the dark band)",
              'look': 'light grey-white brick, stretcher bond, slightly darker mortar', 'color': '#e4e2dc',
              'mortar': '#b9b6ae', 'course': 0.07, 'brickLength': 0.25,
              'photos': ['covered-terrace.webp', 'garden-gate.webp']},
    'band': {'applies': 'a horizontal band on the outer walls of the house, from 2.35 m up to the eave',
             'look': 'dark grey painted boards, the top of the wall under the roof edge', 'color': '#2b2d31', 'z0': 2.35},
    'gable': {'applies': "the triangle under every roof end marked 'gable' (east and west of the main wing, south of the "
                         "living room up to the part's openFrom): never brick",
              'look': 'white vertical wooden boards (board-on-board cladding), weathered, dark shadow lines at the joints',
              'color': '#d9dcdd', 'joint': '#7d8286', 'boardWidth': 0.12,
              'photos': ['east-gable.webp', 'west-gable.webp', 'covered-terrace.webp']},
    'roof': {'applies': 'site.roof.parts that are not flat',
             'look': 'dark grey tile-profile roofing sheets (fibre-cement), a little moss, black fascia boards on the edges',
             'color': '#3d4044', 'fascia': '#26282c'},
    'soffit': {'applies': 'underside of the roof overhangs',
               'look': 'white painted boards (a renovation may turn them black later)', 'color': '#ece9e2'},
    'terraceCeiling': {'applies': "site.roof.parts[].soffit (the covered terrace)",
                       'look': 'white painted panels following the roof slope, one round flush ceiling light',
                       'color': '#f1efea', 'photos': ['covered-terrace.webp']},
    'posts': {'applies': 'site.roof.posts',
              'look': 'square timber posts, about 0.12 m; the terrace post is weathered grey-brown, the bike shelter '
                      'posts are pale pressure-treated pine', 'color': '#7a6a58', 'bikeShelter': '#c9b58a',
              'photos': ['covered-terrace.webp', 'bike-shelter.webp']},
    'windows': {'applies': "openings of kind 'window' and glazed doors",
                'look': 'dark grey-green (anthracite) frames on every window and door of the house, all round, the '
                        'double glass door to the covered terrace included (photo of the terrace door, not in the repo); '
                        "the office's yard door is the one white frame, round frosted glass",
                'frame': '#323c3a', 'officeDoorFrame': '#e9e9e6', 'glass': '#10151c'},
    'garageDoor': {'applies': "openings of kind 'garage-door'",
                   'look': 'white sectional door with horizontal ribs, some green weathering at the bottom',
                   'color': '#e6e8ea', 'photos': ['garage-door.webp']},
    'gardenGate': {'applies': 'openings with arch: true (the wall between the house and the garage)',
                   'look': 'half-round arch with a ring of bricks set on end round it; black wrought-iron gate: frame '
                           'following the arch, upright bars, a band of C-scrolls under the arch, hearts made of '
                           'S-scrolls in the lower panel; light grey metal coping on top of the wall',
                   'color': '#15171a', 'coping': '#c9ccd0', 'archRing': 0.11,
                   'photos': ['garden-gate.webp']},
    'downpipes': {'look': 'white round downpipes at the corners, dark grey gutters', 'color': '#eeeeee'},
    'wallLamps': {'look': 'black half-dome wall lights by the doors and on the terrace', 'color': '#1c1d20'},
    'hedge': {'applies': "site.fences of kind 'hedge' without a style (north side: driveway and bike shelter)",
              'look': 'dense evergreen hedge, clipped flat on top and sides, about 2 m', 'color': '#2c4a24',
              'photos': ['front-driveway.webp', 'garage-door.webp', 'bike-shelter.webp']},
    'gardenHedge': {'applies': "site.fences of kind 'hedge' with style 'informal' (round the garden)",
                    'look': 'loose border of mixed shrubs, 1.5 to 2.5 m, uneven top, gaps, on a dark bark-mulch bed; '
                            'thinner than the clipped driveway hedge',
                    'color': '#3d5a2e', 'mulch': '#4a3426',
                    'photos': ['garden-border-south.webp', 'garden-border-west.webp', 'garden-border-east.webp']},
    'barkBed': {'applies': "site.areas of kind 'bark' (one continuous bed along the garden boundary)",
                'look': 'dark brown bark chips and leaves, a thin edge of rusty steel towards the lawn', 'color': '#4a3426',
                'edging': '#7a4630', 'photos': ['../../garden-2027/photos/bark-bed-steel-edging.webp']},
    'shedWall': {'applies': "site.fences of kind 'wall' (the neighbour's shed on the south-east boundary)",
                 'look': 'vertical dark red-brown boards under a flat roof edge', 'color': '#4b2f2a',
                 'photos': ['../../garden-2027/photos/conifers-and-shed-wall.webp']},
    'conifers': {'applies': "site.plants with species 'conifer'", 'look': 'three tall dense evergreens, 8 to 10 m, dark green',
                 'color': '#2f4a30', 'photos': ['../../garden-2027/photos/conifers-and-shed-wall.webp']},
    'fence': {'applies': "site.fences of kind 'fence'",
              'look': 'wooden panel fence, horizontal boards with a diagonal lattice on top, green-grey stain',
              'color': '#6f7356', 'photos': ['bike-shelter.webp']},
    'bikeShelterRoof': {'applies': 'site.roof.leanTos', 'look': 'clear blue-tinted corrugated polycarbonate',
                        'color': '#8fb6dd', 'opacity': 0.45, 'photos': ['bike-shelter.webp']},
    'paving': {'applies': "site.areas of kind 'paving' and 'deck' (the covered terrace is paved too, one step up)",
               'look': 'grey concrete pavers, some moss in the joints', 'color': '#8d8b86'},
    'gravel': {'applies': "site.areas of kind 'gravel' (the 1 m strip inside the east fence, the bed along the shed wall, the bed at the "
                          "north end of the west strip)",
               'look': 'dark grey slate chips with fallen leaves, edged towards the lawn by a row of grey kerb blocks; '
                       'round box shrubs and a few pots on stands in it', 'color': '#4a4b4e', 'kerb': '#a9a69f',
               'photos': ['yard-east.webp', 'stone-strip-north.webp', 'stone-strip-south.webp', 'stone-strip-corner.webp']},
    'planters': {'applies': 'site.planters',
                 'look': "raised beds of pressure-treated pine boards (material 'wood'); 'cloche' covers are clear "
                         "plastic over low black hoops; 'hoops' are tall white PVC arches; a black pallet-collar berry box; a black plastic "
                         "compost bin (kind 'compost'); a low planter of "
                         "split-face concrete blocks against the garage", 'wood': '#a5774a', 'stone': '#d6d2c8',
                 'cover': '#e9ecef', 'photos': ['garden-beds.webp', 'yard-east.webp']},
    'lawn': {'applies': 'the rest of the plot', 'color': '#5f7a45'},
    'interior': {'applies': "walls of kind 'interior' and the inside faces", 'look': 'white painted plaster',
                 'color': '#f1eee8', 'floors': {'wood': '#b48d62', 'tiles': '#c9cdcb', 'stone': '#a39f97',
                                                'concrete': '#9a9a98'}},
    'notModelled': ['two tall columnar conifers either side of the driveway at the street',
                    'low stone-block kerb walls at the street', 'the planting bed with shrubs along the entrance wall',
                    'a low white garden fence that keeps the dog in (left out on purpose)'],
}

def bbox(pts):
    us, vs = [p[0] for p in pts], [p[1] for p in pts]
    return min(us), min(vs), max(us), max(vs)


def boundary(line, s):
    """Point at distance s along the garden boundary from the fence corner, and the direction in which beds are offset.

    That direction is square to the boundary only where the boundary runs along u or v. Where it slants, as in the
    south-east, a bed offset by w is shallower than w (about half). The garden-2027 plans were drawn and checked this
    way, so it stays until those depths are taped. None past the end."""
    for a, b in zip(line, line[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L:
            t, dx, dy = s / L, (b[0] - a[0]) / L, (b[1] - a[1]) / L
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, dy, dx
        s -= L


def inside(poly, u, v):
    hit = False
    for (a, b), (c, d) in zip([poly[-1]] + poly, poly):
        if (b > v) != (d > v) and u < (c - a) * (v - b) / (d - b) + a:
            hit = not hit
    return hit


def smooth(pts, n):
    """Catmull-Rom curve through pts, n steps between each two."""
    q, out = [pts[0], *pts, pts[-1]], []
    for i in range(1, len(q) - 2):
        for t in (k / n for k in range(n)):
            out.append([.5 * (2 * q[i][d] + (q[i + 1][d] - q[i - 1][d]) * t
                              + (2 * q[i - 1][d] - 5 * q[i][d] + 4 * q[i + 1][d] - q[i + 2][d]) * t * t
                              + (3 * q[i][d] - q[i - 1][d] - 3 * q[i + 1][d] + q[i + 2][d]) * t ** 3) for d in (0, 1)])
    return out + [list(pts[-1])]


SHED_WALL = (1.8, 9.7)      # the neighbour's brown shed wall: from, to, along the boundary from the fence corner (photos)
# Lawn edge of the bark bed, traced from the line the user drew on a print of the plan (2026-12-24, 30.2 px per metre)
BED_LINE = [(71, 62), (73, 150), (76, 230), (77, 290), (83, 350), (90, 400), (93, 450), (102, 500), (115, 550), (135, 600),
            (158, 650), (185, 700), (215, 748), (250, 780), (290, 796), (340, 801), (390, 799), (430, 790), (478, 776)]


def garden_edges(site, plot):
    """What lies along the garden boundary: shed wall, slate beds, the bark bed, and the strip with almost no sun."""
    line = plot[2:]                                         # fence corner -> south-west -> driveway
    r2 = lambda pts: [[round(u, 2), round(v, 2)] for u, v in pts]
    def at(s):
        q = boundary(line, s)
        if q is None or (q[1] < 1.5 and q[0] < -5):
            return None
        u, v, nu, nv = q
        if not inside(plot, u + nu * .3, v + nv * .3):
            nu, nv = -nu, -nv
        return u, v, nu, nv
    def width(u, s):                                        # of the bed where the user's line doesn't reach (south side)
        return 1.45 + .45 * min(1, max(0, (u - 2) / 8)) - .8 * max(0, 1 - (s - SHED_WALL[1] - .2) / 1.5)
    # the shrub border starts where the shed wall ends
    hedge = next(f for f in site['fences'] if f['id'] == 'hedge-garden')
    a, b = (list(boundary(line, s)[:2]) for s in SHED_WALL)
    assert SHED_WALL[1] < math.dist(line[0], line[1])       # the wall stands on the straight piece
    hedge['points'] = r2([b]) + hedge['points'][1:]
    site['fences'].append({'id': 'shed-wall', 'name': "Neighbour's shed wall", 'kind': 'wall', 'h': 2.2, 'source': 'photo',
                           'points': r2([a, b])})
    s_end = SHED_WALL[1] + .2
    # slate bed along the shed wall, 0.53 m deep: from the fence corner to just short of the wall's end
    (cu, cv), (eu, ev), (iu, iv) = line[0], boundary(line, s_end - .3)[:2], at(s_end - .3)[2:]
    du, dv = (eu - cu) / math.dist((cu, cv), (eu, ev)), (ev - cv) / math.dist((cu, cv), (eu, ev))
    depth = 1.1 * (iu * dv - iv * du)
    slate = [(cu, cv), (eu, ev), (eu + iu * 1.1, ev + iv * 1.1), (cu + dv * depth, cv - du * depth)]
    outer, inner, s = [], [], s_end
    edge = [[(x - 233) / 30.2, (y - 355) / 30.2 + 11.6] for x, y in BED_LINE]
    while (q := at(s)):
        u, v, nu, nv = q
        outer.append((u, v))
        if u > edge[-1][0] + .8:
            w = width(u, s)
            inner.append((u + nu * w, v + nv * w))
        s += .4
    site['areas'] += [
        {'id': 'bark-bed', 'name': 'Bark bed', 'kind': 'bark', 'source': 'sketch', 'edging': 'rusty steel',
         'lawnEdge': [[round(u, 3), round(v, 3)] for u, v in edge], 'polygon': r2(outer + smooth(edge, 4) + inner[::-1]),
         'note': 'lawnEdge is the hand-drawn line on the west and south-west; east of it the depth is read from photos'},
        {'id': 'slate-shed', 'name': 'Slate', 'kind': 'gravel', 'source': 'photo',
         'polygon': r2(slate)},
        {'id': 'slate-north-west', 'name': 'Slate', 'kind': 'gravel', 'source': 'photo',
         'polygon': [[-6.3, 0.1], [-1.25, 0.1], [-1.25, 1.45], [-6.3, 1.45]]},
    ]
    site['sun'] = [{'id': 'west-gable-strip', 'name': 'Strip beside the west gable', 'maxSunHours': 1, 'season': 'summer',
                    'polygon': [[-6.0, 0.0], [-1.2, 0.0], [-1.2, 9.2], [-6.0, 9.2]], 'source': 'observed',
                    'note': 'hedge to path; at most about 1 h of direct sun a day, damp in winter'}]


def build():
    home = ha.build()                       # site, garage, office, garden wall, furniture hints
    S = ha.S
    east = round(EXT * 2 + W, 3)            # outer east face of the house
    # Garage + office along the yard (taped 2026-12-20), from the arch wall's yard face eastwards on the outside:
    # 1.55 wall, 1.20 window, 1.80 wall, 1.20 window, 1.80 wall, 0.96 office door, 1.30 wall = 9.81 m (the HA plan
    # had about 14.1 m). The office is 3.00 m wide inside. Wall lines are centre lines, walls 0.25 m (garage) / INT.
    # The arch wall carries the house's east wall on past its corner, flush with it (photos/exterior/east-gable.webp):
    # its yard face is the house's east face, so it stands 0.125 m inside that line, not centred on it.
    GW = round(east - 0.125, 3)                                # centre line of the arch wall
    A0 = east                                                  # yard face of the arch wall, start of the tape
    UE = round(A0 + 9.81 - 0.125, 3)                           # centre of the office's east end wall
    UI = round(UE - 0.125 - 3.00 - INT / 2, 3)                 # centre of the garage | office wall
    shift = lambda x: UE if x == 1833 else UI if x == 1605 else round(east + (x - 985) / S, 3)   # HA garage x -> u
    # The garage's south face (towards the house) is 1.52 m from the house's north wall, not the HA plan's 1.99 m:
    # the garden gate (1.01 m, taped) sits 0.24 m from the house wall and 0.47 m from the garage door (taped); from
    # the yard there is about 0.27 m of wall between the gate and the garage (photos/exterior/garden-gate*.webp).
    GATE_V = (-0.24 - 1.01, -0.24)                 # gate jambs, taped
    GS = round(GATE_V[0] - 0.27, 3)                # garage south face (photo)
    # Garage door (taped): 4.95 m wide, 2.15 m high, its south edge 0.47 m from the gate (1.72 m from the house wall);
    # 0.30 m of wall north of it.
    GD = (round(GATE_V[0] - 0.47 - 4.95, 3), round(GATE_V[0] - 0.47, 3))
    GN = round(GD[0] - 0.30, 3)                    # garage north face
    gy = lambda y: GS if y == -120 else GN if y == -428 else round(y / S, 3)   # HA -120 / -428: garage south / north

    rooms = [{'id': i, 'name': n, 'type': t, 'floor': f, 'polygon': p, 'source': 'plan'}
             for i, n, en, t, f, p in ROOMS]
    rooms += [
        {'id': 'garage', 'name': 'Garage', 'type': 'garage', 'floor': 'concrete',
         'polygon': [[shift(985), gy(-428)], [shift(1605), gy(-428)], [shift(1605), gy(-120)], [shift(985), gy(-120)]],
         'ceilingHeight': 2.15, 'source': 'tape'},
        {'id': 'office', 'name': 'Office', 'type': 'office', 'floor': 'concrete',
         'polygon': [[shift(1605), gy(-428)], [shift(1833), gy(-428)], [shift(1833), gy(-120)], [shift(1605), gy(-120)]],
         'ceilingHeight': 2.15, 'source': 'tape'},
    ]

    walls = []
    def wall(a, b, kind, t, height=None, source='plan'):
        walls.append({'id': f'w{len(walls) + 1}', 'kind': kind, 'a': a, 'b': b, 'thickness': t,
                      'height': height, 'source': source})
    for k in range(len(OUTLINE)):
        wall(P(*OUTLINE[k]), P(*OUTLINE[(k + 1) % len(OUTLINE)]), 'exterior', EXT, EAVE)
    for a, b in INNER:
        wall(P(*a), P(*b), 'interior', INT)
    g = [[shift(985), gy(-428)], [shift(1833), gy(-428)], [shift(1833), gy(-120)], [shift(985), gy(-120)]]
    for k in range(4):
        wall(g[k], g[(k + 1) % 4], 'garage', 0.25, 2.6, 'tape')   # brick to 2.15 m (ceiling), fascia to the roof edge
    # garage | office wall: from the yard wall's inside face 0.80 m of wall, then the 0.56 m door (taped)
    ODOOR = (round(gy(-120) - 0.125 - 0.50 - 0.80, 3), round(gy(-120) - 0.125 - 0.50, 3))   # 0.50 m of wall from the yard side, then 0.80 door (taped)
    # the first piece runs on over the door, so the door is an opening in it (wall above it); ids stay where they were
    wall([shift(1605), gy(-428)], [shift(1605), ODOOR[1]], 'interior', INT, 2.6, 'tape')
    wall([shift(1605), ODOOR[1]], [shift(1605), gy(-120)], 'interior', INT, 2.6, 'tape')
    # 2.15 m to the top of its metal coping (taped), a little below the garage's roof edge
    wall([GW, gy(-120)], [GW, 0], 'garden', 0.25, 2.15, 'tape')
    for a, b in INNER_LATE:
        wall(P(*a), P(*b), 'interior', INT)

    openings = []
    for n, o in enumerate(OPENINGS, 1):
        if o is None:
            continue
        kind, (a, b), sill, head, extra = o
        openings.append({'id': f'o{n}', 'kind': kind, 'a': a, 'b': b, 'sill': sill, 'head': head,
                         **extra, 'source': extra.get('source', 'drawing')})
    for n, (kind, (x0, y0, x1, y1), head, note) in enumerate([
            ('garage-door', (985, -350, 985, -200), 2.2, 'garage door, faces the driveway'),
            ('door', (985, -106.1, 985, -51.9), 2.1, 'metal gate in the arched garden wall, the only way into the garden'),
            ('door', (1692, -120, 1746, -120), 2.05, 'office door from the yard'),
            ('door', (1605, -212, 1605, -157), 2.0, 'garage to office')], len(OPENINGS) + 1):
        openings.append({'id': f'o{n}', 'kind': kind, 'a': [shift(x0), gy(y0)], 'b': [shift(x1), gy(y1)],
                         'sill': 0, 'head': head, 'note': note, 'source': 'ha'})
    # The brick wall between the house and the garage has a round-arched opening with a wrought-iron gate
    # (photos/exterior/garden-gate*.webp), taped: 1.01 m wide, 0.24 m from the house wall, 0.47 m from the garage
    # door, crown 0.24 m under the 2.15 m wall top. The arch is a half circle over the full width.
    gate = next(o for o in openings if o.get('note', '').startswith('metal gate'))
    gate.update(a=[GW, GATE_V[0]], b=[GW, GATE_V[1]], head=round(2.15 - 0.24, 2), arch=True,
                gate='wrought iron, scrolls and hearts', source='tape')
    gd = next(o for o in openings if o['kind'] == 'garage-door')
    gd.update(a=[shift(985), GD[0]], b=[shift(985), GD[1]], head=2.15, source='tape',
              note='garage door, white sectional, faces the driveway')
    for o in openings:
        if o.get('note') == 'office door from the yard':
            # both office doors run up to just under the 2.15 m ceiling (photo from inside the office, not in the repo);
            # the yard door is a white frame round one tall pane of frosted glass
            o.update(a=[round(A0 + 7.55, 3), gy(-120)], b=[round(A0 + 8.51, 3), gy(-120)], source='tape',
                     head=2.10, glazed=True, note='office door from the yard')
        elif o.get('note') == 'garage to office':
            o.update(a=[shift(1605), ODOOR[0]], b=[shift(1605), ODOOR[1]], source='tape', head=2.10)
    # Garage and office windows, placed and sized from photos (the wall lengths are still the HA estimate):
    # two on the wall facing the yard, one on the office's east end wall under the bike shelter
    for kind, (x0, y0, x1, y1), sill, head, room, note in [
            ('window', (1136, -120, 1238, -120), 1.40, 2.10, 'garage', 'faces the yard, two panes'),
            ('window', (1413, -120, 1516, -120), 1.40, 2.10, 'garage', 'faces the yard'),
            ('window', (1833, -283, 1833, -349), 1.40, 2.10, 'office', 'east end wall, under the bike shelter')]:
        openings.append({'id': f"o{int(openings[-1]['id'][1:]) + 1}", 'kind': kind, 'a': [shift(x0), gy(y0)],
                         'b': [shift(x1), gy(y1)], 'sill': sill, 'head': head, 'room': room, 'note': note,
                         'source': 'photo'})

    # windows taped 2026-12-20 (positions and widths; sill and head still from photos): two on the yard wall, and
    # on the office's east end wall 2.20 m of wall from the yard corner, then the 1.20 m window
    for o in openings:
        n = o.get('note')
        if n == 'faces the yard, two panes':
            o.update(a=[round(A0 + 1.55, 3), gy(-120)], b=[round(A0 + 2.75, 3), gy(-120)], source='tape')
        elif n == 'faces the yard':
            o.update(a=[round(A0 + 4.55, 3), gy(-120)], b=[round(A0 + 5.75, 3), gy(-120)], source='tape')
        elif n == 'east end wall, under the bike shelter':
            o.update(a=[shift(1833), round(gy(-120) + 0.125 - 2.20, 3)], b=[shift(1833), round(gy(-120) + 0.125 - 3.40, 3)],
                     source='tape')
    furniture = []
    for fid, name, room, kind, (i0, j0, i1, j1), hgt, z in BUILT_IN:
        (u0, v0), (u1, v1) = P(i0, j0), P(i1, j1)
        furniture.append({'id': fid, 'name': name, 'room': room, 'kind': kind, 'x': round((u0 + u1) / 2, 3),
                          'y': round((v0 + v1) / 2, 3), 'w': round(u1 - u0, 3), 'd': round(v1 - v0, 3),
                          'h': hgt, 'z': z, 'rot': 0, 'source': 'drawing'})
        if fid in DOORS:
            furniture[-1]['doors'] = DOORS[fid]
    new_box = {r['id']: bbox(r['polygon']) for r in rooms}
    for f in home['furniture'] if LOOSE_FURNITURE else []:
        if f['id'] in HA_SKIP or f['room'] not in HA_ROOM:
            continue
        room, (x0, y0, x1, y1) = HA_ROOM[f['room']]
        cx, cy = f['x'] * S, f['y'] * S                       # back to HA units
        fu, fv = (cx - x0) / (x1 - x0), (cy - y0) / (y1 - y0)
        b = new_box[room]
        f = {**f, 'room': room, 'name': HA_NAMES.get(f['name'], f['name']),
             'x': round(b[0] + fu * (b[2] - b[0]), 3), 'y': round(b[1] + fv * (b[3] - b[1]), 3)}
        if f['id'] == 'coffee-table':   # round in the photo
            f.update(shape='round', w=0.90, d=0.90, source='photo', note='round, white top, wooden legs (photo)')
        if f['id'] == 'tv':
            f.update(x=round(EXT + 6.64 + 0.03, 3), w=0.06, d=1.72, h=0.99,
                     note='LG OLED77: 1722 × 991 mm (spec); on the wall to Tiago, height from HA')
        furniture.append(f)
    furniture.append({'id': 'office-heat-pump', 'name': 'Heat pump outdoor unit', 'room': 'bike-shelter',
                      'kind': 'appliance', 'x': round(shift(1833) + 0.125 + 0.2, 2), 'y': round(gy(-120) - 0.9, 2),
                      'w': 0.3, 'd': 0.8, 'h': 0.55, 'z': 0.05, 'rot': 0, 'source': 'photo',
                      'note': "office's air-to-air heat pump, on the east end wall"})
    if LOOSE_FURNITURE:
        furniture.append({'id': 'patio-table', 'name': 'Outdoor dining table', 'room': 'patio', 'kind': 'table',
                          'x': 9.6, 'y': 13.3, 'w': 0.9, 'd': 1.8, 'h': 0.75, 'z': 0, 'rot': 0, 'source': 'photo',
                          'note': 'summer only (photos/exterior/garden-summer.webp)'})
    for p in PHOTO if LOOSE_FURNITURE else []:
        u, v = P(p['i'], p['j'])
        furniture.append({'id': p['id'], 'name': p['name'], 'room': p['room'], 'kind': p['kind'], 'x': u, 'y': v,
                          'w': p['w'], 'd': p['d'], 'h': p['h'], 'z': 0, 'rot': p.get('rot', 0),
                          'note': p['note'], 'source': 'photo'})

    site = home['site']
    terrace = next(a for a in site['areas'] if a['id'] == 'terrace')
    t0 = round(EXT + 11.93 + EXT, 3)                          # outer face of the living room's east wall
    terrace['polygon'] = [[t0, round(2 * EXT + D, 3)], [t0 + 2.0, round(2 * EXT + D, 3)],
                          [t0 + 2.0, round(2 * EXT + STUE_END, 3)], [t0, round(2 * EXT + STUE_END, 3)]]
    # plot: traced on the aerial photo (AERIAL above) on the south and west, the tape on the east, the driveway
    # hedge on the north. The east fence runs straight from the north line down to the south hedge: the bike shelter
    # is 2.60 m from the office wall to the outside of its posts (taped), the fence 1 m further on, a 1 m strip of
    # stones inside it all the way down. The street line runs on along the street hedge to the driveway hedge, so
    # the driveway reaches the street about 2.5 m further west than the old hand sketch had it.
    SHELTER = 2.60
    e_new = round(shift(1833) + 0.125 + SHELTER + 1.0, 3)
    north_v = sketch(0, SKETCH['north_y'])[1]
    line = [aerial(x, y) for x, y in AERIAL['line']]
    (u1, v1), (u2, v2) = line[1], line[0]                    # the south hedge's east end, carried on to the fence
    se = [e_new, round(v2 + (v2 - v1) / (u2 - u1) * (e_new - u2), 2)]
    (u1, v1), (u2, v2) = line[-2], line[-1]                  # the street hedge's north end, carried on to the north line
    nw = [round(u2 + (u2 - u1) / (v2 - v1) * (north_v - v2), 2), north_v]
    w0 = [round(u2 + (u2 - u1) / (v2 - v1) * (0 - v2), 2), 0.0]   # where the shrub border meets the driveway
    hand = [list(q) for q in HAND_SOUTH]
    se = [e_new, hand[0][1]]                                 # the fence's south end, where the user's line meets it
    # From the east fence's south end the south hedge runs dead straight to a point south of the patio; from there
    # one smooth curve (cubic Bezier) takes it round the south-west corner and up the street side to the driveway.
    # The curve leaves the straight line in the same direction, so there is no kink, and keeps within 0.43 m of the
    # hand-drawn line.
    Q = [11.26, 25.44]
    dq = [Q[0] - se[0], Q[1] - se[1]]; lq = math.hypot(*dq)
    P0, P1, P2, P3 = Q, [Q[0] + dq[0] / lq * 19.5, Q[1] + dq[1] / lq * 19.5], [w0[0], 12.5], w0
    bez = lambda t: [round((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d, 2)
                     for a, b, c, d in zip(P0, P1, P2, P3)]
    nw = [w0[0], north_v]                                     # street line straight on, no step at the driveway
    plot = [nw, [e_new, north_v], se, Q] + [bez(i / 32) for i in range(1, 33)]
    k = {'east': [se]}                                       # plot[1:2 + len(k['east'])] is the fence
    site['plot'] = {'polygon': plot, 'source': 'sketch'}   # hand tracing on the south, aerial on the street side
    west = plot[0][0]
    for a in site['areas']:
        if a['id'] == 'driveway':
            # the paving starts at the garage door's north edge; north of that a kerbed strip and the hedge (photo)
            a['polygon'] = [[west, GD[0]], [16.2, GD[0]], [16.2, 0], [west, 0]]
            a['source'] = 'tape'
    office_end = shift(1833) + 0.125
    yard_e = round(plot[1][0] - 1.0, 2)     # paving's east edge: the 1 m stone strip runs between it and the fence
    site['areas'] += [
        {'id': 'bike-shelter', 'name': 'Bike shelter', 'kind': 'paving', 'source': 'photo',
         'polygon': [[office_end, gy(-428)], [yard_e, gy(-428)], [yard_e, gy(-120)], [office_end, gy(-120)]]},   # paving stops short of the fence
        # paved half-circle in front of the living room's glass front (photos/exterior/garden-*.webp)
        # outline drawn by hand on a screenshot of the plan: it starts at the west path, is flatter along the
        # garden side than a half-circle, and cuts back in at the east end where the lawn comes in
        {'id': 'patio', 'name': 'Patio', 'kind': 'paving', 'source': 'sketch',
         'polygon': [[5.44, 11.67], [5.44, 13.15], [5.6, 13.7], [5.95, 14.2], [6.5, 14.7], [7.2, 14.95], [7.9, 15.05],
                     [12.7, 15.0], [13.2, 14.75], [13.7, 14.4], [14.1, 14.0], [14.5, 13.55], [14.7, 13.16],
                     [14.7, 11.67]]},
    ]
    # Bike shelter (photos/exterior/bike-shelter.webp): a lean-to against the office's east end wall,
    # timber posts, clear corrugated roof falling away from the wall, the office's air-to-air heat
    # pump on the wall, a fence on the boundary and a hedge at the far end. Sizes estimated.
    sh_u0, sh_u1, sh_v0, sh_v1 = office_end, round(office_end + SHELTER, 2), gy(-428), gy(-120)
    site['fences'] = [
        {'id': 'fence-east', 'name': 'Fence', 'kind': 'fence', 'h': 1.8, 'source': 'photo',
         'points': plot[1:2 + len(k['east'])]},
        {'id': 'hedge-north', 'name': 'Hedge', 'kind': 'hedge', 'h': 2.0, 'source': 'photo',
         'points': [[office_end, plot[0][1]], [plot[1][0], plot[0][1]]]},   # on the boundary
        # the same hedge runs along the north side of the driveway, from the street to the garage
        # (photos/exterior/front-driveway.webp, garage-door.webp); with it the plot is closed all round
        {'id': 'hedge-driveway', 'name': 'Hedge', 'kind': 'hedge', 'h': 2.0, 'source': 'photo',
         'points': [[west, plot[0][1]], [round(shift(985) - 0.125, 3), plot[0][1]]]},
        # round the garden, from the end of the wooden fence along the south and west lines to the driveway: a looser,
        # thinner border of mixed shrubs (laurel, box, some bare deciduous ones) on a bark-mulch bed (garden_edges() cuts
        # it back to where the neighbour's shed wall ends) (photos/exterior/
        # garden-*.webp). Not clipped like the driveway hedge; with the fence and the garage it closes the garden all round.
        {'id': 'hedge-garden', 'name': 'Shrub border', 'kind': 'hedge', 'style': 'informal', 'h': 1.8, 'width': 0.9,
         'source': 'photo', 'points': [plot[1 + len(k['east'])]] + plot[2 + len(k['east']):]},
    ]
    # 1 m strip of stones inside the east fence, from the garage's north line down to where the shrub border starts
    # (the shrubs fill that gap from there on); photos/exterior/yard-east.webp, garden-beds.webp
    fpts = [[plot[1][0], gy(-428)]] + plot[2:2 + len(k['east'])]
    def inward(i):
        a, b = fpts[max(i - 1, 0)], fpts[min(i + 1, len(fpts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        return [round(fpts[i][0] - dy / L * 1.0, 2), round(fpts[i][1] + dx / L * 1.0, 2)]   # left of the direction = inside
    site['areas'].append({'id': 'stone-strip', 'name': 'Stones', 'kind': 'gravel', 'source': 'photo',
                          'polygon': fpts + [inward(i) for i in reversed(range(len(fpts)))]})
    # Raised plant boxes on the lawn east of the office, running along the fence (photos/exterior/garden-beds.webp,
    # yard-east.webp), and a low stone planter against the garage's yard wall. x and y are the centre.
    # Taped 2026-12-24: the group (long bed, herbs, two strawberry beds) is 2.70 m from the long bed's outer edge to the
    # stone strip and 4.80 m from the yard paving's edge to the end of the beds; the small beds and the black berry box
    # are 1.20 x 0.80 m. Still estimates: the long bed's own size and where the berry box stands.
    fe = plot[1][0] - 1.0                                   # inner edge of the stone strip
    beds_n = 1.3                                            # garden edge of the yard paving (yard_s below)
    beds_s = beds_n + 4.80
    small = {'material': 'wood', 'x': round(fe - 0.4, 2), 'w': 0.8, 'd': 1.2, 'h': 0.3, 'source': 'tape'}
    site['planters'] = [
        {'id': 'bed-low', 'name': 'Herb bed', **small, 'y': round(beds_n + 0.7, 2), 'grows': 'herbs'},
        *[{'id': f'bed-cloche-{n}', 'name': 'Strawberry bed with cover', **small, 'cover': 'cloche',
           'y': round(beds_s - 0.6 - 1.75 * (2 - n), 2), 'coverH': 0.6, 'grows': 'strawberries'} for n in (1, 2)],
        # there is no third covered bed; the compost bin takes its place in the list, so the ones after it keep theirs
        {'id': 'compost-bin', 'name': 'Compost bin', 'kind': 'compost', 'material': 'black plastic', 'x': 16.3, 'y': 21.0,
         'w': 0.8, 'd': 0.8, 'h': 0.9, 'source': 'photo'},
        {'id': 'bed-long', 'name': 'Vegetable bed with hoops', 'material': 'wood', 'cover': 'hoops',
         'x': round(fe - 2.70 + 0.5, 2), 'y': round(beds_s - 1.9, 2), 'w': 1.0, 'd': 3.8, 'h': 0.35, 'coverH': 1.5,
         'grows': 'tomatoes, carrots and lettuce', 'source': 'photo',
         'note': 'outer edge and garden end taped; its own width and length are estimates'},
        {'id': 'box-black', 'name': 'Berry box (pallet collar)', 'material': 'black plastic', 'x': round(fe - 1.95, 2), 'y': 7.3,
         'w': 1.2, 'd': 0.8, 'h': 0.4, 'grows': 'berries', 'source': 'photo', 'note': 'size taped, position estimated'},
        {'id': 'planter-yard', 'name': 'Stone planter', 'material': 'stone', 'x': 22.9, 'y': round(gy(-120) + 0.125 + 0.3, 2),
         'w': 1.8, 'd': 0.6, 'h': 0.45, 'source': 'photo'},
    ]
    # In the stone strip: big round box shrubs by the beds and further down, pots on stands (photos/exterior/
    # stone-strip-*.webp). On the lawn: an old apple tree near the fence, south of the beds, and a corkscrew
    # hazel (known by its catkins and twisted twigs) in a mulch ring in front of the garage (garden-north.webp).
    # Positions from photos.
    fv = lambda v: next(u for u, vv in reversed(plot[1:2 + len(k['east'])]) if vv <= v)   # fence u at about v
    strip_plants = [{'id': f'box-strip-{n}', 'name': 'Box shrub', 'x': round(fv(v) - max(0.5, d / 2 + 0.1), 2), 'y': v, 'd': d, 'h': h,
                     'source': 'photo'} for n, (v, d, h) in enumerate([(3.2, 1.1, 1.2), (5.9, 1.0, 1.1), (8.9, 1.5, 1.4)], 1)]
    lawn_trees = [{'id': 'tree-apple', 'name': 'Apple tree', 'kind': 'tree', 'x': round(fv(10.6) - 2.2, 2), 'y': 10.6,
                   'd': 4.0, 'h': 4.5, 'trunk': 0.3, 'species': 'apple', 'feeder': [27.6, 9.7], 'source': 'photo',
                   'note': 'old tree; the bird feeder hangs in it'},
                  {'id': 'tree-twisted', 'name': 'Corkscrew hazel', 'kind': 'tree', 'x': 21.6, 'y': 2.7, 'd': 3.6, 'h': 3.2,
                   'ring': 1.6, 'trunk': 0.15, 'species': 'hazel', 'source': 'photo'}]
    # the two round box shrubs either side of the glass front, and the summer dining table
    sy = round(2 * EXT + STUE_END + 0.8, 2)                 # just clear of the glass front
    site['plants'] = strip_plants + lawn_trees + [{'id': 'shrub-w', 'name': 'Box shrub', 'x': 7.2, 'y': sy, 'd': 1.5, 'h': 1.5, 'source': 'photo'},
                      {'id': 'shrub-e', 'name': 'Box shrub', 'x': 12.1, 'y': sy, 'd': 1.5, 'h': 1.5, 'source': 'photo'}]
    # Five young fruit trees in the south-west corner of the lawn, planted in summer 2026, in sun all day, each in a ring
    # of bark mulch. Positions marked by hand on a screenshot of the plan, kinds from the user; heights and rings from a
    # photo. d is the crown.
    site['plants'] += [{'id': f'tree-{n}', 'name': f'{kind.capitalize()} tree', 'kind': 'tree', 'x': u, 'y': v, 'd': 0.9, 'h': h,
                        'ring': ring, 'species': kind, 'planted': 'summer 2026', 'source': 'sketch'}
                       for n, (u, v, h, ring, kind) in enumerate([
                           (0.3, 11.6, 2.2, 0.8, 'cherry'), (-3.8, 12.75, 2.0, 0.7, 'apple'), (-0.6, 14.7, 2.8, 1.3, 'cherry'),
                           (-3.55, 16.7, 2.0, 0.6, 'apple'), (-0.05, 18.35, 2.0, 0.7, 'nectarine')], 1)]
    # Three big conifers inside the south-east boundary and two small weeping trees near the west gable
    # (garden-2027/photos/conifers-and-shed-wall.webp, west-strip-towards-driveway.webp). Positions, crowns and heights
    # are read from photos.
    site['plants'] += [{'id': f'conifer-{n}', 'name': 'Conifer', 'kind': 'tree', 'x': u, 'y': v, 'd': d, 'h': h, 'trunk': 0.32,
                        'species': 'conifer', 'source': 'photo'}
                       for n, (u, v, d, h) in enumerate([(20.5, 20.2, 3.8, 9.0), (17.2, 22.2, 2.8, 8.0), (13.5, 24.2, 4.8, 10.0)], 1)]
    site['plants'] += [{'id': f'tree-weeping-{n}', 'name': 'Weeping tree', 'kind': 'tree', 'x': u, 'y': v, 'd': d, 'h': 2.4,
                        'trunk': 0.15, 'species': 'weeping', 'source': 'photo'}
                       for n, (u, v, d) in enumerate([(-4.4, 0.8, 2.4), (-4.9, 4.4, 2.2)], 1)]
    # Paving around the house, from photos taken on the path (widths and curves estimated, nothing taped yet):
    #   yard       in front of the garage, about 3 m deep, then lawn, with a straight edge
    #   east path  along the east gable, on past the corner and round to the patio, in front of the terrace
    #   west path  from the driveway down the west gable, along the garden wall of the bedrooms and down the
    #              west wall of the living room to the patio
    back, ext_s, ext_w = round(2 * EXT + D, 3), round(2 * EXT + STUE_END, 3), 6.64
    arc = lambda cu, cv, r, a0, a1, n=6: [[round(cu + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), 2),
                                           round(cv + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), 2)]
                                          for k in range(n + 1)]
    pe, pw = 1.9, 1.2                       # path widths: east side, west and garden side
    yard_s = 1.3                            # yard paving: garden edge (drawn by hand on the plan)
    # The terrace is one step up and reaches from the living room to the line of the east gable; its edge
    # towards the garden has a rounded bulge (drawn by hand on the plan, seen in photos)
    step = [[round(15.4 + 0.7 * math.cos(math.radians(180 - 30 * k)), 2),
             round(ext_s + 0.55 * math.sin(math.radians(180 - 30 * k)), 2)] for k in range(7)]
    terrace['polygon'] = [[t0, back], [east, back], [east, ext_s]] + step[::-1] + [[t0, ext_s]]
    terrace['source'] = 'sketch'
    for a in site['areas']:
        if a['id'] == 'yard':
            # one straight edge to the lawn, 3.3 m from the garage, stopping just short of the east fence
            a['polygon'] = [[east, gy(-120)], [yard_e, gy(-120)], [yard_e, yard_s], [east, yard_s]]
            a['source'] = 'photo'
    site['areas'] += [
        {'id': 'path-east', 'name': 'Path', 'kind': 'paving', 'source': 'photo',
         'polygon': [[east, yard_s], [east + pe, yard_s]] + arc(east + pe - 0.3, 12.86, 0.3, 0, 90)
                    + [[14.7, 13.16]] + step + [[east, ext_s]]},
        {'id': 'path-west', 'name': 'Path', 'kind': 'paving', 'source': 'photo',
         'polygon': [[0, 0], [-pw, 0]] + arc(-pw + 0.6, back + pw - 0.6, 0.6, 180, 90)
                    + [[ext_w - pw, back + pw], [ext_w - pw, ext_s], [ext_w, ext_s], [ext_w, back], [0, back]]},
    ]
    garden_edges(site, plot)
    for a in site['areas']:
        if a['id'] in ('yard', 'path-east', 'path-west'):
            a['polygon'] = [[round(u, 2), round(v, 2)] for u, v in a['polygon']]

    # Roof, from the photos: dark fibre-cement, about 30°. The main wing has a gable at each end
    # (photos/exterior/east-gable.webp, west-gable.webp); the living room and the covered terrace share one wide
    # gable facing the garden.
    o = 0.45
    roof = {'pitch': 30, 'eave': EAVE, 'overhang': o, 'source': 'photo', 'parts': [
        {'id': 'main', 'ridge': 'u', 'box': [-o, -o, round(east + o, 3), round(2 * EXT + D + o, 3)],
         'ends': {'west': 'gable', 'east': 'gable'}},
        {'id': 'living', 'ridge': 'v', 'box': [round(6.64 - o, 3), round((2 * EXT + D) / 2, 3),
                                             round(t0 + 2.0 + 0.15 + o, 3), round(2 * EXT + STUE_END + o, 3)],
         'ends': {'south': 'gable'},
         # over the covered terrace the gable is open, and the underside of the roof is lined with white
         # panels that follow the slope, with a ceiling light (photos/exterior/covered-terrace.webp)
         'openFrom': t0, 'soffit': {'from': [t0, back], 'material': 'white painted panels'}},
        {'id': 'garage', 'flat': True, 'box': [shift(985) - 0.2, gy(-428) - 0.2, shift(1833) + 0.2, gy(-120) + 0.2],
         'height': 2.6},
    ], 'posts': [[round(t0 + 2.0, 3), round(2 * EXT + STUE_END, 3)]] +
       [[round(u, 2), round(v, 2), round(2.6 - 0.3 * (u - sh_u0) / (sh_u1 - sh_u0), 2)] for u in (sh_u0 + 0.35, sh_u1 - 0.1)
        for v in (sh_v0 + 0.1, (sh_v0 + sh_v1) / 2, sh_v1 - 0.1)],
        # brick chimney over the wood stove, on the west slope of the living room roof
        'leanTos': [{'id': 'bike-shelter', 'box': [sh_u0, sh_v0, sh_u1, sh_v1], 'high': 2.6, 'low': 2.3,
                     'material': 'clear corrugated polycarbonate', 'source': 'tape'}],
        'chimneys': [{'x': 7.3, 'y': 10.0, 'w': 0.55, 'd': 0.7, 'top': 5.3}],
        'note': 'red and white striped awning over the glass front (photos/exterior/garden-summer.webp)'}

    return {
        'meta': {
            'name': 'Home',
            'units': 'm',
            'frame': 'u along the house (outer west corner of the entrance wall -> south-east), '
                     'v from the entrance wall towards the garden, z up',
            'north': [-0.539, -0.842],
            'ceilingHeight': CEILING,
            'eaveHeight': EAVE,
            'outerWall': EXT,
            'innerWall': INT,
            'checks': {
                'outside length (m)': round(east, 2),
                'outside depth, main wing (m)': round(2 * EXT + D, 2),
                'outside depth at the living room (m)': round(2 * EXT + STUE_END, 2),
                'BBR area (m²)': 159,
                # BBR measures to the outer faces of the outside walls, walls included
                'gross area, to outer faces (m²)': round(GROSS, 1),
            },
            'sources': {
                'plan': 'written size on the sale plan (reference/salgsplan.png)',
                'drawing': 'scaled off the sale plan drawing (about 71 px/m)',
                'ha': 'estimate from the Home Assistant dashboard plan',
                'aerial': 'traced from an aerial photo',
                'photo': 'estimated from a photo',
                'sketch': 'drawn by hand on a screenshot of the plan',
                'scan': 'iPad LiDAR room scan (RoomPlan)',
                'tape': 'measured by hand (tape or laser)',
                'observed': 'seen on site by the people who live here',
                'product': 'manufacturer dimensions',
            },
        },
        'rooms': rooms,
        'walls': walls,
        'openings': openings,
        'furniture': furniture,
        'site': {**site, 'roof': roof},
        'appearance': APPEARANCE,
    }


if __name__ == '__main__':
    out = ROOT / 'data' / 'home.json'
    if out.exists() and '--force' not in sys.argv:
        sys.exit(f'{out} exists; it may hold scanned data. Re-run with --force to overwrite it.')
    home = build()
    out.write_text(json.dumps(home, indent=1, ensure_ascii=False) + '\n')
    area = lambda p: abs(sum(p[k][0] * p[k - 1][1] - p[k - 1][0] * p[k][1] for k in range(len(p)))) / 2
    house = [r for r in home['rooms'] if r['id'] not in ('garage', 'office')]
    print(f"wrote {out}: {len(home['rooms'])} rooms, {len(home['walls'])} walls, {len(home['openings'])} openings, "
          f"{len(home['furniture'])} furniture")
    print(f"inside floor area {sum(area(r['polygon']) for r in house):.1f} m², gross {GROSS:.1f} m²; checks: {home['meta']['checks']}")
    for r in house:
        print(f"  {r['name']:<20} {area(r['polygon']):5.1f} m²")
