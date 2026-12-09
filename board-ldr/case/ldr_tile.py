# LDR holder tile for the board underside (FreeCAD script). Same tile as
# board/case/sensor_tile.py, but each square holds a 5 mm LDR (GL55xx photoresistor)
# instead of an SS443R Hall sensor.
# Run from the repo root:  freecadcmd board-ldr/case/ldr_tile.py
# Writes board-ldr/case/models/ldr_tile.step (+ .stl). Print 4, all identical.
# Also writes 4 test coupons (LDR fit, module clips + pull-up comb, bus socket holder, Pico holder)
# and a quarter tile (2 x 2 squares with the module) to test before printing a whole one.
#
# One tile = 4 x 4 squares (160 x 160 mm) = 16 LDRs = one MCP23017.
# Print it upside down (deck on the bed): the deck top comes out flat for the 3 mm sheet,
# and nothing needs supports.
#
#   deck (3.0 mm) with a pocket at every square centre: the LDR drops in from the top,
#     face up and flush; its 2 legs go straight down through 2 holes in the pocket floor
#   perimeter walls + one cross rib, 20 mm deep: 4 open bays underneath for wiring,
#     the MCP23017 module and (on one tile) the Pico
#   wall holes (on 2.4 mm pads, at 20/140 mm): M3 bolts join neighbouring tiles (same holes on all 4 sides, so the tile
#     works in any corner, rotated)
#   notches at the deck side of walls and ribs: wires pass between bays and tiles
#   wire clips along 3 trunk routes (see WIRE_CLIPS) hold the wiring against the deck
#   four snap arms in the a1-b2 bay hold the MCP23017 module (CJMCU-2317)
#   a holder for a 1 x 4 female pin header at the north-wall notch: the bus socket
#     (3V3, GND, SDA, SCL). The previous tile's plug pushes into it; its back pins are
#     the tile's bus junction (no WAGOs on this board)
#   a comb north of the module that holds the far legs of the 16 pull-up resistors
#   a Pico holder in the a3-b4 bay against the west wall (an outer edge of the board),
#     with a cutout in the wall for the USB plug. Every tile has it; one tile uses it
import os
import FreeCAD as App, Part, Mesh, MeshPart
V = App.Vector

SQUARE   = 40.0           # chess square
N        = 4              # squares per side per tile
SIZE     = SQUARE * N     # 160 mm
HEIGHT   = 20.0           # total tile height (deck + bays)
DECK     = 3.0            # deck thickness (2.0 mm LDR pocket + 1.0 mm floor)
WALL     = 1.2            # perimeter wall, 3 lines of a 0.4 mm nozzle
RIB      = 1.2            # cross rib at the tile centre lines
PAD_W, PAD_T = 8.0, 1.2   # full-height pad inside the wall at each bolt: 2.4 mm there

# LDR (GL5516/5528/5537/5539 family, 5 mm): a round wafer with two flats, legs straight out
# of the back. Datasheet: 5.1 +- 0.2 across the round, 4.3 +- 0.2 across the flats, ~2.0 thick,
# legs 0.5 mm at 3.4 mm pitch, lying along the round side (parallel to the flats).
# Measure yours and set these.
LDR_D, LDR_F, LDR_T = 5.1, 4.3, 2.0   # round diameter, across the flats, body thickness
GLUE     = 1.0            # extra pocket depth: the epoxy blob round the legs under the body
                          # (a 2.0 mm pocket left the LDR standing proud)
POCKET   = LDR_T + GLUE   # 3.0 mm deep: deeper than the 3.0 mm deck, so a boss under each
BOSS     = POCKET + 1.0 - DECK   # pocket keeps a 1.0 mm floor (rest of the deck unchanged)
BOSS_W   = 8.0            # boss size (x and y), the width of the cross arms
CLEAR    = 0.03           # per side. CONFIRMED 2026-12-09 (coupon 6, printed deck up with
                          # supports): perfect fit. Don't change it without a new coupon.
