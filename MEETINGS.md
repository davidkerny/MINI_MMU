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
  from JLC. SH may route the board in person in KiCad.
- **SH: the Buddy board I/O must be documented extremely well**, also for uses beyond the MMU
  (switching random stuff, the NFC chip...). English with a Brno accent, swearing allowed.
- **SH: this repository** is the home of firmware versions and of the AI paperwork; the CEO picks
  the document system -> see `AGENTS.md`, "one fact, one home".
- **CEO: patches, not a fork.** The repository stays small and upstream updates stay a rebase.
- **CEO: ESP Wi-Fi images are taken from Prusa's official 9.2.0 `.bbf`**: the ESP source did not
  change, so there is no point in building our own and hoping.
- **SH: a lean team**, no agents arguing with each other -> `SWARM.md`, rule 6.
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
- **SH: the filament sensor has to sit in the extruder** (a chimney), not somewhere on the tube.
  -> [docs/FILAMENT_SENSOR.md](docs/FILAMENT_SENSOR.md). The firmware takes the distance from the menu, 0 to 220 mm.
- **SH: a simple board for experiments**: UART level shifter, 24 V by a Y cable with fastons, GND from a screw of the
  Buddy board, 5 V from the filament sensor connector. An older MMU without the power board has to work too.
  -> the LITE build of the same schematic, [docs/WIRING.md](docs/WIRING.md) section 4. One PCB, two ways to fit it.
- **SH: could addressable LEDs live next to the MMU?** Yes. Data on PB5, the hardware output is in the schematic (J6). The LED
  code of the MK3.5 takes about 3 KB and 12 KB are free. **CEO: not in the first release**, the flash goes to MMU tuning first.
- **SH: reading spools with OpenPrintTag?** The NFC chip of the board is a tag, not a reader. A reader on the micro-USB can set
  the filament of a slot with `M865`, without touching the firmware -> I/O bible, section 8.
- **SH: the progress belongs to the repository, with a version and written down.** -> `CHANGELOG.md`, `docs/TEST_REPORT.md`, `firmware/release/` with the `.bbf` and its
  SHA-256. The first one is `MMU3.1`, an alpha: simulator only.
- **SH: no more `.bbf` releases for now, make the firmware really good first.** Nobody can try it on a printer yet.
  -> `MMU3.1` stays the only published file. Test builds stay in the workshop, the next release comes when the list in `HANDOFF.md` is done.
- **SH: errors need no QR codes, but a text that says something.** Never "unknown error", never "we are working on resolving the issue". Our own
  error codes are allowed. -> all our texts live in one file, `mini-mmu-texts.yaml` in the firmware; a text that does not fit the display breaks the
  build. The QR codes for Prusa Connect and PrusaLink stay.
- **SH: do not forget to version the project.** -> `firmware/VERSION`, rules in `AGENTS.md`. The firmware in work is `MMU3.2`, it does not pretend to be the
  released `MMU3.1` any more.
- **SH: exactly one picture in the README, everything short.** It shows the home screen and the MMU filament screen.
- **CEO: two independent reviews, firmware and schematic.** Firmware: 10 findings, all fixed, each critical one has a test which fails on the
  old code. Schematic: LITE had no common ground with the MMU supply, fixed. -> `CHANGELOG.md`, `hardware/README.md`
- **CEO: no races with the clock of the MMU.** The toolchange used to save one second by sending the command during the last move of the extruder. Once in
  a while it came too late. Now the filament is out first, then the MMU gets the command.
- **SH: count on a filament sensor that watches the feeding gears open**, like the classic MMU chimney. How to build it and make it adjustable: later.
  -> Q3, [docs/FILAMENT_SENSOR.md](docs/FILAMENT_SENSOR.md) variant A, `Sensor-Gears` = 0.
- **SH: the sensor watching the gears is the way**, `Sensor-Gears` = 0. It is the only one that has worked for years, on the MK3 and the MK4: it tells whether the gears have caught the
  filament and can move it. -> 0 from the first start of the MMU, 165 mm (the original sensor) stays as the emergency setting. The printer asks, because the original sensor with 0 would
  print air without a word.
