# Electronic chessboard, LDR version

A second take on [`../board/`](../board/README.md): each square senses a piece with a light
sensor (LDR, light-dependent resistor) instead of a Hall-effect sensor. A piece covers its
square's LDR and shades it. No magnets in the pieces.

Everything not listed here is the same as the Hall board: 4 tiles of 4 × 4 squares, one
MCP23017 module per tile, pull-up comb, wire clips, M3 bolts. See `../board/README.md` for
those. The bus between tiles uses pin headers instead of WAGOs (see below).

## Folders
- `case/ldr_tile.py`: FreeCAD script for the LDR holder tile. Run from the repo root with
  `freecadcmd board-ldr/case/ldr_tile.py`. Writes STEP (tracked) + STL (local) to
  `case/models/`: `ldr_tile` and 3 coupons, `ldr_tile_coupon` (one corner square: LDR fit),
  `ldr_tile_module_coupon` (same check as the Hall board) and `ldr_tile_socket_coupon`
  (bus socket holder: check a 1 × 4 female header snaps in and a male plug pushes in
  through the notch without moving it) and `ldr_tile_pico_coupon` (Pico holder: check the
  Pico snaps in and a USB cable plugs in through the wall).
- `ldr_tile_quarter`: the a1–b2 quarter of a tile (80 × 80 mm, ~21 cm³ / ~27 g): 4 LDR
  pockets, the MCP23017 clips, the pull-up comb, the outer walls and the two ribs that
  close the bay. Wire 4 LDRs to the module and read them before printing a whole tile.

## LDR pocket
- Sized for the common 5 mm LDR (GL5516 / GL5528 / GL5537 family): a round wafer
  5.1 mm across with two flats 4.3 mm apart, ~2.0 mm thick, 2 legs (0.5 mm) straight out
  of the back at 3.4 mm pitch. Datasheet tolerance is ±0.2 mm, so **measure yours** and set
  `LDR_D`, `LDR_F`, `LDR_T` at the top of the script.
- The LDR drops in from the top, face up, flush with the deck top. Its legs go straight
  down through two 1.6 mm square holes in the pocket floor, into the wiring bay. Nothing else
  goes through the deck.
- **Pocket fit confirmed (2026-12-09, coupon 6): perfect.** Round with two flats (flats
  face ±y), straight sides, 0.03 mm per side, 3.0 mm deep, 1.6 mm square leg holes,
  printed **deck up with supports**. Print every tile that way, or the fit changes. The legs sit
  along x, along the round side (parallel to the flats), as on the LDRs we have.
- Pocket depth 3.0 mm: the 2.0 mm body plus 1.0 mm for the epoxy blob round the legs
  under it. Deck is 3.0 mm (2.4 on the Hall board), with an 8 × 8 × 1 mm boss under each
  pocket so a 1.0 mm floor stays under it.
