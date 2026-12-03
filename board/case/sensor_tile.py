# Sensor holder tile for the board underside (FreeCAD script).
# Run from the repo root:  freecadcmd board/case/sensor_tile.py
# Writes board/case/models/sensor_tile.step (+ .stl). Print 4, all identical.
# Also writes 3 test coupons (sensor fit, module clips + pull-up comb, WAGO holders).
#
# One tile = 4 x 4 squares (160 x 160 mm) = 16 SS443R sensors = one MCP23017.
# Print it upside down (deck on the bed): the deck top comes out flat for the 3 mm sheet,
# and nothing needs supports.
#
#   deck (2.4 mm) with a pocket at every square centre: sensor face up, flush with the top
#   lead slot beside each pocket: bend the 3 leads straight down through it
#   perimeter walls + one cross rib, 20 mm deep: 4 open bays underneath for wiring,
#     the MCP23017 module and (on one tile) the Pico
#   wall holes (on 2.4 mm pads, at 20/140 mm): M3 bolts join neighbouring tiles (same holes on all 4 sides, so the tile
#     works in any corner, rotated)
#   notches at the deck side of walls and ribs: wires pass between bays and tiles
#   wire clips along 3 trunk routes (see WIRE_CLIPS) hold the wiring against the deck
#   four snap arms in the a1-b2 bay hold the MCP23017 module (CJMCU-2317)
#   5 WAGO 221-413 holders (rows at y = 120) for the bus junction to the next tile,
#     held on 3 sides: two side walls and a back clip
#   a comb north of the module that holds the far legs of the 16 pull-up resistors
import os
import FreeCAD as App, Part, Mesh, MeshPart
V = App.Vector

SQUARE   = 40.0           # chess square
N        = 4              # squares per side per tile
SIZE     = SQUARE * N     # 160 mm
HEIGHT   = 20.0           # total tile height (deck + bays)
DECK     = 2.4            # deck thickness (1.6 mm pocket + 0.8 mm floor)
WALL     = 1.2            # perimeter wall, 3 lines of a 0.4 mm nozzle
RIB      = 1.2            # cross rib at the tile centre lines
PAD_W, PAD_T = 8.0, 1.2   # full-height pad inside the wall at each bolt: 2.4 mm there

SENSOR_W, SENSOR_H, SENSOR_T = 4.1, 3.1, 1.6   # measured body: width, height (lead axis), thickness
CLEAR    = 0.07           # per side; 0.15 printed ~0.1-0.2 mm loose
SLOT_W, SLOT_D = SENSOR_W + 2 * CLEAR, 1.5     # lead slot, beside the lead edge of the pocket
# Deck windows: the deck is a lattice, not a solid plate (it was ~70 % of the plastic).
# Each square keeps a cross of arms through the sensor and a band along its edges;
# 4 windows per square are cut out. The 3 mm sheet on top spans the windows easily.
ARM      = 8.0            # width of the cross arms through the sensor
BAND     = 3.0            # solid band along each square edge (6 mm where two squares meet)

BOLT_D   = 3.4            # M3 clearance
BOLT_Z   = 10.0           # bolt height above the bottom edge
BOLT_AT  = (SQUARE / 2, SIZE - SQUARE / 2)   # 20 and 140 mm along each side, clear of the notches
NOTCH_W, NOTCH_H = 12.0, 8.0   # wire notch in walls/ribs, right under the deck (12 mm bridge in print)

# Wire clips: pairs of flexible posts hanging from the deck, forming a channel the wires
# press into. They sit on the solid deck bands along square edges, on 3 trunks:
#   x = 40 (a/b columns, rows 3-4, down to the module), x = 120 (c/d columns, through the
#   y = 80 rib), y = 40 (from x = 120 through the x = 80 rib towards the module).
# Posts are as stout as the WAGO walls (1.6 mm; 1.2 x 4 mm snapped off at the deck) and flare
# out at the deck, 45 deg on the outer side and both ends (not into the channel), so they don't
# snap at the root. The flare runs past the solid band, so each clip gets a solid deck patch.
CLIP_G, CLIP_PW, CLIP_L, CLIP_H = 3.6, 1.6, 6.0, 9.0   # channel width, post thickness, length, depth
CLIP_LIP = 1.3                                          # lips leave a 1.0 mm gap: wires snap past
CLIP_FLARE = 1.5                                        # root flare: out this far at the deck, 45 deg
WIRE_CLIPS = ([(40, y, "y") for y in (72, 94, 106, 134)] +
              [(120, y, "y") for y in (26, 54, 66, 94, 106, 134)] +
              [(x, 40, "x") for x in (62, 72, 88, 100, 110)])