- **SH: push the filament there and back like the MK3 did**, it prevents empty layers when a bad tip or a string gets stuck and the gears grind the filament. -> The check used to
  cover 15 mm behind the gears, now it is the whole tube down to 35 mm from the nozzle. It costs 9 s per toolchange.
- **CEO: common situations tried out, not only the nice ones.** Plain MINI file, one colour, calibration, the whole MMU menu, all 44 errors, the end of the
  spool, a power cut, the sensor at the gears with the MMU on and off. What did not work is fixed -> `CHANGELOG.md`, `docs/TEST_REPORT.md`
- **CEO: the printer helps with setting the lever** (Q3). `Filament Sensor Calibration` could not work with the sensor at the gears, nobody gets a filament between standing gears by
  hand. Now they turn, first empty, then with the filament, and the display says whether the sensor sees what it should.

## 2026-12-23

- **SH: the sensor at the gears has to be adjustable, best by a screw like the one for the MMU3.** -> Q3 closed: [docs/FILAMENT_SENSOR.md](docs/FILAMENT_SENSOR.md).
- **CEO: the tension screw of the idler carries the flag.** It slides 3 mm when a filament opens the gears, so no lever and no ratio are needed, and nothing of the extruder has to be
  printed again. The sensor sits on the left side: on the right one the print head passes 2 mm from the extruder at X = -2.
- **SH: bugs of the original firmware are not reported to Prusa without SH's OK.** First show what the bug is about, which printers have it and whether it matters in real life. -> `AGENTS.md`, rule 8.
- **SH: the bugs found in the original firmware do not matter in real life**, nothing goes to Prusa. Driver errors came from the weak 5 V of the MMU2S, the MMU3 does not have them; `Disable MMU`
  is not in the menu during a print; an MMU that stops answering ends in `COMMUNICATION ERROR`. Our fixes stay.
- **CEO: we build with the compiler Prusa uses**, ARM GNU 13.3.rel1. Their own 9.2.0 comes out of it with the very same program, only the icons get packed in another order.
  And 12 KB of flash for free, the C library of the one from Ubuntu is built for speed, not for size.
- **CEO: Czech stays in the firmware**, the same pair of languages as in the official Czech file. One language would be enough for SH, but the second one costs 0.7 KB of code and 6 KB of
  letters, the texts live in the external chip. So the update takes nothing away from a plain MINI and file names keep their háčky.
- **CEO: second independent review, only of what is new in `MMU3.2`.** The toolchange is right. Three mistakes in what happens without the MMU, all fixed: with nobody around the gears
  turned and the nozzle stayed hot forever, a filament stuck in the nozzle was taken for one that is gone, after `DISABLE MMU` the gears could grab the old filament.
- **SH: take J5 of the adapter from the xBuddy.** -> Pin order as its J6, proven on Prusa's photos: pin 1 is marked on the board and the colours of the cable fit the table. The lying
  version of the connector stays, the cable leaves sideways and SH got its exact pads from Molex.
- **SH: the sensor on the extruder is too complicated**, do it lean: few parts, easy to print. -> One printed part instead of two, no screw to buy instead of an M3x50, nothing on the
  extruder unscrewed instead of three screws. It wedges itself into the lower left corner, both its screws come from the original sensor.
- **CEO: the first drawing would have worked backwards.** The IR board has an inverter: light = filament on the MINI, not the other way round. Nobody has printed it. Wiring table and skill fixed.

## 2026-12-24

- **SH: J5 is the standing connector, as on the xBuddy, and the board is called Převaděč spojitosti.** -> 503154-1290 instead of the lying 503148-1290, the pin order stays, files renamed
  to `prevadec_spojitosti.*`. The pads come from the 30-pin sister of the same series. Laid over Prusa's photo of the xBuddy they fit within 0.1 mm, pin 1 included.
- **SH: route the board, as simple as possible**, from parts JLCPCB has, connectors where the cables want them, 5 V from the Buddy board instead of an own converter. -> Revision B. Three
  transistors instead of two chips, no converter, only common parts of JLCPCB except J5.
