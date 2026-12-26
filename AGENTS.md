# AGENTS.md: rules of the house

Single source of truth for every AI agent (and any brave human) working here.
`CLAUDE.md` only imports this file. New session? Read `HANDOFF.md` first, this second,
the rest only when the task needs it.

## Mission

Make an **Original Prusa MINI+** drive an **MMU3** through the free connector J23 of its Buddy
board, without breaking anything the printer can do today.

1. Firmware: official Prusa-Firmware-Buddy + our patches -> `.bbf`
2. Electronics: adapter board (level shifter, 24 V -> 5 V, MK3 and MK4 MMU cables)
3. Slicer: importable PrusaSlicer profile
4. Knowledge: the Buddy board I/O documented well enough for any other project

## Hard rules

1. **Single-material printing never regresses.** MMU is off by default; every change sits behind
   `HAS_MMU2()` or its own CMake option; a stock MINI build with our patches must stay
   byte-identical to one without them (`firmware/check_stock_identical.sh`).
2. **Never touch:** bootloader, option bytes, OTP, the config EEPROM bus on J23 pins 5/6 (PB8/PB9),
   thermal protection limits.
3. **Never ship a placeholder.** ESP Wi-Fi images in a `.bbf` must be real ones
   (`tools/bbf_tool.py info` lists them; a 4096 B `uart_wifi.bin` is a fake).
4. **Say what was tested and where.** "Simulator", "PC" and "real printer" are three different words.
   Nothing is called tested on hardware until a human reports it.
5. **Measured beats guessed.** A number in the docs names its build configuration.
6. **No mirrors around blocked hosts.** Ask the stakeholder to allow the host.
7. Public repository: no e-mail addresses, tokens, serial numbers or anything personal. No word-for-word quotes of the stakeholder, only what was decided and why. No prices and no cost calculations.
8. **Nothing goes to Prusa without the stakeholder's OK**: no issues, no pull requests, no comments in their repositories. First show the stakeholder what the bug is about,
   which printers have it and what it does to a real print.

## Map

| Path | What |
|---|---|
| `firmware/patches/` | our changes as `git am` patches on top of the upstream tag in `firmware/UPSTREAM` |
| `firmware/VERSION` | number of our version in work, `MMU3.<n>` |
| `firmware/build.sh` | clone upstream, apply patches, build, pack, verify the `.bbf` |
| `firmware/release/` | released `.bbf` files + SHA-256 |
| `hardware/` | adapter board Převaděč spojitosti (KiCad, BOM, PDF), printed part of the filament sensor |
| `docs/` | deep docs: Buddy I/O bible, wiring, failure modes, flash diet, test report |
| `slicer/` | PrusaSlicer config bundle |
| `tools/` | `bbf_tool.py`, simulator harness, virtual MMU |
| `.claude/skills/` | skills, [list](.claude/skills/README.md): our know-how `prusa-buddy-firmware`, valid beyond this project, `pcb-style` for every board of SH, and two foreign ones for PCB design |

## Document system: one fact, one home

| File | Reader | Rule |
|---|---|---|
| `README.md` | the stakeholder, visitors | short, human, always true; no internals |
| `HANDOFF.md` | the next session | **rewritten**, never appended; one page: state, next step, commands, traps |
| `MEETINGS.md` | everybody | append-only: decisions with date, who and why; open questions on top |
| `SWARM.md` | the coordinating agent | who works on what, file ownership, ready-made briefs, review protocol |
| `CHANGELOG.md` | users | one section per released version |
| `docs/*.md` | whoever needs the depth | facts with a source; numbers with a configuration |
| skill | agents in other projects | only what is reusable outside this repository |

If two files say the same thing, delete one and link. Update `HANDOFF.md` before you stop,
not "later" (later is where knowledge goes to die).

## Style

- Repository language: **English with a Brno hantec accent**. A joke, a hantec word or a mild
  swear word is welcome in prose. Never in a pinout, a warning, a procedure step or a commit subject:
  there it has to be boring and exact. The house joke is Pepa Cajzl, an imaginary man from Prague. He is never a real person.
- Talk to the stakeholder in Czech. Short, no filler, tables over prose.
- Code follows upstream's `doc/contributing.md`. Commit subjects: English, imperative,
  `module: Do the thing`.

## Versions

- One number, one home: `firmware/VERSION`. The build, the changelog and the test report use it.
- Every change of the firmware = patch + line in `CHANGELOG.md` under that version + push, in one commit.
- After a release the number goes up **at once**. Two different firmwares never carry the same number.

## Firmware release checklist

- [ ] patches apply cleanly on the tag in `firmware/UPSTREAM`
- [ ] `check_stock_identical.sh` passes
- [ ] flash margin at least 2 KB, printed by the build
- [ ] upstream unit tests + our tests pass
- [ ] `firmware/test/check_texts.py`: every MMU error has a Czech text that fits the display
- [ ] simulator: boot, single-material scenario with MMU off, all MMU scenarios
- [ ] `bbf_tool.py info`: real ESP images, bootloader digest, printer type MINI
- [ ] `CHANGELOG.md`, `HANDOFF.md`, `docs/TEST_REPORT.md` updated, then `firmware/VERSION` + 1