LEG_PITCH = 3.4           # leg spacing, along x (along the round side)
LEG_HOLE  = 1.6           # square leg hole through the floor (0.5 mm legs; 1.0 round holes closed up
                          # in the bridged floor, squares bridge cleaner)
# Deck windows: the deck is a lattice, not a solid plate (it was ~70 % of the plastic).
# Each square keeps a cross of arms through the sensor and a band along its edges;
# 4 windows per square are cut out. The 3 mm sheet on top spans the windows easily.
ARM      = 8.0            # width of the cross arms through the LDR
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

# Bus socket: a 1 x 4 female pin header (2.54 mm, body ~10.2 x 2.54 x 8.5 mm) lying flat
# against the deck underside just inside the north-wall notch at x = 120, its open face north.
# The previous tile's bus lead ends in a 4-pin male header that comes through the two notches
# and pushes into it. The socket's back pins are this tile's bus junction: solder the tap
# to the module and the OUT lead to the next tile both onto them (2 wires per pin).
# It pushes up into the holder from below: two side walls with a small snap lip under it,
# a lug at each back corner (clear of the pins) that takes the plug-in push, and a lip over
# the top edge of the open face that takes the pull when unplugging.
SOCK_W, SOCK_H, SOCK_L = 10.2, 2.54, 8.5   # header body: x (4 pins), z (thickness), y (length)
SOCK_X   = 120.0                           # centre, under the north-wall notch
SOCK_FACE = 2.0                            # open face this far south of the north wall's inner face
SOCK_CLR = -0.05                           # per side (slight grip; WAGO line to line was loose)
SW_T     = 1.2                             # side wall thickness
SNAP, SNAP_H = 0.3, 1.2                    # snap lip: reach under the socket, lead-in height
LUG      = 0.6                             # back corner lugs: reach in from each side (pins at 4.1)
LUG_T    = 1.0                             # lug thickness (y)
N_LIP    = 0.6                             # front lip: down over the face's top edge (holes at 0.8+)

# Raspberry Pi Pico (51 x 21 x 1 mm, 2.1 mm holes 47.0 x 11.4 apart, 2 mm in from the short
# edges). It hangs under the deck in the a3-b4 bay, long side along x, its USB end against the
# west wall. The west and south walls are always outer edges of the board (the tiles join on
# their north and east walls), so the USB plug goes in from outside through a wall cutout.
# Component side (USB, BOOTSEL button) faces the table, so the button is reachable from below;
# the flat back faces the deck with 5 mm for wire solder tails, as the module.
# Held by 4 standoffs with a locating pin through each hole, and 2 snap arms at each short
# edge (between the USB connector / debug pads and the corner pins), as the module's.
PICO_L, PICO_W, PICO_T = 51.0, 21.0, 1.0
PICO_HOLE_X, PICO_HOLE_Y = 2.0, 4.8     # hole centres in from the short / long edges
PICO_Y   = 120.0                        # centre line (y): on the free y = 120 band
PICO_GAP = 5.0                          # deck underside to the Pico's back
PICO_ARM_GAP = 1.0                      # USB-end arms stand this far off the wall, free to flex
PICO_X0  = WALL + PICO_ARM_GAP + ARM_T - 0.1   # USB edge (arms pinch 0.1 mm, as the module's)
PICO_ARM_W, PICO_ARM_DY = 1.6, 7.0     # arm width (y) and centre offset: outside the USB socket and
                                       # the holes' pins, inside the corner pin pads
STANDOFF_D, PEG_D = 3.0, 1.8            # standoff and locating pin diameters (2.1 mm holes)
USB_CUT_W, USB_CUT_Z = 13.0, 4.0        # wall cutout width (y) and bottom (z); up to the deck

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