- **CEO: 5 V through the connector of the filament sensor (J9).** JP1 on the Buddy board is the same rail, but soldering on the printer is not for everybody. The sensor plugs into the adapter.
- **SH: a P-FET against swapped plus and minus, the 5 V pin of the MMU connector wired like on the xBuddy, 24 V from a jack or by wires from the Buddy board.** -> Q4; J5 pin 5, the only 5 V pin
  there; J2 or J10.
- **SH: versatile for later: solder bridges, test points, every pin with its name.** -> JP1 to JP3, TP1 to TP4, J11 with all pins of J23, and on PB5 either a 5 V input and output (J6) or a 24 V
  switch (J12). The places are empty.
- **SH: find professional skills for PCB design and use them, then let another model review the board.** -> two of them in `.claude/skills/`. The review: order after fixes. The worst find: JLCPCB would
  have mounted J5 the wrong way round, 24 V into the signals, and five more connectors turned. Now the placement file is computed from the pads of their library. The other finds are fixed too: more
  warnings on the board, no copper under the screws, 0.5 A for the switch instead of 1 A. Swapped wires at J10 cannot be caught on the board, the ground is common, that is what the fuse
  at the printer is for.
- **CEO: plain pin headers stay on J3, J7 and J8**, against the advice of the review. A keyed one fits only one kind of plug and nobody has the cables on the table yet. The names are on the board.
- **SH: the power wires of the MK3 cable end in M4 forks, the board has to take them under screws.** -> J4 and J10 are plated holes for M4, no terminal to buy. Revision C, 84 x 54 mm.
- **SH: where is the converter to 5 V, a linear one would heat.** -> There was never a linear one, only a stupid name `7805` at an empty place. Compared: 5 V of the printer, a
  switching converter from single parts, a module, a linear one with 2 W of heat with an old MMU. The printer stays the default, the converter from single parts
  has its place and its own order files.
- **SH: the whole 24 V goes through one tiny P-FET.** -> The narrow place is the fuse, on purpose. The transistor would get warmer by some 12 °C, but the spike from a live plug pushed into the
  jack is near its limit. Two side by side: a quarter of the heat in each, twice the reserve.
- **CEO: another model reviewed what is new in revision C.** No mistake in the copper, nine finds, all worked in. The worst: JP2 joined to 3.3 V without cutting it first would have sent 5 V into the
  printer and killed it. A resistor goes there now instead of a third pad, no blob of solder can do it any more. The rest: a 3 A diode for the converter, 0.7 A promised instead of 0.9, J10 further
  from the corner screw, clearer warnings on the board.
- **SH: the cables as simple as possible too.** One pack of Dupont wires for both, only the end for J23 gets a Molex housing. The board stays as it is: J1 takes Dupont wires as well.
- **SH: no crimping, and no 5 V cable when the board has a converter.** -> The version to order is now the one with its own 5 V: one cable less, the filament sensor stays where it is.
  The cable to J23 comes ready-made from LCSC, or half-ready from TME (wires with contacts on).
- **CEO: revision D.** The source of the 5 V is chosen by a resistor, R17 or R18, and JLC mounts the right one. Revision C wanted a cut and a drop of solder for the own 5 V.
- **SH: nothing gets ordered before SH has checked the board. The routing and the texts need another round, and what is optional has to stay empty.** -> Revision E, drawn from scratch. Every signal
  has its own straight column on the top, the bottom is one piece of ground with a few short links. Texts in one size, options in frames. What is mounted has numbers up to
  R9, Q5, D3 and J6, the options are above that and are not in the order files. Another model looked it over again: no mistake in the circuit, 15 finds,
  mostly tracks and texts. 12 fixed, 3 checked and left (the mark at J5, the size of the fuse, how the parts are turned).
- **SH: does an MMU3 need a 5 V converter when its power board has one?** -> No. The CEO recommended it by mistake, the cables of the MMU3 have no 5 V wire at all. The converter is an option for an
  older MMU now, one ready part with three legs instead of six.
- **SH: the transistors of the level shifter could live from the 5 V of the filament sensor.** -> They could, it is 2 mA. A Zener diode and a resistor make them from the 24 V and save the
  second cable to the printer. The way from the sensor connector stays possible: 5 V to J8, a drop of solder on JP1.
