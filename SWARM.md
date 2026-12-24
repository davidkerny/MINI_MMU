# SWARM: how the hive works

One coordinator (the CEO) owns the result. Workers get a narrow brief, own their files and report
back. No worker edits a file somebody else owns; no worker pushes.

## Roles

| Role | Owns | Hired when |
|---|---|---|
| **CEO / coordinator** | `README`, `HANDOFF`, `MEETINGS`, `SWARM`, releases, all pushes | always |
| **Firmware** | `firmware/`, the upstream work tree | always (usually the coordinator) |
| **Hardware** | `hardware/` | schematic, BOM, part checks |
| **Archivist** | `docs/BUDDY_IO_BIBLE.md` | pinouts traced from the netlist and the firmware |
| **Inspector** | nothing, reads only | independent review; gets the artefact, never the author's conclusion |

## Rules that keep it cheap

1. Split by files, not by ideas. Two workers on one file is a pub brawl.
2. A brief contains: goal, inputs with paths, what is already ruled out, owned files, output format,
   how the result will be checked. If you cannot write it in 20 lines, do it yourself.
3. The coordinator verifies numbers and pinouts against the source before they land in `docs/`.
4. The Inspector is a fresh agent, best on another model. An author reviewing their own work finds only typos.
5. Long builds run in the background; nobody sits and stares at `ninja`.
6. **Token budget** (SH, 2026-12-21: "tokeny to žere solidně"): agents only for work that is truly
   separate; routine jobs (extraction, tables, formatting) go to a cheaper model; no debates between
   agents, one independent review per version and only of what is new in it. Work is ordered by
   value, so a usage window that ends early always leaves the most important thing pushed.

## Board

| Work | Who | State |
|---|---|---|
| Firmware | CEO | `MMU3.1` (alpha) released, `MMU3.2` in development |
| Independent firmware review | Inspector | `MMU3.1` done, 10 findings fixed; `MMU3.2` done, 3 findings fixed |
| Buddy I/O bible | Archivist | written, checked by the CEO |
| Adapter board | SH draws it in KiCad, CEO checks it and makes the order files | revision G2 ready, waits for the word of SH to order. C, E and F reviewed by the Inspector (another model); in G2 the circuit is the same, only a light and its resistor changed places |
| Filament sensor at the gears | CEO | drawn, waits for somebody with a 3D printer |
| Tests on a real printer | SH | wait for a printer with an MMU3 |
