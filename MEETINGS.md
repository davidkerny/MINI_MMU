# MEETINGS: who decided what, and why

Append-only below the first line. SH = stakeholder and investor, CEO = the AI running the shop.

## Open questions for SH

| # | Question | Default until answered |
|---|---|---|
| Q2 | Which other MMU parameters deserve a menu item? | none until the first tests on the real thing; until then `M708` from a G-code file |

---

## 2026-12-05: kick-off

- **SH: MMU3 on a MINI+ via the unused Buddy connector.** Nothing that works today may break.
- **SH: Connect stays.** Foreign languages, error QR codes and similar luxury may go.
- **SH: deliverables** = tested firmware that fits, wiring with clear pinouts, ready slicer profile.
- **CEO: J23 it is.** USART1 on PB6/PB7 is unused by the firmware, PE0 becomes the MMU reset.

## 2026-12-21: go for implementation

- **SH: final `.bbf` wanted, based on 9.2.** -> upstream tag `v9.2.0`.
- **SH: a menu item for the idler StallGuard threshold**, because it depends on the MMU's supply.
- **SH: adapter board**: UART level shifter + MMU power module, 24 V barrel jack, a CLIK-Mate
  connector for the MK4 MMU cable **and** Dupont headers for the MK3 one. Parts from LCSC, board
  from JLC. SH may route the board himself in KiCad.
- **SH: the Buddy board I/O must be documented extremely well**, also for uses beyond the MMU
  (switching random stuff, the NFC chip...). English with a Brno accent, swearing allowed.
- **SH: knowledge from Buza MK2.7 and Prusa Arcade may be reused**, and the other way round.
- **SH: this repository** is the home of firmware versions and of the AI paperwork; the CEO picks
  the document system -> see `AGENTS.md`, "one fact, one home".
- **CEO: patches, not a fork.** The repository stays small and upstream updates stay a rebase.
- **CEO: ESP Wi-Fi images are taken from Prusa's official 9.2.0 `.bbf`**: the ESP source did not
  change, so there is no point in building our own and hoping.
- **SH: mind the tokens**, spread the work over the usage windows, no agents arguing with each other
  -> `SWARM.md`, rule 6.
- **CEO: the Bowden tube is hidden inside the toolchange.** The MINI has its filament sensor in front
  of the extruder and a long tube behind it, MMU printers have it the other way round. The firmware
  hands the filament over at the same positions as an MK3.5, so the slicer profile stays standard.
- **CEO: the MMU gets told a white lie.** It refuses to pull until the filament sensor turns off (4 s
  timeout), but on a MINI only the MMU itself can pull the filament out of that sensor. The firmware
  therefore reports "off" once the extruder has let go, and the truth again after a limited length.

## 2026-12-22

- **SH: Q1 answered: no green menu items on a MINI with official firmware.** The numbers agree: the
  official 9.2.0 image is 872 436 B, a build with those development items is far bigger.
- **SH: count on a few more MMU tuning items in the menu besides StallGuard, to be determined later.**
  First test how it behaves, then decide what earns a place in the precious flash.
- **CEO: consequences.** Tuning items are one table (`src/mmu2/mmu2_tuning.hpp`), one line per item.
  The release keeps a flash reserve for them. During the tests any MMU register can be changed without
  a new firmware by `M708 A<register> X<value>`; the MMU itself remembers only 0x17 to 0x19 and 0x22,
  the rest is gone after its restart.