# MCP23017 module (CJMCU-2317, 26.7 x 21.5 mm, no mounting holes) snaps in under the deck,
# centred in the a1-b2 bay, long side along x. Pins run along both long edges, so it is held
# at its two short edges: two flexible arms with hooks each, plus three small stops
# that set the gap to the deck. The four deck windows around the module stay solid,
# so every arm hangs from a continuous plate.
MOD_X, MOD_Y = 26.7, 21.5     # module size
MOD_SPAN = 26.5               # gap between the two clip arms: 0.2 under the module, so they pinch
MOD_C    = (40.0, 40.0)       # centre (tile coordinates, a1 corner = 0,0)
MOD_GAP  = 5.0                # deck underside to module face (room for chip / solder joints)
PCB_T    = 1.6
ARM_W, ARM_T = 3.5, 1.2       # snap arm width (y) and thickness (x)
ARM_FLARE = 1.0              # 45 deg root flare (smaller than the wire clips': the arm must still flex)
ARM_OFF  = 5.5                # two arms per short edge, this far either side of the centre line (y)
HOOK     = 1.0                # how far the hook reaches in from the arm face (0.9 over the board)
HOOK_H   = 2.5                # hook lead-in ramp height, below the board
STOP_IN  = 1.0                # stops touch the board only this far in from its edge

# WAGO 221-413 lever connectors (18.8 x 18.6 x 8.4 mm) for the bus junction where a tile
# joins the next: in from the previous tile, out to the next, one tap into this tile.
# They hang BELOW the wire layer, levers facing the table so they can be opened from below,
# in rows along the solid deck band at y = 120 (wire entries face north/south):
#   row of 3 in the c3-d4 bay (5V, GND, 3V3), row of 2 in the a3-b4 bay (SDA, SCL).
# Each WAGO sits between two thin walls with a stop (top) and a snap lip (bottom). The walls
# run down to the table plane and the lip is a wedge off them, backed all the way down, so
# nothing hangs in the air under it; the bays are 0.3 mm narrower than the WAGO, so it presses in
# and the walls grip its sides (line to line printed too loose: it slid out).
# A back clip (a post with the same stop and lip) holds its back end, the face opposite the
# wire entries (south), so it can't slide or rock: wires pushed in press it against the post.
WAGO_W, WAGO_D, WAGO_H = 18.8, 18.6, 8.4
WAGO_ROWS = [(120.0, 3), (40.0, 2)]       # (row centre x, count), all at y = 120
WAGO_Z0  = 0.6                            # bottom of the WAGO (lever face), above the table
WAGO_CLR = -0.15                          # bay clearance per side (negative: interference grip)
WALL_T, WALL_L = 1.6, 10.0                # wall thickness (x) and length (y, centred on y = 120)
STOP = 2.0                                # top stop size (x and z), 45 deg slope
LIP_OUT, LIP_Z, LIP_TIP_Z = 1.25, 1.0, 0.85   # snap lip: reach into the bay, flat at the wall, tip
BACK_W, BACK_T = 5.0, 1.6                 # back clip post: width (x), thickness (y)
WAGO_FLARE = 1.5                          # 45 deg root flare on walls and posts, as the wire clips
BACK_DX  = 5.0                            # post centre this far east of the bay centre: clears the
                                          # x = 120 wire trunk that runs over the middle WAGO