- **SH: draw the converter in after all.** -> Revision F, the one from single parts sits on every board, 0.7 A. The level shifter lives from it and an older MMU without its own power board too.
- **SH: the converter has to give 5.6 V, 0.6 V get lost on the MMU board. The net is called 5V6.** -> 5.66 V, with the tolerances of the parts 5.4 to 5.9 V. The power board of the MMU3 makes the same.
  The adjustable chip instead of the fixed one. The LEDs on J8 stand only 5.3 V, their pin gets a diode in the way.
- **SH: lights for 3.3 V from the printer, the converter, 24 V in and 24 V out.** -> D3, D4, D5, D7. The CEO added a red one, D6: it shines when plus and minus of the input are swapped.
- **SH: the test points of RS485 right at the connector.** -> Three small holes right behind the pins of J5, the third one is AC fault.
- **SH: colours of the wires of the original cable on the other side of J3, white and blue between the pins.** -> Between the pins on purpose: the cables of the MMU2S and of the MMU3 have white
  and blue one pin apart, the side of the plug is right for both.
- **SH: on the board stands Katoda Olomóc, as if it was the maker.** -> With a diode for a logo. Cajzli.
- **CEO: another model reviewed what is new in revision F.** No mistake in the circuit, four finds. Fixed: a track to the empty J8 was cutting the ground of the converter in two. Written down: three pins
  only for the LEDs. Left: the bigger capacitor of the datasheet is for 2 A, and a short on 5V6 makes the coil hot instead of blowing the fuse.
- **SH: add the new icons another agent made and check that they show.** -> Pull request 1, patch 0033. Two of the chosen ones had square corners, now they are round like the rest.
- **SH: the connector to the printer is J23 on this board too, the same as on the Buddy board.** -> Renamed on the board, in the schematic, the order files, the documents and the drawing of the cable. No `J1` any more.
- **SH: C1 belongs on the border of its two nets.** -> It does now, every leg in its own copper.
- **SH: the texts.** -> `SWAPPED` is `WRONG`. Katoda Olomóc is right under the name. The labels of the two MMU cables stand at the edge of the board, J3 and J5 next to the connectors. No text at J7 and
  at the test holes, the table is on the back. Still revision F, nobody has ordered it.
- **SH: a text on the bottom, so that somebody takes a photo with an AI and gets the wiring explained.** -> `SCAN WITH AI TO WIRE IT UP`, under it the question and the address of this repository.
  The README sends the lost ones straight to the wiring guide. Tried with a small AI that knew nothing and a blurred picture of the board: it read the address and was in the guide after two clicks.
  It forgot the two power wires of the MK3S+ cable, so now the guide says plug by plug what goes where. The next AI got everything right.
- **SH: the cable to J23 may come with all ten wires, SH picks 5 and 6 out by hand.** -> In the wiring guide. Ready-made cables from Molex (series 15136) were found only with 2 to 8 wires, not with ten.
- **SH: drew the board again in person**, tracks, places of the parts and the texts, in KiCad 10. -> Revision G. The 24 V got wider copper, from the jack to the fuse it has half the resistance. The parts stay the same.
  From now on the board file is the original: `make_pcb.py` is gone, `make_fab.py` only checks the board and makes the order files. The file as it came is one commit before the corrected one.
- **CEO: what had to be corrected in revision G.** One via belonged to a light instead of the ground, one stood 0.175 mm from a signal (0.2 is the rule). Two forgotten ends of tracks. The copper was
  filled before R17 moved, so R17 touched the ground. `BROWN`, `WHITE`, `BLUE` and `D1` were upside down. 14 vias made holes in the letters. The empty parts were not marked as empty. The project
  file had the limits of KiCad instead of those of JLCPCB. The circuit is the same, pad by pad.
- **SH: revision G2**, drawn in the schematic too: the light D3 and its resistor R7 changed places, lines join two lights with the names of their voltages, a few texts moved, more vias to the ground.
  -> Taken over, nothing else in the circuit changed. The CEO only moved three vias out of the letters. The schematic is drawn by hand from now on, so `make_schematic.py` is gone. What it used to guard,
  the pins of the connectors, is checked by `make_fab.py`.
