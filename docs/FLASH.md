# Flash: where the bytes went

**TL;DR:** the MMU costs 47 KB, a MINI from Prusa has 43 KB free. Accents nobody uses and chatty logs make room for tuning. Prusa Connect, PrusaLink and Czech stay whole.

| Build of 9.2.0, English + Czech, compiler ARM GNU 13.3.rel1 like Prusa | Bytes of 916 480 | Free |
|---|---|---|
| from Prusa, without the MMU | 872 436 | 44 044 |
| + MMU | 920 728 | **does not fit** by 4 248 |
| + MMU + savings below | 902 984 | 13 496 |

**Cut, only in the MMU build**

| What | Saves | You lose |
|---|---|---|
| accented letters of the languages that are not in the build | 9.8 KB | `ß` or `ł` in a file name shows as `?`, `ř` does not |
| log messages below a warning, except for the MMU | about 7 KB | nothing on the display |
| QR codes on error screens | 0.7 KB | spent at once on texts that say something |
| tool mapping, spool join, MMU update from the printer | never added, about 20 KB | made for a bigger display; the MMU is updated from PrusaSlicer |

**Could go next, if the tuning menu ever needs it**

| What | Saves about | You lose |
|---|---|---|
| metrics sent over the network | 6 KB | graphs for developers |
| Czech | 7 KB, 6 of them are letters | Czech menus and `ř` in file names |
| printing over the USB cable | 5 KB | OctoPrint over USB |
| old OctoPrint API in PrusaLink | 2 KB | old slicers sending files |
| optimising for size when linking | 2 KB | nothing, but everything has to be tested again |

**Does not help:** shrinking the PrusaLink web page, pictures or translations. They live in another chip.

The compiler matters: with GCC from Ubuntu the same sources are 12 KB bigger, its C library is built for speed. The last table was measured on 9.1.0, except for Czech.
Rule: at least 2 KB stay free, the rest is for tuning items.
