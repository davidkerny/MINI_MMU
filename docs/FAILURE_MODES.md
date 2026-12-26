# What can go wrong: printer + adapter + MMU + 24 V

**TL;DR**

1. Wired right, no order of switching on kills anything, and nothing that breaks in the 24 V switch gets to the Buddy board.
2. Two things can hurt the printer, both at **J6**: plus and minus swapped, and a loose ground wire.
3. One 24 V source only: **J2 or J6, never both**.
4. Plug and unplug cables only with everything off.

Worked out from the schematic and simulated on a PC. **Nobody has tried it on a real board.** The wiring itself is in [WIRING.md](WIRING.md).

## Order of switching on

| On first | What happens |
|---|---|
| printer, 24 V later | the MMU gets power with the 24 V and connects by itself |
| 24 V, printer later | `WITH MINI` pads: the MMU waits for the 3.3 V of the printer. `ALWAYS ON` pads: it runs and waits for the first message |
| only one of the two | nothing burns. The dead side gets 6 mA at most |
| printer off, 24 V stays | `WITH MINI`: the MMU goes off with it. `ALWAYS ON`: it stays on |

## Wrong wiring

| Mistake | What happens | What saves you |
|---|---|---|
| plus and minus swapped in the jack J2 | red `WRONG!!!`, the MMU has no power | Q4 and Q5 stay closed |
| **plus and minus swapped at J6** | short circuit through the ground of the J23 cable | only the 2 A fuse at the printer. Measure before you plug in J23 |
| **ground wire of J6 falls out, plus stays** | the current of the MMU looks for its way home through the ground of the J23 cable and the signals | a ring terminal for the ground **and** both ground wires in the J23 cable |
| J2 and J6 at once | two supplies push into each other, the brick feeds a printer that is switched off | nothing on the board, so do not do it |
| J23 cable reversed | 3.3 V on the signals | beep it through first |
| J5 mounted the wrong way round | 24 V on the signals | check the picture before the order |
| MMU connectors swapped or shifted | 24 V where it does not belong | nothing |

## The switched 24 V

| Fault | What happens | Printer |
|---|---|---|
| Q9 or Q10 shorted | the MMU is always on, as if `ALWAYS ON` was joined | nothing |
| Q9 and Q10 dead, Q11 dead, no 3.3 V from J23 | the MMU has no power, `24V OUT` is dark | nothing |
| Q11 shorted inside, 24 V on its gate | R8 and R9 let 0.1 mA at most through to 3.3 V or PB5 | survives |
| **the 24 V goes away during a toolchange** (printer switched off, loose cable) | the filament stays halfway, unload it by hand | nothing |
| **switched on into a short circuit on the 24 V output** | Q9 and Q10 may burn before the supply gives up | nothing |
| switched off while the MMU takes a lot | the transistors close slowly and get hot for a moment, see below | nothing |
| no pads joined | the MMU never gets power | nothing |
| `ALWAYS ON` and `WITH MINI` both joined | `ALWAYS ON` wins | nothing |
| `FW TRIG` joined and the printer in reset | PB5 floats, R29 keeps the MMU on | nothing |

**The brick alone on the table: `24V IN` shines, `24V OUT` and `MMU 5V6` are dark.** Not a fault, `WITH MINI` waits for the printer. For tests join `ALWAYS ON`.

## Current at switching on

Empty capacitors of the MMU are a short circuit for the first moment. C11 and C12 open the transistors slowly, so the current stays low and the transistors take the heat.
SPICE, 330 µF in the MMU + 100 µF on the board, the worst transistor, **one of the pair doing all the work**:

| | without C11, C12 | **C12 47 nF, drawn** | C12 100 nF |
|---|---|---|---|
| peak when the printer goes on | over 30 A | **0.8 A** | 0.4 A |
| peak when the 24 V is plugged in, `ALWAYS ON` | over 30 A | **0.8 A** | 2.9 A |
| transistor hotter by, switching on | - | **119 °C** | 91 °C |
| the same, switching off at 0.3 A | - | **60 °C** | 96 °C |
| the same, switching off at 0.6 A | - | **143 °C** | 203 °C |

- 47 nF is the middle way: the peak is no trouble for a 2 A supply and switching off does not torture the transistors. They stand 150 °C inside: a single one switched off at 0.6 A would be over it, two of them should share the heat.
- **Not known: how big the input capacitors of the MMU3 are.** 330 µF is an estimate. With 1000 µF and an MMU that takes 0.3 A right away the peak is 1.1 A and the transistors get far hotter.
- There is no electronic overcurrent watchdog on the board that could go off by mistake, only the slow resettable fuse F1, 1.35 A.

## The 24 V supply

| | |
|---|---|
| Voltage | 24 V DC, regulated, ± 5 %. No AC adapter, no unregulated one: D1 sends everything above some 30 V to the ground |
| Current | 2 A. The MMU takes 5 to 15 W, a 1 A supply is the bare minimum |
| Plug | 5.5/2.1 mm, plus in the middle |
| Protection | against a short circuit, inside the brick |
| A switch in the way | only in the plus wire, never in the ground |

Pepa Cajzl from Prague tried to go through all these tables in one afternoon, with one brick and no fuse. Now he glues the šalina timetable on boards instead. Dej majzla and do them one by one, at best not at all.