- **CEO: the text for an AI tried again**, because the texts on the back changed. A small AI with a blurred photo got every cable right. It stumbled over `J6` in the table of the MK4 cable: on the xBuddy it is
  the MMU connector, on this board the 24 V input. The guide explains it now, the text on the board waits for SH.
- **SH: rewrite it.** -> The back says `XBUDDY J6 MK4/CORE` and `MMU CABLE   J5` now, still revision G2.
- **SH: D1, D2 and C3 have to be solderable by hand, and `MINI MMU` belongs before the revision on the front.** -> Their pads sat in the copper areas all around, now they are joined by bridges like the other
  parts. The ground pad of D2 is the biggest one, so its bridges are narrower (0.4 mm, gap 0.5 mm). Computed for a weak iron: 230 °C in 0.9 s, before not even in 8 s, an ordinary resistor needs 0.7 s.
  In use D2 gets 1.5 K warmer. What still sits in the copper (legs of Q4, Q5, U1, J5) warms up within a second. The coil L1 needs nothing, its legs hang on tracks only.
- **SH: `MINI MMU rev G2` lower, it was squeezed under the big name. The thermal relief stays as it is.** -> The line stands on one level with `KATODA OLOMÓC`, two ground vias made room for it.
- **SH: should the track from L1 to R13 be as wide as the one to J5?** -> No need, it stays 0.3 mm. Only 1.2 mA flows there, the converter watches its output through it. The power goes from L1 to C2 (1.2 mm)
  and on to J5 (0.8 mm). Tried with 0.8 mm: all checks pass, nothing gets better.
- **SH: the via at the ground pad of D2 is too close.** -> Its hole is 1.1 mm from the pad now, it was 0.4. The one at the 24 V pad of C3 was even closer, 0.2 mm, so it moved too, to 0.5.
- **SH: are D8, D9 and the transistors the right way round, and did anybody simulate it?** -> The diodes and all the other parts are right, checked pin by pin against the datasheets. D9 lets 5V6 through to `5V`.
  D8 blocks on purpose, it catches the kick of a fan; turned round it would be a short. Nobody had simulated anything, now there is `hardware/simulate_link.py`.
- **SH: motors used to spit into the UART of the MMU, the board has to stand it.** -> Revision G3: R5 1k, R6 220R, new R18, R19 and C4 to C7. The weak spot was the reset: with a motor
  wire tied along the whole cable the spike lasted 473 ns, and 400 ns reset the MMU. Now 35 ns, the original printer has 37. The RX of the printer is clean, before it was not: one wrong sample is enough
  for its UART to stop listening for a while.
- **CEO let another model judge the signal part from the bare netlist**, without telling it who thinks what. The transistors are right. It found one mistake of the CEO: with C5 straight at the connector
  the TX of the MMU gave 78 mA at every edge, 40 are allowed. R19 stands between them now, 34 mA.
- **SH: vias to the ground between the lines to Q1, Q2 and Q3 too.** -> Done. They and the ones SH put around RX and TX are the shield, nobody moves them.
- **SH: Q1 to Q3 all point the same way, RX and TX need opposite ones.** -> CEO: they stay. The source belongs to the lower voltage whichever way the data go. The one who sends pulls his side to the ground and that
  opens the transistor: the printer through the source, the MMU through the drain and the diode inside. Simulated turned round: Q3 lets 4.4 V into the printer instead of 3.3 V.
- **SH: and a real level shifter chip?** -> Not better. 5.5 V at most and our supply has 5.66 V. Simulated with the same noise it comes out the same as the transistors.

## 2026-12-25

- **SH: does it work with an MMU2S without the power board, fed by our 5.6 V, and with an MMU3 that makes its own?** -> CEO: yes for both, on a PC. The 5 V input of the MMU board is in the simulation now
  (wire, fuse, diode, 0.1 A) and the levels of its processor move with what is left: 5.0 V typical, 4.0 to 5.6 V when all parts are at their worst. No wrong message anywhere, with a motor along the cable
  either, the reset works. Our 5V6 and the power board of the MMU3 never meet, no cable joins them. The board stays as it is.
