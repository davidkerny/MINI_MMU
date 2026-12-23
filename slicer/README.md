# PrusaSlicer profile for the MINI with the MMU3

**TL;DR:** PrusaSlicer → *File → Import → Import Config Bundle…* → [`MINI_MMU3.ini`](MINI_MMU3.ini) → pick the
printer **Original Prusa MINI & MINI+ MMU3 0.4 nozzle**. Done, go paint something in five colours.

**In every new project press `A` (Arrange).** Since 2.9 PrusaSlicer keeps the place of the purge tower in the project, not in the
profile, and starts with it behind the corner of a MINI bed.

| What | Where it comes from |
|---|---|
| Printer | the official *MINI & MINI+ Input Shaper* preset plus the MMU3 keys of the *MK3.5 MMU3* |
| Prints | the official `@MINIIS` ones (0.10 / 0.15 / 0.20 mm), the purge tower moved so it does not stand next to the bed like a lost tourist |
| Filaments | the official `@MMU` ones (temperatures, ramming, cooling moves) with the pressure advance of the MINI |

- The G-code says `M862.3 P "MINIMMU3"`. A MINI without our firmware (or with the MMU switched off) complains
  instead of printing five colours into one blob. That is on purpose.
- Plain single-material printing: keep using your old MINI profile, nothing changes there.
- The end G-code sends the filament back to the MMU (`M702`).

**First thing to tune on the real machine:** the filament tips. Ramming comes from the MK3.5, which has the extruder
sitting on the hotend; the MINI pushes through a Bowden tube, so it may want a bit less ramming or one more cooling move
(*Filament → Advanced → Toolchange parameters*). Ugly tip with a hair = more cooling moves, fat tip = lower temperature.

Making it again from a newer official bundle:

```bash
python3 make_bundle.py PrusaResearch.ini MINI_MMU3.ini && python3 test_bundle.py MINI_MMU3.ini /tmp/test.gcode
```

`test_bundle.py` slices a three-material part and checks the toolchanges, the printer checks and that nothing is out of
the bed. Passed with PrusaSlicer 2.9.4 and 2.7.2, presets PrusaResearch 2.5.18. The import itself clicked through in 2.9.4.