# Pull-up comb. The 16 10k resistors are soldered into the module's input holes from its
# label side before it clips in, bodies lying north past its north edge in 2 layers
# (outer-row pins: upper layer, bent ~1 mm off the board; inner-row pins: lower layer,
# bent ~4 mm off). Pushing the module in drops their far legs into the comb's slots (open
# towards the table), which hold them straight. The legs stick out north of the comb: solder
# one bare 3V3 wire along them. 10 slots cover all 10 pin columns, so the comb fits even if
# the module's columns turn out mirrored. Resistor body assumed <= 2.5 x 6.5 mm.
COMB_Y0, COMB_T = 59.0, 2.0         # comb south face, thickness (y)
COMB_X   = (24.5, 55.5)             # outer faces of its 2 posts
COMB_Z   = (4.0, 13.0)              # bar: table face, deck face (4.6 mm gap above for wires)
R_SLOT_W, R_SLOT_TOP = 1.0, 11.0    # slot width, slot top (z); legs sit at z ~7 and ~10
POST_W   = 2.5
PIN_COLS = [MOD_C[0] + (k - 4.5) * 2.54 for k in range(10)]

OUT = os.path.join(os.getcwd(), "board", "case", "models")

def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x, y, z))
def root_flare(x0, y0, dx, dy, F, nx=0, px=0, ny=0, py=0):
    """45 deg flare where a post (footprint x0, y0, dx, dy) meets the deck, so it doesn't snap
    at the root: F below the deck it is the post, at the deck it is F wider on each side
    flagged 1 (nx/px: -x/+x, ny/py: -y/+y)."""
    def rect(xa, ya, xb, yb, z):
        return Part.makePolygon([V(xa, ya, z), V(xb, ya, z), V(xb, yb, z), V(xa, yb, z), V(xa, ya, z)])
    return Part.makeLoft([rect(x0, y0, x0 + dx, y0 + dy, deck_z - F),
                          rect(x0 - nx * F, y0 - ny * F, x0 + dx + px * F, y0 + dy + py * F, deck_z)],
                         True, True)

# z = 0 is the bottom (table side), z = HEIGHT is the deck top (under the 3 mm sheet)
deck_z = HEIGHT - DECK
tile = box(0, 0, deck_z, SIZE, SIZE, DECK)
walls = [box(0, 0, 0, SIZE, WALL, deck_z), box(0, SIZE - WALL, 0, SIZE, WALL, deck_z),
         box(0, 0, 0, WALL, SIZE, deck_z), box(SIZE - WALL, 0, 0, WALL, SIZE, deck_z),
         box(SIZE / 2 - RIB / 2, 0, 0, RIB, SIZE, deck_z),
         box(0, SIZE / 2 - RIB / 2, 0, SIZE, RIB, deck_z)]
for k in BOLT_AT:   # bolt pads, full height so they print without overhangs
    walls += [box(k - PAD_W / 2, WALL, 0, PAD_W, PAD_T, deck_z),
              box(k - PAD_W / 2, SIZE - WALL - PAD_T, 0, PAD_W, PAD_T, deck_z),
              box(WALL, k - PAD_W / 2, 0, PAD_T, PAD_W, deck_z),
              box(SIZE - WALL - PAD_T, k - PAD_W / 2, 0, PAD_T, PAD_W, deck_z)]
# module clips: for each short edge, two arms + hooks, a stop outside each arm and one in the middle
def hook(xe, inward, cy):
    zb = deck_z - MOD_GAP - PCB_T - 0.15            # just below the module's far face
    pts = [V(xe, cy - ARM_W / 2, zb), V(xe + inward * HOOK, cy - ARM_W / 2, zb),
           V(xe, cy - ARM_W / 2, zb - HOOK_H), V(xe, cy - ARM_W / 2, zb)]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, ARM_W, 0))