- **CEO: a condition for the MMU2S**: 3.0.4 inside. Tried in the simulator with an MMU that answers like the old 1.0.6, the printer says `MMU FW UPDATE NEEDED`.
- **SH: a shorter text for a wrong firmware of the MMU**: `MMU firmware 3.0.4 required. Connect MMU to a computer and flash it using PrusaSlicer.` -> In the firmware, Czech too.
- **SH: nobody can mix the cables up**, those of the MMU3 have another connector at the MMU. -> The guide says so.
- **SH: revision G4, Dragon Edition**: C8 100n on 5V6 against noise, C4 to C6 and the resistors around them in one row next to Q1 to Q3, 53 more vias to the ground, the 24 V from J6 to J2 also on the back, a new silkscreen
  with the dragon of Brno. -> Taken over, all checks pass, the simulated signals come out the same as in G3. The CEO only deleted two forgotten ends of a track at C8, 0.5 mm together.
  Letters of 0.7 mm are under the 1 mm JLCPCB recommends, `make_fab.py` takes it as a remark, not as a mistake.
- **SH: turn the colours of the QR code on the back.** -> It was white on dark, some phones refuse that. Now it is dark on a white plate, on the same place, 0.33 mm a module instead of 0.34, so that the light border
  round it fits. Read from the picture and from the gerber, not mirrored. Letters of 0.7 mm stay, SH is sure they print well. Still revision G4.
- **SH: small changes of the silkscreen in G4**: crosses at the pins 5 and 6 of J23 on the back, a lightning at `WRONG!!!`, texts and a few ground vias moved. -> Taken over, all checks pass, nothing corrected.
- **SH: 24V IN is green, WRONG is red, and both have the same resistor. Will one be too bright?** -> Both get about 2 mA from R11, the green one is some ten times brighter (computed from the datasheets, not measured).
  They never shine together. One resistor is on purpose: the two LEDs stand against each other and each keeps the 24 V the wrong way round off the other one, they stand only 5 V. **SH: leave them.** R11 stays 10k.
- **SH: the cable to J23 20 cm long, in one parcel with the boards.** -> The drawing says 200 mm instead of 300. LCSC makes the cable and ships it together with an order from JLCPCB, JLCPCB alone does not sell it.
- **SH: J7 stays without a header, its holes are test points for development.** -> It was never in the order files, the guide says so now.
- **SH: what would the output for addressable LEDs need, only in theory?** -> D9, Q6, R15 to R17 mounted by JLCPCB, J8 by hand, three pins: a mounted one has four and the fourth is 24 V.
  The firmware does not drive it yet. **SH: leave it out.** J8 and the parts around it stay empty.
- **SH: the same connector on both ends of the cable to J23.** -> Revision G5. J23 of the adapter is the one of the printer, Molex 55932-1010, instead of a JST XH. Pin 1 did not move, the lines run into the new pins,
  the name stands around the latch, everything else is G4. The JST was there because JLCPCB has the Molex out of stock: J23 gets soldered by hand or JLCPCB buys it. The cable has a wire on pin 8 too, so it is the same
  from both ends whichever way somebody counts the pins. No soldering and no crimping any more: two housings and eight wires with contacts on both ends.
- **SH: find a ready-made cable, best in one order with the boards.** -> There is none with ten pins, Molex ends at eight. LCSC makes one after our drawing and can send it in one parcel with the boards.
- **SH: a cable with one plug is fine too, the wires get soldered to the board.** -> The simplest and the fastest way: the wires go into J7, J23 of the board stays empty. The board does not change.
  Nobody sells such a cable with the right plug for sure, LCSC makes it after the second drawing.
- **SH: the wires get soldered to the board for good.** -> J23 of the adapter is not ordered, the files for JLCPCB are without it (`LEFT_OUT` in `make_fab.py`), its holes stay. One parcel with the cable only when the boards go
  to the warehouse of LCSC in Hong Kong, the CEO said "the same address" before and was wrong.

## 2026-12-26

- **SH: lights for the data of both sides, steady in peace and blinking when somebody talks, called `MINI DATA` and `MMU DATA`, next to the title of the board.** -> Revision G6, 15 small parts.
  `MMU DATA` stays dark without the cable or without power in the MMU, so it shows a connected MMU as well. A light straight on the line spoiled a third of the messages in the simulation, these two spoil none.
  Tracks, vias and parts of SH did not move, only the title and `KATODA OLOMÓC` went 2 mm to the left and the line next to them got shorter. SH will redo the silkscreen.