OUT = os.path.join(os.getcwd(), "board-ldr", "case", "models")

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
def bus_socket():
    parts = []
    yf = SIZE - WALL - SOCK_FACE                   # open face (north)
    yb = yf - SOCK_L                               # back face (pins, south)
    zs = deck_z - SOCK_H                           # socket's table-side face
    half = SOCK_W / 2 + SOCK_CLR
    for side in (-1, 1):
        xi = SOCK_X + side * half                  # wall inner face
        x0 = xi if side > 0 else xi - SW_T
        parts.append(box(x0, yb - LUG_T, zs - SNAP_H, SW_T, yf - yb + LUG_T, deck_z - zs + SNAP_H))
        parts.append(root_flare(x0, yb - LUG_T, SW_T, yf - yb + LUG_T, 1.0, nx=side < 0, px=side > 0))
        # snap lip: flat face holds the socket against the deck, slope is the lead-in from below
        parts.append(prism_xz([(xi, zs), (xi - side * SNAP, zs), (xi, zs - SNAP_H)], yb, yf - yb))
        # back corner lug, stops the plug pushing the socket south
        parts.append(box(min(xi, xi - side * LUG), yb - LUG_T, zs, LUG, LUG_T, SOCK_H))
    # front lip over the top edge of the open face, holds it when the plug is pulled
    parts.append(box(SOCK_X - half, yf, deck_z - N_LIP, 2 * half, 0.8, N_LIP))
    CLIP_ROOF.append((SOCK_X - half - SW_T - 1, yb - LUG_T - 1, 2 * (half + SW_T + 1), yf + 0.8 - yb + LUG_T + 1))
    return parts
walls += bus_socket()
def pico_holder():
    parts = []
    zb = deck_z - PICO_GAP                         # Pico back face (deck side)
    zf = zb - PICO_T                               # component face (table side)
    for hx in (PICO_X0 + PICO_HOLE_X, PICO_X0 + PICO_L - PICO_HOLE_X):
        for sy in (-1, 1):
            hy = PICO_Y + sy * (PICO_W / 2 - PICO_HOLE_Y)
            parts.append(Part.makeCylinder(STANDOFF_D / 2, deck_z - zb, V(hx, hy, zb)))
            parts.append(Part.makeCylinder(PEG_D / 2, PICO_T + 0.6 + 1.0, V(hx, hy, zf - 0.6)))
            CLIP_ROOF.append((hx - 2.5, hy - 2.5, 5.0, 5.0))
    for side in (-1, 1):                           # -1: USB end (west), +1: far end (east)
        xe = PICO_X0 + (PICO_L - 0.1 if side > 0 else 0.1)   # arm face, 0.1 inside the edge
        x0 = xe if side > 0 else xe - ARM_T
        zh = zf - 0.15                             # hook top, just below the component face
        for sy in (-1, 1):
            cy = PICO_Y + sy * PICO_ARM_DY
            y0 = cy - PICO_ARM_W / 2
            parts.append(box(x0, y0, zh - HOOK_H, ARM_T, PICO_ARM_W, deck_z - (zh - HOOK_H)))
            # root flare at both ends, and on the outer face at the far end (the USB-end arms
            # stand only 1 mm off the wall: a flare there would tie them to it)
            parts.append(root_flare(x0, y0, ARM_T, PICO_ARM_W, ARM_FLARE, px=side > 0, ny=1, py=1))
            pts = [V(xe, y0, zh), V(xe - side * HOOK, y0, zh), V(xe, y0, zh - HOOK_H), V(xe, y0, zh)]
            parts.append(Part.Face(Part.makePolygon(pts)).extrude(V(0, PICO_ARM_W, 0)))
            CLIP_ROOF.append((x0 - ARM_FLARE, y0 - ARM_FLARE, ARM_T + 2 * ARM_FLARE, PICO_ARM_W + 2 * ARM_FLARE))
    return parts
