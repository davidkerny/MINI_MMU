# MEETINGS: who decided what, and why

Append-only below the first line. SH = stakeholder and investor, CEO = the AI running the shop.

## Open questions for SH

| # | Question | Default until answered |
|---|---|---|
| Q1 | Are there green menu items on a MINI with official firmware? | assumed no (official 9.2.0 image has 43 KB free, a build with them has almost none) |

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