- **SH: a light for a blown fuse.** -> `24V OUT` is it: it hangs behind the fuse, `24V IN` in front of it. Nothing to add.
- **CEO: a mistake in the schematic of G5**: the note at J23 still said JST XH. Corrected.
- **SH: G6 is too complicated, it was meant to be simple.** -> Revision G7, drawn again from G5: a LED and a resistor for each side, four parts of kinds the board already has. Nothing of SH moved,
  the silkscreen neither. The drawback: they shine steadily, blinking of half a millisecond cannot be seen. **SH: they may shine less.** -> 4.7 kΩ.
- **CEO: a correction**: a light straight on the line spoiled the messages only on the receiving wires. On the sending ones, where it is now, it spoils nothing.
- **SH: measure what the lights do to the data and to the noise of motors and power cables.** -> In SPICE, with the lights and without them: 115200 and four times as much, a motor along the whole cable up to 160 V,
  a 24 V wire with up to 40 A, steps of up to 4 A in the common ground. The same number of wrong messages with them and without them in every case, none up to a 5 A wire and 2 A steps.
- **CEO: found on the way, older than the lights**: a power cable tied along the whole MMU cable pulls the reset of the MMU lower and for longer than on the original printer. One 100 Ω resistor between C6 and the cable
  makes it the same as there. Proposed to SH, not drawn. Until then: keep the cable of the MMU away from the cables of the bed and of the heater.
- **SH: no blinking from the firmware, it could break the communication.** -> The firmware does not touch the lights, PB5 stays free.
- **SH: the lights shall blink after all, but made by the board and not by the firmware, and the board shall be tidied up.** -> Each `DATA` light got a transistor, a capacitor and a few resistors. They may stay empty later.
- **SH: 100 Ω if it helps against the noise.** -> In the reset and in the RX of the MMU, right before the cable. In the simulation a 24 V wire along the whole cable holds the reset low for 0.12 µs instead of 3.7, as on the original printer.
- **SH: `24V OUT` under `24V IN`, the MMU connectors to the right, C1 to the jack, the 24 V lights apart.** -> All moved 5 mm together with their tracks, C1 stands at the jack.
- **SH: more order in it, and lights that are clear at first sight.** -> Revision G9: the four lights in one column at the left edge, two for the MINI and two for the MMU, with whole names. Q1 to Q3 and the row under them
  2 mm to the right with their tracks, J7 1.5 mm up, C8 into the 5.6 V right before J5, where the noise of the cable comes in.
- **SH: another colour instead of blue, a common one.** -> `MINI 3V3` yellow, `MMU 5V6` green, both `DATA` white.
- **SH: G9 goes to the repository.** -> SH goes on with it by hand. The next change starts from the file of SH.
- **SH: the 24 V for the MMU switched by transistors, set by solder pads at the edge of the board, transistors strong enough for proper currents.** -> Next revision, not drawn yet, waits for the file of SH.
  Q4 + Q5 (wrong polarity) and new Q9 + Q10 (switch) source to source on a new net `24V_MID`, one common gate, R8 from the gate to `24V_MID`. R9 from the gate to three pads: `ALWAYS ON` = GND, open;
  `WITH MINI` = drain of a new Q11 BSS138, its gate over a new R29 10k to +3V3, **joined from the factory**; `FW TRIG` = gate of Q11 to PB5, open. `ALWAYS ON` may be soldered on top of `WITH MINI`, it simply wins.
  Before the order: simulate the current at switching on, and change the first measurement in WIRING, without the printer the MMU has no 24 V then.
