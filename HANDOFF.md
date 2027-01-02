# HANDOFF

_Rewritten at every stop. Last: 2027-01-02. `main`: `MMU3.2` in development, `MMU3.1` (alpha) released, no new `.bbf` until the list below is done.
`gui`: `MMU3.2g1` (alpha) released in the repository, its GitHub release page waits for SH. Right after it `firmware/VERSION` goes to `2g2`._

## State

| Piece | State |
|---|---|
| Upstream | `v9.2.0` (official build `9.2.0+17496`), English + Czech like the official file |
| Compiler | the one Prusa uses, ARM GNU 13.3.rel1, `build.sh` downloads it. With the one from Ubuntu the firmware is 12 KB bigger, good for tests only |
| Firmware port | works in the simulator, `firmware/patches/` = clean commits on top of `v9.2.0` |
| Tests | [docs/TEST_REPORT.md](docs/TEST_REPORT.md), the prints run from one script: [firmware/test/scenarios.sh](firmware/test/README.md) |
| Filament sensor | `Sensor-Gears` = 0, watches the gears. One printed part + leftover screws, drawn and checked in CAD, not printed ([docs/FILAMENT_SENSOR.md](docs/FILAMENT_SENSOR.md)). 165 = the original one on the tube, emergency only |
| Převaděč spojitosti, the adapter board | revision G14, **drawn and tidied up by SH in KiCad 10: take the newest file from SH before touching it**. Checked, the signals simulated with an MMU3 and with an MMU2S on our 5.6 V, order files for JLCPCB ready ([hardware/](hardware/README.md)). Makes its own 5.6 V. The MMU goes on with the printer, set by solder pads ([README](hardware/README.md#who-switches-the-mmu-on)), [what can go wrong](docs/FAILURE_MODES.md). J23 is the only cable to the printer. **Ordering is up to SH.** Nobody has built or measured it |
| **GUI version** (branch `gui` only) | `MMU3.2g1` **alpha** 2027-01-02: the `.bbf` in `firmware/release/`, release commit `e47a6ea`. The [GitHub release](https://github.com/davidkerny/MINI_MMU/releases/tag/fw-9.2.0-MMU3.2g1-alpha) (tag `fw-9.2.0-MMU3.2g1-alpha`, target `gui`, the `.bbf`, the slicer profile, SHA256SUMS) is published by SH. Once it is out: `firmware/VERSION` = `2g2` and its CHANGELOG section, before any other change of the firmware. Patches 0034 to 0047 on top of these, [docs/GUI_VERSION.md](docs/GUI_VERSION.md): visual check of every menu and the speed against MINI_MMU 3.2 are there, [every screen](docs/SCREENS.md). Built from the same scripts, simulator only |
| Docs, slicer profile | done |

## Numbers that matter

[docs/FLASH.md](docs/FLASH.md). LEDs would cost about 3 KB (measured on the MK3.5 code).

## Next steps, in this order

1. Print the sensor and try it on the extruder, it needs no MMU for that. Watch: whether the fixing screw really wedges the part, whether the finger follows the tension screw all the way, whether one and a half turns back is the middle.
2. The board G14 is ready to order, SH decides when. Compare the drawing of [the cable to J23](docs/WIRING.md#the-cable-to-j23-without-crimping) with [ours](hardware/cable-j23-one-plug.pdf) (pins, colours, 5 and 6 empty), measure the board the way [docs/WIRING.md](docs/WIRING.md#3-step-by-step) says.
3. Real hardware. First thing to watch: the MMU and the extruder pulling against each other (test report).
4. Only then more tuning items for the menu, 11 KB of flash wait for them (13 KB are free, 2 have to stay).

## Traps

- `DEVELOPMENT_ITEMS_ENABLED` defaults to YES in CMake and costs 31 KB. Official builds do not have it.
- "Snake" in the source is the calibration sequence, not a game.
- J23 is one row of 10 pins, 2.0 mm. Pins 5 and 6 are the EEPROM of the printer, hands off.
- The back of the board sends people and their AIs to this repository: it has to keep its name, and `docs/WIRING.md` has to make sense to somebody who has read nothing else.
- The schematic and the board in `hardware/adapter/` are the work of SH, nothing generates them any more. Correct only real mistakes in them and say which. After every change run `hardware/make_fab.py`, it works with a copy.
- The big titles are in Helvetica, SH has it, a container does not. KiCad would quietly draw them in a copy of Arial, which SH forbids. `make_fab.py` uses the letter shapes stored in the board instead: after a change of such a text save the board where the font is.
- They need KiCad 10, `apt` has 7 and that one cannot open them. In a container without it (0.5 GB to download):
  `nix-build --no-out-link -I nixpkgs=https://channels.nixos.org/nixos-26.11/nixexprs.tar.xz '<nixpkgs>' -A kicad-small`, then `KICAD_CLI=<what it prints>/bin/kicad-cli`.
- Q1 to Q3 all point the same way and have to: source to the lower voltage, whichever way the data go. After a change of the signal part run `hardware/simulate_link.py`.
- `gerber_check.py` of `pcb-layout-design` calls the pads `WITH MINI` a short circuit. They are joined on purpose.
- The track `MMU_ON` runs through the middle of the back, from R9 to the pads `MMU POWER`. Without it the MMU has no 24 V.
- On the front +24 V gets to U1 only through a strip 0.7 mm wide between R9 and the area `24V_MID`. Make that area bigger and the converter is dead. DRC says `unconnected_items`.
- G14 has corrections the files at SH do not have. The next change has to start from the file in the repository.
- The ground vias around RX, TX and the lines to Q1 to Q3 are a shield, SH wants them there.
- JLCPCB has parts turned differently than KiCad and KiCad does not show it. The placement file is computed from the table `JLC_PADS` in `make_fab.py`, a new part needs its line there.
- Before a test check that no old simulator is left: `pgrep -fa qemu`. It holds the port and the USB image.
- Branch `gui`: the font comes from the Bůža MK2.7 repository, read-only for us. Never write there, never call the GUI version MK27.
  Before a release compare the letters with its newest release, they change now and then ([how](docs/GUI_VERSION.md#traps)).
- GitHub from a cloud session: branches push, tags and releases do not (HTTP 403, the session type may not; do not retry). GraphQL fails too,
  so `gh release ...` never works, reading with `gh api` (REST) does. Releases are published by SH: prepare the file, the notes and SHA256SUMS.
- The memories of the simulated printer depend on the firmware: after a change of the settings run `scenarios.sh memories` again.
- The simulator cannot hold the knob: pushes sent fast are several clicks. Menus on a long press get no picture there.
- Simulator: always with `EXACT=1`, then several can run at once. Without it one at a time: on a busy computer it loses the USB stick
  (`USB drive or file error`) and invents pulling between the MMU and the extruder.