CLIP_ROOF = []      # (x0, y0, dx, dy) deck footprints clips hang from: windows over them stay solid
for side in (-1, 1):
    xe = MOD_C[0] + side * MOD_SPAN / 2             # arm face, 0.1 inside the module edge
    inward = -side
    zb = deck_z - MOD_GAP - PCB_T - 0.15
    arm_x0 = xe if side > 0 else xe - ARM_T
    sx0 = xe - STOP_IN - 0.15 if side > 0 else xe
    for k in (-1, 1):                               # two arms per edge
        cy = MOD_C[1] + k * ARM_OFF
        walls.append(box(arm_x0, cy - ARM_W / 2, zb - HOOK_H, ARM_T, ARM_W, deck_z - (zb - HOOK_H)))
        # root flare on the outer face and both ends (the module-side face stays straight)
        walls.append(root_flare(arm_x0, cy - ARM_W / 2, ARM_T, ARM_W, ARM_FLARE,
                                nx=side < 0, px=side > 0, ny=1, py=1))
        walls.append(hook(xe, inward, cy))
        # outer stop beside each arm
        y0 = cy + k * (ARM_W / 2 + 0.3) - (1.4 if k < 0 else 0)
        walls.append(box(sx0, y0, deck_z - MOD_GAP, STOP_IN + 0.15, 1.4, MOD_GAP))
        # both hang from the deck: the deck window over them has to stay solid
        CLIP_ROOF.append((min(arm_x0, sx0), min(cy - ARM_W / 2, y0),
                          max(arm_x0 + ARM_T, sx0 + STOP_IN + 0.15) - min(arm_x0, sx0),
                          max(cy + ARM_W / 2, y0 + 1.4) - min(cy - ARM_W / 2, y0)))
        CLIP_ROOF.append((arm_x0 - ARM_FLARE, cy - ARM_W / 2 - ARM_FLARE,
                          ARM_T + 2 * ARM_FLARE, ARM_W + 2 * ARM_FLARE))
    walls.append(box(sx0, MOD_C[1] - 0.7, deck_z - MOD_GAP, STOP_IN + 0.15, 1.4, MOD_GAP))   # middle stop
def wire_clip(cx, cy, along):
    """Two posts either side of a channel running along `along`, lips at the free end,
    a 45 deg flare at each post root. Built in (u across, v along) and mapped to x, y."""
    def P(u, v, z):
        return V(cx + u, cy + v, z) if along == "y" else V(cx + v, cy + u, z)
    def solid(pts_uv, z0, h):                       # prism over a uv polygon
        w = Part.makePolygon([P(u, v, z0) for u, v in pts_uv] + [P(*pts_uv[0], z0)])
        return Part.Face(w).extrude(V(0, 0, h))
    parts = []
    zt = deck_z - CLIP_H
    hl, F = CLIP_L / 2, CLIP_FLARE
    for side in (-1, 1):
        a, b = sorted((side * CLIP_G / 2, side * (CLIP_G / 2 + CLIP_PW)))   # post across the channel
        parts.append(solid([(a, -hl), (b, -hl), (b, hl), (a, hl)], zt, CLIP_H))
        # root flare on the outer side and both ends; the inner (channel) face stays straight
        if along == "y":
            parts.append(root_flare(cx + a, cy - hl, b - a, CLIP_L, F, nx=side < 0, px=side > 0, ny=1, py=1))
        else:
            parts.append(root_flare(cx - hl, cy + a, CLIP_L, b - a, F, nx=1, px=1, ny=side < 0, py=side > 0))
        # lip: triangle in the cross-section, flat side up (holds wires), sloped side down
        inner = side * CLIP_G / 2
        tip = inner - side * CLIP_LIP
        lip = Part.Face(Part.makePolygon([P(inner, -hl, zt + 1.6), P(tip, -hl, zt + 1.6),
                                          P(inner, -hl, zt), P(inner, -hl, zt + 1.6)]))
        parts.append(lip.extrude(P(0, hl, 0) - P(0, -hl, 0)))
    # solid deck patch over the whole clip and its flares (fused after the windows are cut)
    r = CLIP_G / 2 + CLIP_PW + F + 0.5
    parts.append(solid([(-r, -hl - F - 0.5), (r, -hl - F - 0.5), (r, hl + F + 0.5), (-r, hl + F + 0.5)],
                       deck_z, DECK))
    return parts
clip_parts = []
for cx, cy, along in WIRE_CLIPS:
    clip_parts += wire_clip(cx, cy, along)
def prism_xz(pts_xz, y0, length):
    pts = [V(x, y0, z) for x, z in pts_xz] + [V(pts_xz[0][0], y0, pts_xz[0][1])]
    return Part.Face(Part.makePolygon(pts)).extrude(V(0, length, 0))
def prism_yz(pts_yz, x0, length):
    pts = [V(x0, y, z) for y, z in pts_yz] + [V(x0, pts_yz[0][0], pts_yz[0][1])]
    return Part.Face(Part.makePolygon(pts)).extrude(V(length, 0, 0))