- **SH: draw the pads next to the lights, make room for them.** -> Revision G10. The title moved under J7, Q9 to Q11, C11, C12 and R29 are new, R8 and R9 have other values and places. No data track and no other part of SH moved.
- **CEO: the switch has to be slow.** Simulated: without C11 and C12 the empty capacitors of the MMU take over 30 A at the moment of switching on, with them 0.8 A.
- **SH: a switched supply may bring overcurrent errors.** -> There is no fast watchdog on this board that could go off by mistake, only the slow fuse F1. The MMU goes on once, together with the printer, the firmware does not touch it.
- **SH: C12 100 nF, so that the transistors take the whole peak?** -> They do already. 100 nF halves the peak but switching off gets hotter, 47 nF stays. The numbers: [docs/FAILURE_MODES.md](docs/FAILURE_MODES.md#current-at-switching-on).
- **SH: `WITH MINI` is the factory setting**, the MMU lives with the printer as on the MK3. The way of the MK4, switched by the firmware, stays prepared as `FW TRIG`.
- **SH: the failure modes belong to the documents.** -> [docs/FAILURE_MODES.md](docs/FAILURE_MODES.md). And Pepa Cajzl from Prague joins the team. He is made up and he has not finished anything yet.
- **SH: revision G13, placed, routed and labelled by hand.** Parts on one pitch and closer to where they belong, short tracks away from the edges, room around the 24 V connectors.
  The lights moved into the corners: MINI at J23, MMU at the pads and J3, 24 V at the jack and at the output. J8 stands further from +24 V. No part and no connection differs from G10 but the places.
- **CEO: what got corrected in it**: the front and the schematic said G12, the back G13, now all of them say G13. Three forgotten ends of tracks, half a millimetre at most, are gone.
  The via next to R20 had its hole in the pad and would drink the solder, it moved 0.3 mm to the right.
- **SH: letters keep their proportions, Arial never, big titles in Helvetica.** -> `make_fab.py` puts the true shapes of the letters into the order files, on a computer without the font too.
- **SH: the documents have to say that the wire colours at J3 are only for turning the plug the right way**, white and blue differ between the MMU2S and the MMU3. -> A warning in [docs/WIRING.md](docs/WIRING.md#2-mmu3).
- **SH: everybody tries this at their own risk, nobody here is liable for anything.** -> On top of the [README](README.md), a line in the wiring guide and at the board.
- **SH (2026-12-28): the power part has to be tougher against noise.** -> Revision G14. All four 24 V areas on both sides of the board, joined by vias, instead of tracks on the back. More ground vias, also around the signals.
  `MMU_ON` and the reset run a shorter way. Parts and connections as in G13. What it does to the noise nobody has simulated or measured.
- **CEO: what got corrected in it**: the bigger area `24V_MID` cut U1 off from +24 V, there would have been no 5.6 V and no talking to the MMU. Its left edge is back where G13 had it, 0.45 mm.
  The file started from the one before G13, so the corrections of G13 went in again. One 5.6 V via leading nowhere is gone.

## 2027-01-01

- **SH: a second firmware next to MINI_MMU with the improvements of the Bůža MK2.7, which SH approves item by item.** -> Branch `gui`, `MMU3.2g1`. `main` stays as it is,
  so the MMU can be tried and tuned without it. The Bůža MK2.7 repository is only read, never written to, and the GUI version is not called MK27.
- **SH: the display of MINI_MMU stands upright for ever.** -> Everything built for a display on its side stays out.
- **SH approved:** the font Bůža Sans, the faster start, the faster opening of a file, nothing painted twice, the fix of the message history, nothrow new, pictures of the G-codes
  in the file list, new home icons. Maybe later: menus on a held knob for files and filaments. Not: drying of the filament.
- **SH: nothing related to the MMU may change or break.** -> The MMU code is untouched. The whole simulator suite runs on both versions, side by side. Two MMU screens had to move:
  the title of an MMU error is 8 px longer, the capitals of the new font are wider, and the MMU question got the new dialog look.
- **SH: the home icons were blurred and their corners differed.** -> The 48x48 glyphs of the home screen style "Icons", pixel for pixel, on one tile shape.
- **SH: the icon of a dialog title stuck to the text.** -> As on the Bůža MK2.7: orange title, grey line, no icon.
- **SH: a second agent reviews everything, then it gets reworked.** -> Done, its findings fixed: the title of an MMU error aligned with the text again, a long word after a
  narrow one wraps, the pictures stop being read at once when a file is picked, the FatFs shortcut counts only whole long names, empty menu rows are painted.