- Coupon 1 (0.1 mm clearance, 1.0 mm round leg holes): LDR slightly loose, and the leg
  holes closed up (small round holes in a bridged floor don't survive).
- Coupon 2 (0.15 mm + mouth chamfer, 1.6 mm square holes): leg holes perfect, LDR looser.
- Coupon 3 (0.03 mm + chamfer): still loose.
- Coupon 4 (−0.05 mm, no chamfer): snaps in nicely, but stands proud: the glue blob
  under the body adds height. Coupon 5: pocket 1 mm deeper (3.0 mm), printed deck up with
  supports in the pocket: the supports made it too tight.
- Coupon 6: back to 0.03 mm per side (no chamfer), 3.0 mm deep, deck up with supports:
  **perfect, locked in.**
- Print deck up with supports, as coupon 6. Keep the slicer settings the same too.

## Pico holder
- In the a3–b4 bay, against the west wall, long side along x, on the y = 120 band (free
  now the WAGOs are gone). The west and south walls are always the board's outer edges
  (tiles join on their north and east walls), so the USB faces out on every tile.
- USB cutout in the west wall, 13 mm wide, from 4 mm above the table up to the deck.
- Fit the Pico **component side down** (USB and BOOTSEL face the table): the button can be
  pressed from below, and the flat back faces the deck with 5 mm for solder tails.
- Held by 4 standoffs with a 1.8 mm pin through each mounting hole, and 2 snap arms at
  each short edge (hooks 0.9 mm under the board, pinching 0.1 mm, like the module's).
  The arms sit 7 mm either side of the centre line: clear of the USB socket, the holes and
  the corner pins. The USB-end arms stand 1 mm off the wall so they can flex.
- Every tile has the holder (all 4 print the same); only one tile uses it.
- The x = 40 wire trunk crosses over the Pico, between it and the deck.

## Parts compared with the Hall board
- Still needed: Pico, 4 MCP23017 modules (64 inputs; the Pico alone has ~26 pins),
  64 × 10 kΩ pull-ups to 3.3 V, wire.
- Bus connectors: 4 × 1 × 4 female pin header (one per tile) and 4 × 1 × 4 male pin header
  (the Pico's lead + 3 tile-to-tile leads), cut from the 2.54 mm strips we have.
- Not needed: Hall sensors, magnets, the 5 V rail, WAGOs. LDRs are passive, so the bus is
  only 3V3, GND, SDA, SCL.

## Wiring
- Each LDR goes between its MCP23017 input and GND, with a 10 kΩ pull-up from the input to
  3.3 V. Covered square: LDR resistance goes up, input reads HIGH. Lit square: LOW.
- Each LDR has 2 legs (signal, GND) instead of 3.

## Bus between tiles (pin headers, no WAGOs)
- **Bus socket:** each tile has a 1 × 4 female header (3V3, GND, SDA, SCL) lying flat under
  the deck just inside the north-wall notch at x = 120, its open face towards the notch.
  It pushes up into its holder from below and snaps in: side walls with small lips, lugs at
  the back corners (clear of the pins) take the push of plugging in, and a lip over the top
  of the open face takes the pull when unplugging. Tight: trim a lip. Loose: a drop of glue.
- **Its back pins are the tile's junction** (where the WAGOs were). Solder 2 wires on
  each pin: the tap to the module (along the x = 120 trunk, as before) and the OUT lead.
- **OUT lead:** 4 wires from the socket's back pins, through the east-wall notch at
  y = 120, ending in a 1 × 4 male header (solder + heat-shrink on each pin). Make it
  long enough to reach the next tile's socket with slack, ~10 cm.
- Joining tiles: the 4 tiles are rotated round the board centre, so one tile's east notch
  at y = 120 meets the next tile's north notch at x = 120. Push the plug through both
  notches into the socket, then bolt the tiles. The bays are open underneath, so you can
  also plug it after bolting.
- **Keep the pin order the same everywhere** (e.g. 3V3, GND, SDA, SCL from west to east
  looking at the socket's face) and mark pin 1 on every plug and socket. A plug turned
  round puts 3V3 on GND.
- The Pico tile's socket takes a male lead from the Pico. The last tile has no OUT lead.

## Open questions
- **Light has to reach the LDRs.** The 3 mm top sheet needs a hole over every square
  centre, or has to be thin/translucent there. A piece must shade it well enough.
- **Pull-up value.** 2026-12-09: one LDR with a 10 kΩ pull-up straight into a Pico pin
  gave good readings. The MCP23017 is stricter than the Pico: HIGH needs ~0.8 × 3.3 V
  (2.6 V, the Pico ~2 V) and LOW ~0.2 × 3.3 V (0.7 V, the Pico ~0.8 V). Re-test one LDR
  through the MCP23017 (`../board/firmware/tile_test/`) before wiring a tile.
- Room lighting changes (day, night, a shadow from your hand). A fixed threshold may need
  a light source over the board, or analog reading instead of digital inputs.

## Status
Design stage (2026-12-09): tile modelled, LDR pocket fit confirmed, one LDR + 10 kΩ
tested on the Pico. Next: print `ldr_tile_quarter` and read 4 LDRs through the MCP23017;
print `ldr_tile_socket_coupon` and `ldr_tile_pico_coupon` to check the header socket and the
Pico snap in.
