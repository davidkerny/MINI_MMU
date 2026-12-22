# Flash: where the bytes went

**TL;DR:** the MMU costs 44 KB, the MINI had 31 KB. Accents nobody uses and chatty logs paid the difference. Prusa Connect and PrusaLink stay whole.

| Build of 9.2.0, English, the same compiler | Bytes of 916 480 | Free |
|---|---|---|
| as from Prusa | 884 268 | 32 212 |
| + MMU | 928 716 | **does not fit** by 12 236 |
| + MMU + savings below | 906 412 | 10 068 |

**Cut, only in the MMU build**

| What | Saves | You lose |
|---|---|---|
| accented letters of the languages that are not in the build | 16.0 KB | `ř` in a file name shows as `?` |
| log messages below a warning, except for the MMU | about 7 KB | nothing on the display |
| QR codes on error screens | 0.7 KB | spent at once on texts that say something |
| tool mapping, spool join, MMU update from the printer | never added, about 20 KB | made for a bigger display; the MMU is updated from PrusaSlicer |

**Could go next, if the tuning menu ever needs it**

| What | Saves about | You lose |
|---|---|---|
| metrics sent over the network | 6 KB | graphs for developers |
| printing over the USB cable | 5 KB | OctoPrint over USB |
| old OctoPrint API in PrusaLink | 2 KB | old slicers sending files |
| optimising for size when linking | 2 KB | nothing, but everything has to be tested again |

**Does not help:** shrinking the PrusaLink web page, pictures or translations. They live in another chip.

Numbers of the last table come from 9.1.0. Rule: at least 2 KB stay free, the rest is for tuning items.