walls += pico_holder()
walls.append(box(COMB_X[0], COMB_Y0, COMB_Z[0], COMB_X[1] - COMB_X[0], COMB_T, COMB_Z[1] - COMB_Z[0]))
for x0 in (COMB_X[0], COMB_X[1] - POST_W):        # posts up to the deck arm at y = 56..64
    walls.append(box(x0, COMB_Y0, COMB_Z[0], POST_W, COMB_T, deck_z - COMB_Z[0]))
for i in range(N):          # bosses under the pockets, for the deeper pocket's floor
    for j in range(N):
        walls.append(box(SQUARE * (i + 0.5) - BOSS_W / 2, SQUARE * (j + 0.5) - BOSS_W / 2,
                         deck_z - BOSS, BOSS_W, BOSS_W, BOSS))
tile = tile.fuse(walls)

cuts = []
pd, pf = LDR_D + 2 * CLEAR, LDR_F + 2 * CLEAR
for i in range(N):
    for j in range(N):
        cx, cy = SQUARE * (i + 0.5), SQUARE * (j + 0.5)
        # pocket: round with two flats (flats face +-y), LDR face flush with the deck top
        disc = Part.makeCylinder(pd / 2, POCKET + 1, V(cx, cy, HEIGHT - POCKET))
        cuts.append(disc.common(box(cx - pd, cy - pf / 2, HEIGHT - POCKET, 2 * pd, pf, POCKET + 1)))
        # two leg holes straight down through the pocket floor
        for sx in (-1, 1):
            hx = cx + sx * LEG_PITCH / 2
            cuts.append(box(hx - LEG_HOLE / 2, cy - LEG_HOLE / 2, deck_z - BOSS - 1, LEG_HOLE, LEG_HOLE, DECK + BOSS + 2))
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

# USB cutout in the west wall, in front of the Pico's USB end (merges with the wire notch there)
cuts.append(box(-1, PICO_Y - USB_CUT_W / 2, USB_CUT_Z, WALL + 1.5, USB_CUT_W, deck_z - USB_CUT_Z))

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
tile.exportStep(os.path.join(OUT, "ldr_tile.step"))
Mesh.Mesh(MeshPart.meshFromShape(Shape=tile, LinearDeflection=0.02, AngularDeflection=0.2)).write(
    os.path.join(OUT, "ldr_tile.stl"))
# test coupons, quick prints before the full tile:
#   ldr_tile_coupon: one corner square (pocket, leg holes, walls): LDR fit
#   ldr_tile_module_coupon: the module clips + pull-up comb: module snap and resistor legs
#   ldr_tile_socket_coupon: the bus socket holder, north-wall notch and the wire clip south of it
#   ldr_tile_pico_coupon: the Pico holder and the west wall with its USB cutout
#   ldr_tile_quarter: the a1-b2 bay (4 LDRs, module clips, pull-up comb, walls, ribs):
#     a working 4-square test before the full tile
for name, (x0, y0, x1, y1) in (("ldr_tile_coupon", (0, 0, 42, 42)),
                               ("ldr_tile_module_coupon", (23, 25, 57.5, 66)),
                               ("ldr_tile_socket_coupon", (104, 127, 135, 160)),
                               ("ldr_tile_pico_coupon", (0, 106, 58, 134)),
                               ("ldr_tile_quarter", (0, 0, SIZE / 2 + RIB / 2, SIZE / 2 + RIB / 2))):
    c = tile.common(box(x0, y0, 0, x1 - x0, y1 - y0, HEIGHT)).removeSplitter()
    assert c.isValid() and len(c.Solids) == 1, name
    c.exportStep(os.path.join(OUT, name + ".step"))
    Mesh.Mesh(MeshPart.meshFromShape(Shape=c, LinearDeflection=0.02, AngularDeflection=0.2)).write(
        os.path.join(OUT, name + ".stl"))
    print("%s: %.1f cm3" % (name, c.Volume / 1000))
bb = tile.BoundBox
print("ldr_tile: %.0f x %.0f x %.0f mm, volume %.0f cm3" % (bb.XLength, bb.YLength, bb.ZLength, tile.Volume / 1000))