def wago_row(cx, n):
    parts = []
    pitch = WAGO_W + 2 * WAGO_CLR + WALL_T
    x_first = cx - (n * pitch + WALL_T) / 2        # left face of the first wall
    y0 = 120.0 - WALL_L / 2
    zt = WAGO_Z0 + WAGO_H + 0.3                    # WAGO base face (deck side)
    # the deck windows cut 1 mm into the deck over the wall ends, which would leave a flat
    # ceiling there: chamfer it at 45 deg so it prints without support
    zc = deck_z - 1                                # window floor over the wall ends
    ch = WALL_L / 2 - BAND                         # exposed strip at each end (2 mm)
    for w in range(n + 1):
        xw = x_first + w * pitch                   # this wall spans xw .. xw + WALL_T
        parts.append(prism_yz([(y0, 0), (y0, zc - ch), (y0 + ch, zc), (y0 + ch, deck_z),
                               (y0 + WALL_L - ch, deck_z), (y0 + WALL_L - ch, zc),
                               (y0 + WALL_L, zc - ch), (y0 + WALL_L, 0)], xw, WALL_T))
        # root flare on both faces, along the solid band only (the ends are under windows)
        parts.append(root_flare(xw, y0 + ch, WALL_T, WALL_L - 2 * ch, WAGO_FLARE, nx=1, px=1))
        for face, d in ((xw + WALL_T, 1), (xw, -1)):          # +x face, -x face
            if (d > 0 and w == n) or (d < 0 and w == 0):
                continue                                      # outer faces: no WAGO there
            # stop: flat on the table side at zt, 45 deg slope towards the deck
            parts.append(prism_xz([(face, zt), (face + d * STOP, zt), (face, zt + STOP)], y0, WALL_L))
            # snap lip: wedge off the wall face, underside sloping back to the table plane
            # (nothing hangs under it) and a flat row face at LIP_Z the WAGO snaps behind
            parts.append(prism_xz([(face, LIP_Z), (face + d * LIP_OUT, LIP_TIP_Z), (face, 0)], y0, WALL_L))
    # back clip per bay: post at the WAGO's back face, full height, same stop and lip facing north
    yb = 120.0 - WAGO_D / 2                        # WAGO back face
    for w in range(n):
        bx0 = x_first + w * pitch + WALL_T + WAGO_CLR + WAGO_W / 2 + BACK_DX - BACK_W / 2
        parts.append(box(bx0, yb - BACK_T, 0, BACK_W, BACK_T, deck_z))
        # root flare south and at both ends (the north face holds the WAGO)
        parts.append(root_flare(bx0, yb - BACK_T, BACK_W, BACK_T, WAGO_FLARE, nx=1, px=1, ny=1))
        parts.append(prism_yz([(yb, zt), (yb + STOP, zt), (yb, zt + STOP)], bx0, BACK_W))
        parts.append(prism_yz([(yb, LIP_Z), (yb + LIP_OUT, LIP_TIP_Z), (yb, 0)], bx0, BACK_W))
        CLIP_ROOF.append((bx0 - WAGO_FLARE, yb - BACK_T - WAGO_FLARE, BACK_W + 2 * WAGO_FLARE,
                          BACK_T + WAGO_FLARE))
    return parts
for cx, n in WAGO_ROWS:
    walls += wago_row(cx, n)
walls.append(box(COMB_X[0], COMB_Y0, COMB_Z[0], COMB_X[1] - COMB_X[0], COMB_T, COMB_Z[1] - COMB_Z[0]))
for x0 in (COMB_X[0], COMB_X[1] - POST_W):        # posts up to the deck arm at y = 56..64
    walls.append(box(x0, COMB_Y0, COMB_Z[0], POST_W, COMB_T, deck_z - COMB_Z[0]))
tile = tile.fuse(walls)

