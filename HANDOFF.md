# HANDOFF

_Rewritten at every stop. Last: 2026-12-21, night shift started._

## State

| Piece | State |
|---|---|
| Upstream | `v9.2.0` (official build `9.2.0+17496`) |
| Firmware port | not started, plan in the skill (`references/mmu-integration.md`) |
| Adapter board | not started |
| Buddy I/O bible | not started |
| Slicer profile | not started |

## Numbers that matter

- MINI firmware region: 916 480 B. Official 9.2.0 English+Czech image: **872 436 B, 44 044 B free**.
- MMU support measured on MK3.5 (9.1.0): +62 556 B; the MINI does not need about a third of it.

## Next step

Port the MMU support to the MINI (USART1 on J23, reset on PE0), measure, trim, simulate.

## Traps

- `DEVELOPMENT_ITEMS_ENABLED` defaults to YES in CMake and costs 31 KB. Official builds do not have it.
- "Snake" in the source is the calibration sequence, not a game.