cuts = []
pw, ph = SENSOR_W + 2 * CLEAR, SENSOR_H + 2 * CLEAR
for i in range(N):
    for j in range(N):
        cx, cy = SQUARE * (i + 0.5), SQUARE * (j + 0.5)
        # pocket: sensor face flush with the deck top
        cuts.append(box(cx - pw / 2, cy - ph / 2, HEIGHT - SENSOR_T, pw, ph, SENSOR_T + 1))
        # lead slot right below the pocket's lead edge (-y side), through the deck
        cuts.append(box(cx - SLOT_W / 2, cy - ph / 2 - SLOT_D + 0.01, deck_z - 1, SLOT_W, SLOT_D, DECK + 2))
        # 4 deck windows around the cross
        win = SQUARE / 2 - ARM / 2 - BAND
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0 = cx + ARM / 2 if sx > 0 else cx - ARM / 2 - win
                y0 = cy + ARM / 2 if sy > 0 else cy - ARM / 2 - win
                # the module clips hang from the deck: leave its window solid over them
                if any(x0 < rx + rdx and rx < x0 + win and y0 < ry + rdy and ry < y0 + win
                       for rx, ry, rdx, rdy in CLIP_ROOF):
                    continue
                cuts.append(box(x0, y0, deck_z - 1, win, win, DECK + 2))

# wire notches: middle of each wall/rib segment (one per bay side)
for k in (SIZE / 4, 3 * SIZE / 4):
    for y0 in (-1, SIZE / 2 - RIB / 2 - 1, SIZE - WALL - 1):            # walls/rib along x
        cuts.append(box(k - NOTCH_W / 2, y0, deck_z - NOTCH_H, NOTCH_W, max(WALL, RIB) + 2, NOTCH_H))
    for x0 in (-1, SIZE / 2 - RIB / 2 - 1, SIZE - WALL - 1):            # walls/rib along y
        cuts.append(box(x0, k - NOTCH_W / 2, deck_z - NOTCH_H, max(WALL, RIB) + 2, NOTCH_W, NOTCH_H))

# pull-up comb slots, one per module pin column
for xk in PIN_COLS:
    cuts.append(box(xk - R_SLOT_W / 2, COMB_Y0 - 1, COMB_Z[0] - 1, R_SLOT_W, COMB_T + 2, R_SLOT_TOP - COMB_Z[0] + 1))

# M3 bolt holes through the perimeter walls, 2 per side, at the square boundaries
L = WALL + PAD_T + 2
for k in BOLT_AT:
    for y0 in (-1, SIZE - WALL - PAD_T - 1):
        cuts.append(Part.makeCylinder(BOLT_D / 2, L, V(k, y0, BOLT_Z), V(0, 1, 0)))
    for x0 in (-1, SIZE - WALL - PAD_T - 1):
        cuts.append(Part.makeCylinder(BOLT_D / 2, L, V(x0, k, BOLT_Z), V(1, 0, 0)))

tile = tile.cut(Part.makeCompound(cuts))
tile = tile.fuse(clip_parts).removeSplitter()   # wire clips + their deck patches
assert tile.isValid()

os.makedirs(OUT, exist_ok=True)
tile.exportStep(os.path.join(OUT, "sensor_tile.step"))
Mesh.Mesh(MeshPart.meshFromShape(Shape=tile, LinearDeflection=0.02, AngularDeflection=0.2)).write(
    os.path.join(OUT, "sensor_tile.stl"))
# test coupons, quick prints before the full tile:
#   sensor_tile_coupon: one corner square (pocket, slot, walls): sensor fit
#   sensor_tile_module_coupon: the module clips + pull-up comb: module snap and resistor legs
#   sensor_tile_wago_coupon: the row of 3 WAGO holders + the whole wire clip south of it
for name, (x0, y0, x1, y1) in (("sensor_tile_coupon", (0, 0, 42, 42)),
                               ("sensor_tile_module_coupon", (23, 25, 57.5, 66)),
                               ("sensor_tile_wago_coupon", (86, 100, 154, 127))):
    c = tile.common(box(x0, y0, 0, x1 - x0, y1 - y0, HEIGHT)).removeSplitter()
    assert c.isValid() and len(c.Solids) == 1, name
    c.exportStep(os.path.join(OUT, name + ".step"))
    Mesh.Mesh(MeshPart.meshFromShape(Shape=c, LinearDeflection=0.02, AngularDeflection=0.2)).write(
        os.path.join(OUT, name + ".stl"))
    print("%s: %.1f cm3" % (name, c.Volume / 1000))
bb = tile.BoundBox
print("sensor_tile: %.0f x %.0f x %.0f mm, volume %.0f cm3" % (bb.XLength, bb.YLength, bb.ZLength, tile.Volume / 1000))
