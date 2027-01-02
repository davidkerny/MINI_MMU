# Every screen of the GUI version

**TL;DR:** everything the display of `MMU3.2g1` can show. Taken from the built release firmware (its debug info and the
menus compiled into it) and from its sources after the preprocessor, so only what the MINI build really has is here.
35 menus with 257 rows, the screens outside the menus, 15 jobs of the printer with their screens and 142 states,
23 warnings, 89 printer errors, 45 MMU errors, 53 message boxes.
MINI_MMU 3.2 has the same screens, with the old font, the old dialog titles and without the pictures in the file list.

Legend: → opens a screen, ↩ back, *switch* / *number* / *choice* = a setting, *shows* = a value, *does* = an action, *message box* = a note.
Rows a release never shows (the ones for developers) are in section 11, not in the tables.

## 1. Start and special screens

| Screen | When |
|---|---|
| `ScreenSplash` | every start: the logo and the progress of the start |
| `ScreenInitialLanguageSelection` | the first start, or after a factory reset |
| `ScreenPrinterTypeChanged` | the firmware of another printer ran before: a factory reset is needed |
| `ScreenPrinterSetup` | the first start: printer type and printhead, then *Done* (section 3) |
| `ScreenWelcome` | the first start: offers the setup |
| `ScreenInitialNetworkSetup` | the first start: the network wizard |
| `ScreenPrintReadiness` | the first start: is the printer ready to print |
| `ScreenMenuSTSWizard` | the first start: the calibrations one after another (section 3) |
| `ScreenHelpFWUpdate` | Info > Firmware Update: how to update the firmware |
| `ScreenCrashDump` | after a restart caused by a crash: save or forget the dump |
| `ScreenError` | red screen: a fatal error of the printer (section 7), with the code and `prusa.io/<code>` |
| `BSOD` | blue screen: a crash of the program itself (assert, hard fault, stack overflow, out of memory) |
| `ScreenSelftestInvalidState` | a selftest result in the memory makes no sense |

## 2. Home screen (`screen_home_data_t`) and the screens around it

| Tile or screen | Opens | Other states |
|---|---|---|
| Print | the file list of the USB stick (`screen_filebrowser_data_t`) | grey without a stick |
| Preheat | `ScreenPreheat`, the choice of a material | |
| Filament | `ScreenMenuFilament`, with the MMU on `ScreenMenuFilamentMMU` | |
| Control | `ScreenMenuControl` | |
| Settings | `ScreenMenuSettings` | |
| Info | `ScreenMenuInfo` | |
| `ScreenMoveZ` | hold the knob on a screen without a hold action of its own | |
| `screen_messages_data_t` | Tune > Message History: the last messages of the G-code (M117) and of the printer | |
| `ScreenMenuVersionInfo` | Info > Version Info: firmware, bootloader, board, serial number | |
| `ScreenPrusaLinkQRCode` | the QR code of PrusaLink | |

The header shows the name of the screen, USB, the network and the percent of a transfer. The footer shows what
*Settings > User Interface > Footer* says: nozzle, bed, filament, sensor, speed, Z and more.

## 3. Menus

Which rows a menu shows depends on the state: MMU on or off, USB stick in or out, printing or not. The *Note* column says when.

### ScreenMenuControl

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Set Ready | does | tells Connect that the printer is ready, only with Connect on |
| 2 | Temperature & Fans | → `ScreenMenuTemperatureAndFans` |  |
| 3 | Auto Home | does | G28 |
| 4 | Move Axis | → `ScreenMenuMove` |  |
| 5 | Disable Motors | does | M18 |
| 6 | Sheet Profile | choice |  |
| 7 | Live Adjust Z | → `ScreenLiveAdjustZ` |  |
| 8 | Loading Test | → list | only with the MMU on, one row per slot |
| 9 | Mesh Bed Leveling | does | G29 |
| 10 | Bed Level Correction | → `ScreenMenuBedLevelCorrection` |  |
| 11 | Calibrations & Tests | → `ScreenMenuSTSCalibrations` |  |

### ScreenMenuTemperatureAndFans

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Nozzle | number |  |
| 2 | Heatbed | number |  |
| 3 | Print Fan | number |  |
| 4 | Cooldown | does | not during a print |

### ScreenMenuMove

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Move X | number |  |
| 2 | Move Y | number |  |
| 3 | Move Z | number |  |
| 4 | Move E | number | only with a hot nozzle, else the row *Move E* below |
| 5 | Move E | shows | in place of *Move E* while the nozzle is cold |
| 6 | Cooldown | does |  |

### ScreenMenuBedLevelCorrection

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Left Side [um] | number |  |
| 2 | Right Side [um] | number |  |
| 3 | Front Side [um] | number |  |
| 4 | Rear Side [um] | number |  |
| 5 | Reset | does |  |

### ScreenMenuSTSCalibrations

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Fan Test | does | runs the test, section 5 |
| 2 | XY Axis Test | does | runs the test, section 5 |
| 3 | Z Axis Test | does | runs the test, section 5 |
| 4 | Heater Test | does | runs the test, section 5 |
| 5 | Filament Sensor Calibration | does | runs the test, section 5 |
| 6 | First Layer Calibration | does | runs the test, section 5 |

### ScreenMenuFilament

Opened from: the Filament tile while the MMU is off.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Loaded Filament | → `ScreenMenuVirtual` | Loaded Filament: with the MMU one row per slot, each opens the filament detail; without it the detail of the one filament |
| 2 | Load Filament | does | Load, section 5 |
| 3 | Unload Filament | does | Unload, section 5 |
| 4 | Change Filament | does | Change, section 5 |
| 5 | Purge Filament | does | Purge, section 5 |
| 6 | Manage Filaments | → `ScreenFilamentManagement` |  |

### ScreenMenuFilamentMMU

Opened from: the Filament tile while the MMU is on.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Loaded Filament | → `ScreenMenuVirtual` | Loaded Filament: with the MMU one row per slot, each opens the filament detail; without it the detail of the one filament |
| 2 | Preload To MMU | → `ScreenChangeAllFilaments` |  |
| 3 | Preload All | → `ScreenMenuMMUPreloadAll` |  |
| 4 | Load To Nozzle | → list of 5 rows | one row per slot |
| 5 | Unload Filament | does | M702, section 5 |
| 6 | Eject From MMU | → list | grey while the MMU is busy, one row per slot |
| 7 | Cut Filament | → list | grey without the cutter, one row per slot |
| 8 | Manage Filaments | → `ScreenFilamentManagement` |  |

### ScreenFilamentManagement

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Edit Filaments | → `ScreenFilamentManagementList` |  |
| 2 | Reorder Filaments | → `ScreenFilamentsReorder` |  |
| 3 | Enable Filaments | → `ScreenFilamentsVisibility` |  |

### ScreenFilamentDetail

Opened from: Filament > Manage Filaments > Edit Filaments, or Loaded Filament.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Short Name | → `DialogTextInput` |  |
| 2 | Visible | switch |  |
| 3 | Color | choice |  |
| 4 | Nozzle Temp | number |  |
| 5 | Preheat Temp | number |  |
| 6 | Bed Temp | number |  |
| 7 | Is Abrasive | switch |  |
| 8 | Is Flexible | switch |  |
| 9 | Customize / Confirm | does | a button: *Customize* for a loaded filament, *Confirm* for a new one |

### ScreenMenuSettings

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | User Interface | → `ScreenMenuUserInterface` |  |
| 2 | Printhead | → `ScreenToolheadDetail` |  |
| 3 | Filament Sensor | switch |  |
| 4 | Network | → `ScreenMenuNetwork` |  |
| 5 | MMU Unit | switch | the switch of the MMU |
| 6 | Cutter | switch | only with the MMU on |
| 7 | Language & Time | → `ScreenMenuLangAndTime` |  |
| 8 | Printer Functions | → `ScreenMenuPrinterFunctions` |  |
| 9 | Hardware | → `ScreenMenuHardware` |  |
| 10 | System | → `ScreenMenuSystem` |  |

### ScreenToolheadDetail

Opened from: Settings > Printhead.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Nozzle Diameter | number |  |
| 2 | Nozzle Hardened | switch |  |
| 3 | Nozzle High-flow | switch |  |
| 4 | Extruder Maintenance | message box | only with the MMU rework of the extruder set |

### ScreenToolheadDetailFS

Opened from: never in the release: its row is for developers.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | FS NINS Ref | number |  |
| 2 | FS INS Ref | number |  |

### ScreenMenuHardware

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Steel Sheets | → list of 8 rows | one row per sheet, each opens `SheetProfileMenuScreen` |
| 2 | MMU | → `ScreenMenuHwMmu` | always there in MINI_MMU, also with the MMU off |
| 3 | Input Shaper | → `ScreenMenuInputShaper` |  |

### SheetProfileMenuScreen

Opened from: Settings > Hardware > Steel Sheets, one per sheet.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Select | does |  |
| 2 | First Layer Calibration | does |  |
| 3 | Rename | does |  |
| 4 | Reset | does |  |
| 5 | Offset | shows | only when the menu shows it (see the note), only for a calibrated sheet |

### ScreenMenuHwMmu

Opened from: Settings > Hardware > MMU.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Front PTFE Length | number |  |
| 2 | Sensor-Gears | number |  |
| 3 | Gears-Nozzle | number |  |
| 4 | Idler StallGuard | number |  |
| 5 | Selector StallGuard | number |  |
| 6 | Restart and Home MMU | does | M709, restarts the MMU |

### ScreenMenuInputShaper

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | X-axis Filter | choice |  |
| 2 | X-axis Freq. | number |  |
| 3 | Y-axis Filter | choice |  |
| 4 | Y-axis Freq. | number |  |
| 5 | Restore Defaults | message box |  |

### ScreenMenuExperimentalSettings

Opened from: hold the knob in Settings or in Settings > Hardware.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Save and return | ↩ back | saves first |
| 1 | Z-axis length | number |  |
| 2 | Reset Z-length | does |  |
| 3 | Extruder steps per unit | number |  |
| 4 | Reset steps per unit | does |  |
| 5 | Extruder direction | switch |  |
| 6 | Reset directions | does |  |
| 7 | Serial Printing Screen | switch |  |

### ScreenMenuPrinterFunctions

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Stealth Mode | switch |  |
| 2 | Filament Autoloading | switch | the autoload of the filament sensor |
| 3 | Runout Reaction | switch |  |
| 4 | G-Code Checks | → list of 5 rows | Nozzle, Printer Model, Firmware Version, G-Code Level, Input Shaper: each a choice |
| 5 | Verify GCode | switch |  |
| 6 | Fan Check | switch |  |
| 7 | Crash Detection | switch |  |

### ScreenMenuUserInterface

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Footer | → `ScreenMenuVirtual` | Footer: Return, Item 1, Item 2, Item 3 (each a choice of what the footer shows), Reset |
| 2 | Sound Mode | switch |  |
| 3 | Sort Files | switch |  |
| 4 | Print Progress Screen | number |  |
| 5 | Menu Timeout | switch |  |
| 6 | For Filament Change, Preheat | switch |  |
| 7 | Ask Color On Load | switch |  |
| 8 | Sound Volume | number |  |

### ScreenMenuLangAndTime

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Language | → `ScreenMenuLanguages` |  |
| 2 | Time Zone Hour Offset | number |  |
| 3 | Time Zone Minute Offset | switch |  |
| 4 | Time Zone Summertime | switch |  |
| 5 | Time Format | switch |  |
| 6 | Time | shows |  |

### ScreenMenuLanguages

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | English | does | switches the language |
| 2 | Čeština | does | switches the language |

### ScreenMenuNetwork

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Active Interface | switch |  |
| 2 | Network Status | → `ScreenMenuNetworkStatus` |  |
| 3 | Wi-Fi | → `ScreenMenuWifiSettings` |  |
| 4 | Ethernet | → `ScreenMenuEthernetSettings` |  |
| 5 | Prusa Connect | → `ScreenMenuConnect` |  |
| 6 | PrusaLink | → `ScreenMenuPrusaLink` |  |
| 7 | Metrics & Log | → `ScreenMenuMetricsSettings` |  |

### ScreenMenuNetworkStatus

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Status | shows | only while Wi-Fi is the active network |
| 2 | Signal | shows | only while Wi-Fi is the active network |
| 3 | IP | shows |  |
| 4 | Gateway | shows |  |
| 5 | MAC | shows |  |
| 6 | Hostname | → `DialogTextInput` |  |
| 7 | DNS | shows |  |
| 8 | Hostname | shows | only with Connect on |
| 9 | Connect IP | shows | only with Connect on |
| 10 | Ping \| Loss | shows | a title row |
| 11 | Connect | shows | only with Connect on |
| 12 | Gateway | shows |  |
| 13 | DNS | shows |  |

### ScreenMenuWifiSettings

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Status | shows | only while Wi-Fi is the active network |
| 2 | Signal | shows | only while Wi-Fi is the active network |
| 3 | SSID | shows |  |
| 4 | Wi-Fi Wizard | → `ScreenNetworkSetup` |  |
| 5 | LAN | switch |  |
| 6 | IP | shows |  |
| 7 | Mask | shows |  |
| 8 | Gateway | shows |  |
| 9 | Hostname | → `DialogTextInput` |  |
| 10 | MAC | shows |  |

### ScreenMenuEthernetSettings

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | LAN | switch |  |
| 2 | IP | shows |  |
| 3 | Mask | shows |  |
| 4 | Gateway | shows |  |
| 5 | Hostname | → `DialogTextInput` |  |
| 6 | MAC | shows |  |

### ScreenMenuConnect

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Enabled | switch |  |
| 2 | Status | shows |  |
| 3 | Error | shows |  |
| 4 | Hostname | shows |  |
| 5 | Add Printer to Connect | → `DialogConnectRegister` |  |
| 6 | Load Settings | message box |  |

### ScreenMenuPrusaLink

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Enabled | switch |  |
| 2 | User | shows |  |
| 3 | Password | does | a title row |
| 4 | (the password) | shows |  |
| 5 | IP | shows |  |
| 6 | Hostname | → `DialogTextInput` |  |
| 7 | Generate Password | does |  |

### ScreenMenuMetricsSettings

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | What is this? | message box |  |
| 2 | Enable Metrics | switch |  |
| 3 | Host | → `DialogTextInput` |  |
| 4 | Metrics Port | number |  |
| 5 | Syslog Port | number |  |
| 6 | MAC | shows |  |
| 7 | Metrics List | → `ScreenMenuMetricsList` |  |

### ScreenMenuSystem

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Save Crash Dump | message box |  |
| 2 | Save Logs To File | switch |  |
| 3 | Load Settings From File | message box |  |
| 4 | Factory Reset | → `ScreenFactoryReset` |  |

### ScreenMenuInfo

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Print Statistics | → `ScreenMenuVirtual` | Print Statistics: Return, Fail Stats (opens `ScreenMenuFailStat`), X, Y and Z Axis Travel, Extruded Filament, MMU Filament Changes, Print Time |
| 2 | Network Status | → `ScreenMenuNetworkStatus` |  |
| 3 | Sensor Info | → `ScreenMenuSensorInfo` |  |
| 4 | Version Info | → `ScreenMenuVersionInfo` |  |
| 5 | Firmware Update | → `ScreenHelpFWUpdate` |  |

### ScreenMenuSensorInfo

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Filament Sensor | shows |  |
| 2 | M.I.N.D.A. | shows |  |
| 3 | MCU Temperature | shows |  |

### ScreenMenuFailStat

Opened from: Info > Print Statistics > Fail Stats.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Load Fails In Print | shows | only with the MMU on |
| 2 | Total Load Fails | shows | only with the MMU on |
| 3 | General Fails In Print | shows | only with the MMU on |
| 4 | Total General Fails | shows | only with the MMU on |

### ScreenMenuTune

Opened from: Tune on the printing screen.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Return | ↩ back |  |
| 1 | Live Adjust Z | → `ScreenLiveAdjustZ` |  |
| 2 | Filament Change | does | M600, the change dialog of section 5 |
| 3 | Cancel Object | → `ScreenCancelObjects` | only when the G-code names its objects |
| 4 | Print Speed | number |  |
| 5 | Nozzle | number |  |
| 6 | Heatbed | number |  |
| 7 | Print Fan | number |  |
| 8 | Temperature & Fans | → `ScreenMenuTemperatureAndFans` |  |
| 9 | Flow Factor | number |  |
| 10 | Flow Factors | → list of 5 rows | only with more than one enabled tool |
| 11 | Filament Sensor | switch | not with the MMU on |
| 12 | Input Shaper | → `ScreenMenuInputShaper` |  |
| 13 | Cutter | switch | only with the MMU on |
| 14 | User Interface | → `ScreenMenuUserInterface` |  |
| 15 | Network | → `ScreenMenuNetwork` |  |
| 16 | Printer Functions | → `ScreenMenuPrinterFunctions` |  |
| 17 | Language & Time | → `ScreenMenuLangAndTime` |  |
| 18 | Info | → `ScreenMenuInfo` |  |
| 19 | Message History | → `screen_messages_data_t` |  |

### ScreenPrinterSetup

Opened from: the first start, before the wizard, while the printer is not set up.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Printer Type | shows |  |
| 1 | Printhead | → `ScreenToolheadDetail` |  |
| 2 | Done | does |  |

### ScreenMenuSTSWizard

Opened from: the first start wizard.

| # | Row | What it is | Note |
|---|---|---|---|
| 0 | Fan Test | does | runs the test, section 5 |
| 1 | XY Axis Test | does | runs the test, section 5 |
| 2 | Z Axis Test | does | runs the test, section 5 |
| 3 | Heater Test | does | runs the test, section 5 |
| 4 | Filament Sensor Calibration | does | runs the test, section 5 |
| 5 | First Layer Calibration | does | runs the test, section 5 |
| 6 | Exit | ↩ back |  |

### Menus built while the firmware runs

| Screen | What it lists |
|---|---|
| `ScreenMenuVirtual` | a menu made of a table: Footer: Return, Item 1, Item 2, Item 3 (each a choice of what the footer shows), Reset; Print Statistics: Return, Fail Stats (opens `ScreenMenuFailStat`), X, Y and Z Axis Travel, Extruded Filament, MMU Filament Changes, Print Time; Loaded Filament: with the MMU one row per slot, each opens the filament detail; without it the detail of the one filament |
| `dialog_menu_virtual::Dialog` | the same as a dialog: a choice of a slot or a value over the current screen |
| `ScreenMenuMMUPreloadAll` | the five slots of the MMU, each preloads one (`WindowMenuMMUPreloadAll`) |
| `ScreenChangeAllFilaments` | Preload To MMU: for every slot *Don't change*, *Unload*, *Load* or *Change to*, then *Carry Out the Changes* (`MenuMultiFilamentChange`) |
| `ScreenFilamentManagementList` | every filament type, opens its detail (`WindowMenuFilamentManagementList`) |
| `ScreenFilamentsReorder` | the order of the filaments in the lists (`WindowMenuFilamentsReorder`) |
| `ScreenFilamentsVisibility` | which filaments show in Preheat and Load (`WindowMenuFilamentsVisibility`) |
| `ScreenFactoryReset` | what a factory reset deletes, then a question |
| `ScreenFactoryResetDetail` | the single items of a factory reset (`WindowMenuFactoryResetDetail`) |
| `ScreenCancelObjects` | the objects of the printed file, each can be cancelled (`WindowMenuCancelObject`) |
| `ScreenMenuMetricsList` | every metric, each can be switched (`WindowMenuMetricsList`) |
| `network_wizard::WindowMenuWifiScan` | the Wi-Fi networks around, in the network wizard |
| `dialog_text_input::DialogTextInput` | a keyboard on the screen: the name of a sheet, of a filament, a Wi-Fi password |

## 4. Screens of a print

| Screen | What |
|---|---|
| `screen_filebrowser_data_t` | the file list: folders, files with their 16x16 picture (GUI version), Return |
| `ScreenPrintPreview` | after a file is picked, see the states in section 5; the list of the checks of the file is `WindowMenuCompatibilityChecks` |
| `screen_printing_data_t` | the printing screen: name, progress, times, Tune, Pause, Stop. States: initial, printing, skippable operation, pausing, paused, resuming, aborting, reheating, stopped, printed. At the end **Print again** and **Home** |
| `screen_printing_serial_data_t` | printing over the USB cable (OctoPrint): Tune, Pause, Disconnect |
| `ScreenPrintingModel` | what both printing screens share |
| `DialogQuickPause` | a G-code paused the print and waits for the knob |
| `DialogSafetyTimer` | the heaters were switched off after a long pause |
| `ScreenCrashRecovery` | a crash of an axis during the print, see the states below |
| `ScreenLiveAdjustZ` | Live Adjust Z, from Tune or from Control |

## 5. Dialogs and their states

Each dialog belongs to one job of the printer (`ClientFSM`). Its state decides the text and the buttons.

| Job | Screen or dialog | What starts it |
|---|---|---|
| Load_unload | `ScreenFilamentChange` | Load, Unload, Change, Purge, M600, M701, M702, the runout, every toolchange and error of the MMU |
| Preheat | `ScreenPreheat` | Preheat, the material for Load (`WindowMenuPreheat`) |
| Selftest | `ScreenSelftest` | the calibrations and tests |
| FansSelftest | `ScreenFanSelftest` | M1978 |
| HeatersSelftest | `ScreenHeatersSelftest` | M1987 |
| SelftestFSensors | `ScreenSelftestFSensors` | Filament Sensor Calibration |
| NetworkSetup | `ScreenNetworkSetup` | the network wizard |
| PrintPreview | `ScreenPrintPreview` | a file picked for print |
| Printing | `screen_printing_data_t` | a print from the USB stick |
| Serial_printing | `screen_printing_serial_data_t` | a print over the USB cable |
| CrashRecovery | `ScreenCrashRecovery` | a crash of an axis |
| QuickPause | `DialogQuickPause` | M601 |
| Warning | `DialogWarning` | a warning, section 6 |
| SafetyTimer | `DialogSafetyTimer` | the heaters switched off after a long pause |
| Wait | `window_dlg_wait_t` | please wait |

The parts of `ScreenSelftest`: `SelftestFrametAxis` (XY and Z test), `ScreenSelftestTemp` (heater test), `SelftestFrameCalibZ` (Z calibration),
`SelftestFrameFirstLayerQuestions` and `SelftestFrameFirstLayer` (First Layer Calibration), `SelftestFrameRevisePrinterSetup` (a test failed:
is the printer set up right?), `ScreenSelftestInvalidState` (nothing fits).

**PhasesLoadUnload**, Load, unload, change and purge filament, M600, the runout, **all toolchanges and errors of the MMU**: initial, ChangingTool, Parking stoppable, Parking unstoppable, WaitingTemp stoppable, WaitingTemp unstoppable, Ramming stoppable, Ramming unstoppable, Unloading stoppable, Unloading unstoppable, IsFilamentUnloaded, FilamentNotInFS, ManualUnload continuable, ManualUnload uncontinuable, UserPush stoppable, UserPush unstoppable, MakeSureInserted stoppable, MakeSureInserted unstoppable, Inserting stoppable, Inserting unstoppable, IsFilamentInGear, Ejecting stoppable, Ejecting unstoppable, Loading stoppable, Loading unstoppable, LoadingToGears stoppable, LoadingToGears unstoppable, Purging stoppable, Purging unstoppable, AwaitingFilament stoppable, AwaitingFilament unstoppable, IsColor, IsColorPurge, Unparking, LoadFilamentIntoMMU, MMUDummyStartNoAttention, MMU EngagingIdler, MMU DisengagingIdler, MMU UnloadingToFinda, MMU UnloadingToPulley, MMU FeedingToFinda, MMU FeedingToBondtech, MMU FeedingToNozzle, MMU AvoidingGrind, MMU FinishingMoves, MMU ERRDisengagingIdler, MMU ERREngagingIdler, MMU ERRWaitingForUser, MMU ERRInternal, MMU ERRHelpingFilament, MMU ERRTMCFailed, MMU UnloadingFilament, MMU LoadingFilament, MMU SelectingFilamentSlot, MMU PreparingBlade, MMU PushingFilament, MMU PerformingCut, MMU ReturningSelector, MMU ParkingSelector, MMU EjectingFilament, MMU RetractingFromFinda, MMU Homing, MMU MovingSelector, MMU FeedingToFSensor, MMU HWTestBegin, MMU HWTestIdler, MMU HWTestSelector, MMU HWTestPulley, MMU HWTestCleanup, MMU HWTestExec, MMU HWTestDisplay, MMU ErrHwTestFailed.

**PhasesPreheat**, the choice of a material (Preheat, Load Filament): user temp selection.

**PhasesPrintPreview**, the file before the print starts: loading, download wait, main dialog, unfinished selftest, new firmware available, gcode incompatible warning, gcode incompatible fatal, filament incompatible warning, filament incompatible fatal, filament not inserted, mmu filament inserted, wrong filament, file error.

**PhasesCrashRecovery**, a crash of an axis: check X, check Y, home, home gcode interrupt, axis NOK, axis short, axis long, repeated crash, home fail.

**PhasesQuickPause**, M601 during a print: QuickPaused.

**PhasesWarning**, the warnings of section 6: Warning, ProbingFailed, FilamentSensorStuckHelp, FilamentSensorStuckHelpMMU, MetricsConfigChangePrompt.

**PhasesSelftest**, the calibrations and tests: CalibZ, Axis, Heaters, HeatersDisabledDialog, Heaters AskBedSheetAfterFail, FirstLayer mbl, FirstLayer print, FirstLayer filament known and not unsensed, FirstLayer filament not known or unsensed, FirstLayer calib, FirstLayer use val, FirstLayer start print, FirstLayer reprint, FirstLayer clean sheet, FirstLayer failed, RevisePrinterStatus ask revise, RevisePrinterStatus revise, RevisePrinterStatus ask retry.

**PhasesFansSelftest**, the test of the fans (M1978): test 100 percent, test 40 percent, results.

**PhasesHeatersSelftest**, the test of the heaters (M1987): heating, hotend fan failed dialog, ask bed sheet after fail.

**PhaseNetworkSetup**, the network wizard: init, ask switch to wifi, action select, wifi scan, wait for ini file, ask delete ini file, connecting finishable, connecting nonfinishable, connected, ask setup prusa connect, prusa conect setup, no interface error, connection error, help qr, finish.

**PhasesPrinting**, the printing screen: active.

**PhasesSerialPrinting**, printing over the USB cable: active.

The selftest states of the load cell, the dock and the tool offsets (printers with a load cell or a tool changer) are in the program too, but cannot come on the MINI.
`Selftest FSensors` (the test of the filament sensor) and `SafetyTimer`, `Wait` and `Printing` have no states of their own.

## 6. Warnings

A warning is a dialog over whatever is on the screen (`DialogWarning`), with the code and the text of the matching error in section 7.

`HotendFanError`, `PrintFanError`, `HeatersTimeout`, `HotendTempDiscrepancy`, `NozzleTimeout`, `FilamentLoadingTimeout`, `FilamentSensorStuckHelp`, `FilamentSensorStuckHelpMMU`, `MaintenanceWarningFails`, `MaintenanceWarningChanges`, `FilamentSensorsDisabled`, `USBFlashDiskError`, `USBDriveUnsupportedFileSystem`, `SelftestNotSuccessfullyCompleted`, `ActionSelftestRequired`, `HeatBreakThermistorFail`, `BuddyMCUMaxTemp`, `ProbingFailed`, `NotDownloaded`, `GcodeCorruption`, `GcodeCropped`, `MetricsConfigChangePrompt`, `AccelerometerCommunicationFailed`.

## 7. Errors of the printer

89 entries. *ERROR* = red screen or an MMU error screen, *WARNING* = a warning dialog, *USER_ACTION* = the printer waits for the user, *CONNECT* = Prusa Connect only.

| Code | Title | Type | Buttons | Text |
|---|---|---|---|---|
| 12113 `MECHANICAL_FILAMENT_SENSOR_STUCK_HELP` | FS Troubleshooting | ERROR | - | If the filament sensor is unresponsive, clean it from debris. Alternatively, you can disable it. |
| 12114 `MECHANICAL_FILAMENT_SENSOR_STUCK_HELP_MMU` | Fil. Sensor Troubleshooting | ERROR | - | If the filament sensor is unresponsive, clean it from debris. |
| 12115 `MECHANICAL_FILAMENT_SENSORS_DISABLED` | FSensors Disabled | ERROR | - | Filament sensors are disabled. Enable them manually after printing. |
| 12116 `MECHANICAL_MAINTENANCE_WARNING_FAILS` | MAINTENANCE FAILURE WARNING | WARNING | Continue | Several loads in a row have failed. Clean the gears of the extruder and check the PTFE tubes. More at prusa.io/mmu-care |
| 12117 `MECHANICAL_MAINTENANCE_WARNING_CHANGES` | MAINTENANCE WARNING | WARNING | Continue | Maintenance Reminder. Filament changes have reached 30k. Inspect and clean the extruder. Visit prusa.io/mmu-care |
| 12201 `TEMPERATURE_BED_PREHEAT_ERROR` | PREHEAT ERROR | ERROR | - | Check the heatbed heater & thermistor wiring for possible damage. |
| 12202 `TEMPERATURE_HOTEND_PREHEAT_ERROR` | PREHEAT ERROR | ERROR | - | Check the print head heater & thermistor wiring for possible damage. |
| 12203 `TEMPERATURE_BED_THERMAL_RUNAWAY` | THERMAL RUNAWAY | ERROR | - | Check the heatbed thermistor wiring for possible damage. |
| 12204 `TEMPERATURE_HOTEND_THERMAL_RUNAWAY` | THERMAL RUNAWAY | ERROR | - | Check the print head thermistor wiring for possible damage. |
| 12205 `TEMPERATURE_BED_MAXTEMP_ERROR` | MAXTEMP ERROR | ERROR | - | Check the heatbed thermistor wiring for possible damage. |
| 12206 `TEMPERATURE_HOTEND_MAXTEMP_ERROR` | MAXTEMP ERROR | ERROR | - | Check the print head thermistor wiring for possible damage. |
| 12207 `TEMPERATURE_BED_MINTEMP_ERROR` | MINTEMP ERROR | ERROR | - | Check the heatbed thermistor wiring for possible damage. |
| 12208 `TEMPERATURE_HOTEND_MINTEMP_ERROR` | MINTEMP ERROR | ERROR | - | Check the print head thermistor wiring for possible damage. |
| 12211 `TEMPERATURE_HEATBREAK_MINTEMP_ERR` | HEATBREAK MINTEMP ERROR | ERROR | - | Check the heatbreak thermistor wiring for possible damage. |
| 12212 `TEMPERATURE_HEATBREAK_MAXTEMP_ERR` | HEATBREAK MAXTEMP ERROR | ERROR | - | Check the heatbreak thermistor wiring for possible damage. |
| 12213 `TEMPERATURE_MCU_MAXTEMP_ERR` | MCU MAXTEMP ERROR | ERROR | - | MCU in %s is overheated. |
| 12301 `ELECTRO_HOMING_ERROR_Z` | HOMING ERROR Z | ERROR | - | SuperPINDA sensor is probably broken or disconnected, could not home Z-axis properly. |
| 12304 `ELECTRO_HOMING_ERROR_X` | HOMING ERROR X | ERROR | - | Failed to home the extruder in X-axis, make sure there is no obstacle on X-axis. |
| 12305 `ELECTRO_HOMING_ERROR_Y` | HOMING ERROR Y | ERROR | - | Failed to home the Y-axis, make sure there is no obstacle on Y-axis. |
| 12306 `ELECTRO_USB_HOST_OVERCURRENT` | USB PORT OVERCURRENT | ERROR | - | Overcurrent detected on USB port. |
| 12307 `ELECTRO_USB_DEVICE_OVERCURRENT` | USB DEVICE OVERCURRENT | ERROR | - | Overcurrent detected on the connected USB device, disconnect it. |
| 12308 `ELECTRO_NOZZLE_OVERCURRENT` | NOZZLE HEATER OVERCURRENT | ERROR | - | Overcurrent detected on nozzle heater. |
| 12310 `ELECTRO_MMU_OVERCURRENT` | MMU OVERCURRENT | ERROR | - | Overcurrent detected on the MMU port, disconnect the device. |
| 12311 `ELECTRO_I2C_TX_ERROR` | I2C SEND FAILED | ERROR | - | HAL detected an I2C error when sending data via I2C. |
| 12312 `ELECTRO_I2C_TX_BUSY` | I2C SEND BUSY | ERROR | - | HAL detected an I2C busy state when sending data via I2C. |
| 12313 `ELECTRO_I2C_TX_TIMEOUT` | I2C SEND TIMEOUT | ERROR | - | HAL detected an I2C timeout when sending data via I2C. |
| 12314 `ELECTRO_I2C_TX_UNDEFINED` | I2C SEND UNDEFINED | ERROR | - | HAL detected an I2C undefined error when sending data via I2C. |
| 12315 `ELECTRO_I2C_RX_ERROR` | I2C RECEIVE FAILED | ERROR | - | HAL detected an I2C error when receiving data via I2C. |
| 12316 `ELECTRO_I2C_RX_BUSY` | I2C RECEIVE BUSY | ERROR | - | HAL detected an I2C busy state when receiving data via I2C. |
| 12317 `ELECTRO_I2C_RX_TIMEOUT` | I2C RECEIVE TIMEOUT | ERROR | - | HAL detected an I2C timeout when receiving data via I2C. |
| 12318 `ELECTRO_I2C_RX_UNDEFINED` | I2C RECEIVE UNDEFINED | ERROR | - | HAL detected an I2C undefined error when receiving data via I2C. |
| 12323 `ELECTRO_ACCELEROMETER_COMMUNICATION_FAILED` | ACCELEROMETER COMMUNICATION FAILED | ERROR | - | The accelerometer is not responding. Check the wiring and retry. |
| 12401 `CONNECT_CONNECT_REGISTRATION_FAILED` | CONNECT REGISTRATION FAILED | ERROR | - | Registration to Prusa Connect failed due to: |
| 12403 `CONNECT_GCODE_METRICS_CONFIG_CHANGE` | G-CODE METRICS CONFIG CHANGE | ERROR | - | Gcode is trying to change metrics configuration.  Allow the changes? |
| 12405 `CONNECT_OPENPRINTTAG_CANNOT_TRACK` | OPENPRINTTAG CANNOT TRACK | ERROR | - | The OpenPrintTag does not allow filament usage tracking. Filament consumption will not be saved. |
| 12406 `CONNECT_OPENPRINTTAG_USAGE_WRITE_FAILED` | OPENPRINTTAG WRITE FAILED | ERROR | - | Failed to write usage data to OpenPrintTag. Make sure it has not been removed from the reader. |
| 12510 `SYSTEM_EMERGENCY_STOP` | EMERGENCY STOP | ERROR | - | Emergency stop invoked by G-code (M112). |
| 12530 `SYSTEM_MARLIN_CLIENT_SERVER_REQUEST_TIMEOUT` | MARLIN REQUEST TIMEOUT | ERROR | - | Marlin client could not send message to Marlin server and timeout was reached. |
| 12531 `SYSTEM_BBF_ALLOCATION_FAILED` | BBF ALLOCATION FAILED | ERROR | - | Space allocation for firmware BBF file failed. Repeat the action or try another USB drive. |
| 12532 `SYSTEM_BBF_INIT_FAILED` | BBF INITIALIZATION FAILED | ERROR | - | BBF initialization failed, repeat the action or try another USB drive. |
| 12534 `SYSTEM_GCODE_CORRUPTION` | Gcode Corruption | ERROR | - | Gcode on the USB drive is corrupt. Fix manually before resuming. |
| 12535 `SYSTEM_GCODE_CROPPED` | Gcode Cropped | ERROR | - | G-code command was too long and did not fit in the internal buffers. As a result, it may have been executed incorrectly. |
| 12537 `SYSTEM_ACTION_SELFTEST_REQUIRED` | SELFTEST NOT PASSED | ERROR | - | The previous tests must be completed before this one. |
| 12538 `SYSTEM_INTERNAL_ERROR` | FIRMWARE CRASHED | ERROR | - | Restart the printer, the print is lost. Does it happen again? Settings > System > Save Crash Dump, then send the file with a description to github.com/davidkerny/MINI_MMU |
| 12601 `BOOTLOADER_UNKNOWN_ERROR_CODE` | ERROR WITHOUT TEXT | ERROR | - | This firmware has no text for this error. Write its number to github.com/davidkerny/ MINI_MMU |
| 12602 `BOOTLOADER_USB_NOT_CONNECTED` | USB FLASH DRIVE NOT CONNECTED | ERROR | - | USB drive not connected! Please insert a USB drive with a valid firmware file. |
| 12603 `BOOTLOADER_INVALID_FW_SIZE_ON_USB` | INVALID FW SIZE ON USB FLASH DRIVE | ERROR | - | Firmware file has invalid size! Check the file on the USB drive and try again. |
| 12604 `BOOTLOADER_NO_FW_ON_USB` | NO FW ON USB FLASH DRIVE | ERROR | - | Firmware file missing in the USB flash! |
| 12605 `BOOTLOADER_FLASH_ERASE_ERROR` | FLASH ERASE ERROR | ERROR | - | Error erasing  flash! Restart the printer and try again. |
| 12606 `BOOTLOADER_SIGNATURE_VERIFICATION_FAILED` | IMPOSTER! FAKE SIGNATURE | ERROR | - | Firmware signature verification failed! Only official signed firmware can be flashed. |
| 12607 `BOOTLOADER_HASH_VERIFICATION_FAILED` | HASH VERIFICATION FAILED | ERROR | - | Firmware hash verification failed! Firmware file is damaged. Try downloading and copying it onto the USB drive again. |
| 12608 `BOOTLOADER_FW_IN_INTERNAL_FLASH_CORRUPTED` | FW IN INTERNAL FLASH CORRUPTED | ERROR | - | Firmware in the internal flash corrupted! Please reflash the firmware. |
| 12609 `BOOTLOADER_HW_VERSION_ERR` | FIRMWARExPRINTER MISMATCH | ERROR | - | Firmware and hardware versions do not match. Make sure you have the right firmware file for your printer. |
| 12610 `BOOTLOADER_UNSUPPORTED_PRINTER_TYPE` | UNSUPPORTED PRINTER MODEL | ERROR | - | Firmware/printer types do not match. Make sure you have the right firmware file for your printer model. |
| 12611 `BOOTLOADER_UNSUPPORTED_PRINTER_VERSION` | UNSUPPORTED BUDDY FW | ERROR | - | Firmware/printer versions do not match! You are trying to flash FW meant for other revision of the Buddy board. |
| 12612 `BOOTLOADER_NO_FW_IN_INTERNAL_FLASH` | FIRMWARE MISSING | ERROR | - | No firmware found in the internal flash! Please flash firmware first! |
| 12613 `BOOTLOADER_FILE_SYSTEM_ERROR` | USB FLASH ERROR | ERROR | - | File system error! Try a different USB drive or format the drive with FAT32 filesystem (all  data will be lost)! |
| 12614 `BOOTLOADER_UNSUPPORTED_BBF_VERSION` | UNSUPPORTED FIRMWARE BBF FILE | ERROR | - | USB flash drive contains unsupported firmware BBF file. |
| 12615 `BOOTLOADER_BT_EXTRUDER_NOT_DETECTED` | EXTRUDER NOT DETECTED | ERROR | - | Unable to verify the extruder type, check the wiring and connectors. |
| 12703 `WARNING_USB_DRIVE_UNSUPPORTED_FILE_SYSTEM` | Unknown file system | ERROR | - | Use a different USB drive or reformat this one to the supported FAT32 file system. |
| 12801 `CONNECT_UNFINISHED_SELFTEST` | Warning | CONNECT | - | Please complete Calibrations & Tests before using the printer. |
| 12802 `CONNECT_PRINT_PREVIEW_NEW_FW` | Recommendation | CONNECT | - | New FW available |
| 12803 `CONNECT_PRINT_PREVIEW_WRONG_PRINTER` | Warning | CONNECT | - | The G-code isn't fully compatible |
| 12804 `CONNECT_PRINT_PREVIEW_NO_FILAMENT` | Warning | CONNECT | - | Filament not detected. Load filament now? Select NO to cancel the print. Select DISABLE FS to disable the filament sensor and continue print. |
| 12805 `CONNECT_PRINT_PREVIEW_WRONG_FILAMENT` | Warning | CONNECT | - | This G-code was set up for another filament type. |
| 12806 `CONNECT_PRINT_PREVIEW_MMU_FILAMENT_INSERTED` | Warning | CONNECT | - | Filament detected. Unload filament now? Select NO to start the print with the currently loaded filament. |
| 12807 `CONNECT_PRINT_PREVIEW_FILE_ERROR` | File error | CONNECT | - | File error |
| 12808 `CONNECT_POWER_PANIC_COLD_BED` | Warning | CONNECT | - | The heatbed cooled down during the power outage, printed object might have detached. Inspect it before continuing. |
| 12809 `CONNECT_CRASH_RECOVERY_AXIS_LONG` | CRASH DETECTED | CONNECT | - | Length of an axis is too long. Motor current is too low, probably. Retry check, pause or resume the print? |
| 12810 `CONNECT_CRASH_RECOVERY_AXIS_SHORT` | CRASH DETECTED | CONNECT | - | Length of an axis is too short. There's an obstacle or bearing issue. Retry check, pause or resume the print? |
| 12811 `CONNECT_CRASH_RECOVERY_REPEATED_CRASH` | CRASH DETECTED | CONNECT | - | Repeated collision has been detected. Do you want to resume or pause the print? |
| 12812 `CONNECT_CRASH_RECOVERY_HOME_FAIL` | CRASH DETECTED | CONNECT | - | Unable to home the printer. Do you want to try again? |
| 12815 `CONNECT_MMU_LOAD_UNLOAD_ERROR` | MMU Error | CONNECT | - | Waiting for user input |
| 12816 `CONNECT_PRINT_FAN_ERROR` | Warning | CONNECT | - | Print fan not spinning. Check it for possible debris, then inspect the wiring. |
| 12817 `CONNECT_HEATERS_TIMEOUT` | Warning | CONNECT | - | Heating disabled due to 30 minutes of inactivity. |
| 12818 `CONNECT_HOTEND_TEMP_DISCREPANCY` | Warning | CONNECT | - | Measured temperature is not matching expected value. Check the thermistor is in contact with hotend. In case of damage, replace it. |
| 12819 `CONNECT_NOZZLE_TIMEOUT` | Warning | CONNECT | - | Heating disabled due to 30 minutes of inactivity. |
| 12820 `CONNECT_STEPPERS_TIMEOUT` | Warning | CONNECT | - | Steppers disabled due to inactivity. |
| 12821 `CONNECT_USB_FLASH_DISK_ERROR` | Warning | CONNECT | - | USB drive or file error, the print is now paused. Reconnect the drive. |
| 12822 `CONNECT_HEATBREAK_THERMISTOR_FAIL` | Warning | CONNECT | - | Heatbreak thermistor is disconnected. Inspect the wiring. |
| 12824 `CONNECT_NOT_DOWNLOADED` | Warning | CONNECT | - | G-Code transfer running too slow. Check your network for issues or use different USB drive. Press Continue to resume printing. |
| 12825 `CONNECT_BUDDY_MCU_MAX_TEMP` | Warning | CONNECT | - | MCU in Buddy is overheated, likely due to exceeding the printer's operating temperature. Prevent overheating for optimal performance. |
| 12828 `CONNECT_HOTEND_FAN_ERROR` | Warning | CONNECT | - | Hotend fan not spinning. Check it for possible debris, then inspect the wiring. |
| 12829 `CONNECT_FILAMENT_RUNOUT` | Replace filament | CONNECT | - | Please replace filament. |
| 12833 `CONNECT_PROBING_FAILED` | Warning | CONNECT | - | Bed leveling failed. Try again? |
| 12835 `CONNECT_QUICK_PAUSE` | Quick Pause | CONNECT | - | Waiting for the user. Press \"Resume\" once the printer is ready. |
| 12836 `CONNECT_FILAMENT_LOADING_TIMEOUT` | Loading Timeout | CONNECT | - | Filament loading timed out. |
| 12848 `CONNECT_UNTRUSTED_IDENTITY` | UNTRUSTED IDENTITY | CONNECT | - | G-Code signed by an identity not trusted by this printer. Do you want to save identity as trusted?  Identity name: %s Identity key hash: %s |
| 12854 `CONNECT_FILAMENT_INCOMPATIBLE` | Incompatible filament | CONNECT | - | The filament is not compatible with the current printer hardware setup. |

## 8. Errors of the MMU

45 entries. *ERROR* = red screen or an MMU error screen, *WARNING* = a warning dialog, *USER_ACTION* = the printer waits for the user, *CONNECT* = Prusa Connect only.

| Code | Title | Type | Buttons | Text |
|---|---|---|---|---|
| 4101 `MECHANICAL_FINDA_DIDNT_TRIGGER` | FINDA DIDNT TRIGGER | WARNING | Retry | FINDA didn't trigger while loading the filament. Ensure the filament can move and FINDA works. |
| 4102 `MECHANICAL_FINDA_FILAMENT_STUCK` | FINDA FILAM. STUCK | WARNING | Retry | FINDA didn't switch off while unloading filament. Try unloading manually. Ensure filament can move and FINDA works. |
| 4103 `MECHANICAL_FSENSOR_DIDNT_TRIGGER` | FSENSOR DIDNT TRIGG. | WARNING | Retry | The filament has not reached the filament sensor. Is the PTFE tube free and connected? Does the sensor work? If so, raise Front PTFE Length in Settings > Hardware > MMU. |
| 4104 `MECHANICAL_FSENSOR_FILAMENT_STUCK` | FSENSOR FIL. STUCK | WARNING | Retry | The filament sensor still sees a filament. Heat the nozzle, pull it out by hand and press Retry. Nothing there? Adjust the sensor. Does it happen often? Check Gears-Nozzle in Settings > Hardware > MMU. |
| 4105 `MECHANICAL_PULLEY_CANNOT_MOVE` | PULLEY CANNOT MOVE | WARNING | Retry | Pulley motor stalled. Ensure the pulley can move and check the wiring. |
| 4106 `MECHANICAL_FSENSOR_TOO_EARLY` | FSENSOR TOO EARLY | WARNING | Retry | The filament sensor turned on too soon. A piece of filament is left in the PTFE tube or in the sensor. If not, lower Front PTFE Length in Settings > Hardware > MMU. |
| 4107 `MECHANICAL_INSPECT_FINDA` | INSPECT FINDA | WARNING | Retry | Selector can't move due to FINDA detecting a filament. Make sure no filament is in Selector and FINDA works properly. |
| 4108 `MECHANICAL_LOAD_TO_EXTRUDER_FAILED` | LOAD TO EXTR. FAILED | WARNING | Continue | The filament has not got from the extruder gears to the hotend. Cut off its tip, clean the gears and the PTFE tube. Happens often? Check Gears-Nozzle in Settings > Hardware > MMU. |
| 4115 `MECHANICAL_SELECTOR_CANNOT_HOME` | SELECTOR CANNOT HOME | WARNING | Retry | The Selector has not found its end. Remove whatever blocks it, a filament sticking out most often. Nothing there? Change Selector StallGuard in Settings > Hardware > MMU by 1. |
| 4116 `MECHANICAL_SELECTOR_CANNOT_MOVE` | SELECTOR CANNOT MOVE | WARNING | Retry | The Selector got stuck on its way. Remove whatever blocks it, a filament sticking out most often. Nothing there? Change Selector StallGuard in Settings > Hardware > MMU by 1. |
| 4125 `MECHANICAL_IDLER_CANNOT_HOME` | IDLER CANNOT HOME | WARNING | Retry | The Idler has not found its end. Remove whatever blocks it. Nothing there? Change Idler StallGuard in Settings > Hardware > MMU by 1, the right value depends on the MMU power supply. |
| 4126 `MECHANICAL_IDLER_CANNOT_MOVE` | IDLER CANNOT MOVE | WARNING | Retry | The Idler got stuck on its way. Remove whatever blocks it. Nothing there? Change Idler StallGuard in Settings > Hardware > MMU by 1, the right value depends on the MMU power supply. |
| 4201 `TEMPERATURE_WARNING_TMC_PULLEY_TOO_HOT` | WARNING TMC TOO HOT | ERROR | Continue, ResetMMU | TMC driver for the Pulley motor is almost overheating. Make sure there is sufficient airflow near the MMU board. |
| 4211 `TEMPERATURE_WARNING_TMC_SELECTOR_TOO_HOT` | WARNING TMC TOO HOT | ERROR | Continue, ResetMMU | TMC driver for the Selector motor is almost overheating. Make sure there is sufficient airflow near the MMU board. |
| 4221 `TEMPERATURE_WARNING_TMC_IDLER_TOO_HOT` | WARNING TMC TOO HOT | ERROR | Continue, ResetMMU | TMC driver for the Idler motor is almost overheating. Make sure there is sufficient airflow near the MMU board. |
| 4202 `TEMPERATURE_TMC_PULLEY_OVERHEAT_ERROR` | TMC OVERHEAT ERROR | ERROR | ResetMMU | TMC driver for the Pulley motor is overheated. Cool down the MMU board and reset MMU. |
| 4212 `TEMPERATURE_TMC_SELECTOR_OVERHEAT_ERROR` | TMC OVERHEAT ERROR | ERROR | ResetMMU | TMC driver for the Selector motor is overheated. Cool down the MMU board and reset MMU. |
| 4222 `TEMPERATURE_TMC_IDLER_OVERHEAT_ERROR` | TMC OVERHEAT ERROR | ERROR | ResetMMU | TMC driver for the Idler motor is overheated. Cool down the MMU board and reset MMU. |
| 4301 `ELECTRO_TMC_PULLEY_DRIVER_ERROR` | TMC DRIVER ERROR | ERROR | ResetMMU | Driver of the Pulley motor does not answer. Does the MMU get 24 V? Check its supply and fuse, then restart the MMU. No change: the MMU board is broken. |
| 4311 `ELECTRO_TMC_SELECTOR_DRIVER_ERROR` | TMC DRIVER ERROR | ERROR | ResetMMU | Driver of the Selector motor does not answer. Does the MMU get 24 V? Check its supply and fuse, then restart the MMU. No change: the MMU board is broken. |
| 4321 `ELECTRO_TMC_IDLER_DRIVER_ERROR` | TMC DRIVER ERROR | ERROR | ResetMMU | Driver of the Idler motor does not answer. Does the MMU get 24 V? Check its supply and fuse, then restart the MMU. No change: the MMU board is broken. |
| 4302 `ELECTRO_TMC_PULLEY_DRIVER_RESET` | TMC DRIVER RESET | ERROR | ResetMMU | The driver of the Pulley motor has restarted, 24 V dropped for a moment most likely. Check the supply, its fuse and the power wires of the MMU. |
| 4312 `ELECTRO_TMC_SELECTOR_DRIVER_RESET` | TMC DRIVER RESET | ERROR | ResetMMU | The driver of the Selector motor has restarted, 24 V dropped for a moment most likely. Check the supply, its fuse and the power wires of the MMU. |
| 4322 `ELECTRO_TMC_IDLER_DRIVER_RESET` | TMC DRIVER RESET | ERROR | ResetMMU | The driver of the Idler motor has restarted, 24 V dropped for a moment most likely. Check the supply, its fuse and the power wires of the MMU. |
| 4303 `ELECTRO_TMC_PULLEY_UNDERVOLTAGE_ERROR` | TMC UNDERVOLTAGE ERR | ERROR | ResetMMU | 24 V of the MMU dropped while the Pulley motor was running. Check the supply, its fuse and the power wires of the MMU. |
| 4313 `ELECTRO_TMC_SELECTOR_UNDERVOLTAGE_ERROR` | TMC UNDERVOLTAGE ERR | ERROR | ResetMMU | 24 V of the MMU dropped while the Selector motor was running. Check the supply, its fuse and the power wires of the MMU. |
| 4323 `ELECTRO_TMC_IDLER_UNDERVOLTAGE_ERROR` | TMC UNDERVOLTAGE ERR | ERROR | ResetMMU | 24 V of the MMU dropped while the Idler motor was running. Check the supply, its fuse and the power wires of the MMU. |
| 4304 `ELECTRO_TMC_PULLEY_DRIVER_SHORTED` | TMC DRIVER SHORTED | ERROR | ResetMMU | Short circuit on the Pulley motor. Switch the MMU off, check the cable and the connector of the motor. No change with another motor: the MMU board is broken. |
| 4314 `ELECTRO_TMC_SELECTOR_DRIVER_SHORTED` | TMC DRIVER SHORTED | ERROR | ResetMMU | Short circuit on the Selector motor. Switch the MMU off, check the cable and the connector of the motor. No change with another motor: the MMU board is broken. |
| 4324 `ELECTRO_TMC_IDLER_DRIVER_SHORTED` | TMC DRIVER SHORTED | ERROR | ResetMMU | Short circuit on the Idler motor. Switch the MMU off, check the cable and the connector of the motor. No change with another motor: the MMU board is broken. |
| 4305 `ELECTRO_MMU_PULLEY_SELFTEST_FAILED` | MMU SELFTEST FAILED | ERROR | ResetMMU | The driver of the Pulley motor has failed its test. Check 24 V and the motor cable, restart the MMU. No change: the MMU board is broken. |
| 4315 `ELECTRO_MMU_SELECTOR_SELFTEST_FAILED` | MMU SELFTEST FAILED | ERROR | ResetMMU | The driver of the Selector motor has failed its test. Check 24 V and the motor cable, restart the MMU. No change: the MMU board is broken. |
| 4325 `ELECTRO_MMU_IDLER_SELFTEST_FAILED` | MMU SELFTEST FAILED | ERROR | ResetMMU | The driver of the Idler motor has failed its test. Check 24 V and the motor cable, restart the MMU. No change: the MMU board is broken. |
| 4306 `ELECTRO_MCU_POWER_ERROR` | MMU MCU ERROR | ERROR | ResetMMU | The MMU has a problem with its power. Check 24 V, 5 V and all connectors between the adapter and the MMU. |
| 4307 `ELECTRO_MCU_UNDERVOLTAGE_VCC` | MMU MCU UNDERPOWER | ERROR | ResetMMU | 5 V of the MMU is too low. Check the adapter board and the connectors between it and the MMU. |
| 4401 `CONNECT_MMU_NOT_RESPONDING` | MMU NOT RESPONDING | ERROR | ResetMMU, DisableMMU | 1. No LED on the MMU shines? Check 24 V and the fuse. 2. Is the cable in J23 fully in? 3. TX goes to RX and RX to TX. The print goes on once the MMU answers. |
| 4402 `CONNECT_COMMUNICATION_ERROR` | COMMUNICATION ERROR | ERROR | ResetMMU, DisableMMU | The MMU answers, but it makes no sense. Check the ground wire and the level shifter, keep the cable away from motor wires. The MMU needs firmware 3.0.4. |
| 4501 `SYSTEM_FILAMENT_ALREADY_LOADED` | FIL. ALREADY LOADED | WARNING | Unload, Continue | Cannot perform the action, filament is already loaded. Unload it first. |
| 4502 `SYSTEM_INVALID_TOOL` | INVALID TOOL | ERROR | StopPrint, ResetMMU | Requested filament tool is not available on this hardware. Check the G-code for tool index out of range (T0-T4). |
| 4503 `SYSTEM_QUEUE_FULL` | QUEUE FULL | ERROR | ResetMMU | MMU Firmware internal error, please reset the MMU. |
| 4504 `SYSTEM_FW_UPDATE_NEEDED` | MMU FW UPDATE NEEDED | USER_ACTION | ResetMMU, DisableMMU | MMU firmware 3.0.4 required. Connect MMU to a computer and flash it using PrusaSlicer. |
| 4505 `SYSTEM_FW_RUNTIME_ERROR` | MMU FW CRASHED | ERROR | ResetMMU | Firmware of the MMU has crashed. Restart the MMU, check that no filament is stuck in it and go on. Happens again? The MMU needs firmware 3.0.4. |
| 4506 `SYSTEM_UNLOAD_MANUALLY` | UNLOAD MANUALLY | USER_ACTION | Retry | Filament detected unexpectedly. Ensure no filament is loaded. Check the sensors and wiring. |
| 4507 `SYSTEM_FILAMENT_EJECTED` | FILAMENT EJECTED | USER_ACTION | Continue | Remove the ejected filament from the front of the MMU.  Tip: Filament is automatically ejected when the end of the spool is reached. |
| 4900 `OTHER_UNKNOWN_ERROR` | UNEXPECTED MMU ERROR | ERROR | ResetMMU | The MMU reports an error this firmware does not know, the MMU firmware is probably not 3.0.4. Restart the MMU. |

## 9. Message boxes

Short questions and notes shown by the menus themselves.

Kinds: `MsgBoxBase` (text only), `MsgBoxTitled` (a title; in the GUI version orange with a line under it), `MsgBoxIconned` (an icon over the text),
`MsgBoxIconnedError` (the red error icon), `MsgBoxIconPepaCentered` (the picture of Pepa).

| Kind | Text | Where |
|---|---|---|
| Error | the failed check of the file: printer model, nozzle, firmware version, G-code level or input shaper; Abort | `feature/compatibility_checks/compatibility_checks_common.cpp:68` |
| Warning | the same, Abort or Ignore | `feature/compatibility_checks/compatibility_checks_common.cpp:82` |
| Info | the same, Abort or Ok | `feature/compatibility_checks/compatibility_checks_common.cpp:85` |
| Warning | the same, with a button that switches the filament sensor off | `feature/compatibility_checks/gcode_compatibility.cpp:596` |
| Error | Filament sensor not connected, check wiring. | `feature/filament_sensor/filament_sensors_handler.cpp:95` |
| Warning | Side filament sensor not connected, check wiring. | `feature/filament_sensor/filament_sensors_handler.cpp:100` |
| Warning | Filament sensor not ready: perform calibration first. | `feature/filament_sensor/filament_sensors_handler.cpp:105` |
| Info | Sets how quickly the printer reacts to runouts and similar events.  Delayed: Finishes queued moves first. Instant: Abruptly stops and rehomes (to fix skipped steps). | `gui/MItem_crash.cpp:162` |
| Warning | Filament appears to be already loaded, are you sure you want to load it anyway? | `gui/MItem_filament.cpp:84` |
| Question | Do you really want to restore default input shaper configuration? | `gui/MItem_input_shaper.cpp:126` |
| Warning | Can't enable MMU: calibrate and enable the printer's filament sensor first. | `gui/MItem_mmu.cpp:187` |
| Question | Does the filament sensor watch the extruder gears? NO: it is on the PTFE tube. | `gui/MItem_mmu.cpp:194` |
| Question | Do you want to reset the extruder maintenance reminder? | `gui/MItem_mmu.cpp:350` |
| Error | Hostname is not valid. Following conditions must apply: - Not empty - Contains only characters 'a-z A-Z 0-9 -' - Not starting with '-' | `gui/MItem_network.cpp:192` |
| Warning | Printer is busy. Please try repeating the action later. | `gui/MItem_tools.cpp:118` |
| Warning | Printer is busy. Please try repeating the action later. | `gui/MItem_tools.cpp:129` |
| Warning | Printer is busy. Please try repeating the action later. | `gui/MItem_tools.cpp:223` |
| Warning | Printer is busy. Please try repeating the action later. | `gui/MItem_tools.cpp:343` |
| Info | No crash dump to save. | `gui/MItem_tools.cpp:374` |
| Info | A crash dump report (file dump.bin) has been saved to the USB drive. | `gui/MItem_tools.cpp:385` |
| Error | Error saving crash dump report to the USB drive. Please reinsert the USB drive and try again. | `gui/MItem_tools.cpp:387` |
| Info | Load Settings From File: whether the network and the Connect settings were loaded | `gui/MItem_tools.cpp:891` |
| Info | Logging has been turned off. You can now safely remove the USB drive. | `gui/MItem_tools.cpp:1101` |
| Error | Failed to open file '%s' for writing. | `gui/MItem_tools.cpp:1114` |
| Info | The printer will now save all logs to file until restart.  Log file: %s | `gui/MItem_tools.cpp:1125` |
| Warning | Turn the logging off before disconnecting the USB drive, or you risk damaging the filesystem! | `gui/MItem_tools.cpp:1126` |
| Warning | Prusa Connect setup is not finished. Do you want to exit and abort the process? | `gui/dialogs/DialogConnectReg.cpp:76` |
| Warning | why the new name of the filament is not allowed | `gui/screen/filament/screen_filament_detail.cpp:61` |
| Info | Customize the loaded filament? Changes will apply to this slot only and will be lost on unload. | `gui/screen/filament/screen_filament_detail.cpp:242` |
| Question | Do you really want to restore default filament ordering? | `gui/screen/filament/screen_filaments_reorder.cpp:154` |
| Warning | Crash detected. Save it to USB?  Do not share the file publicly, the crash dump may include unencrypted sensitive information. Send it to: (an address of Prusa) | `gui/screen/initial/screen_crash_dump.cpp:23` |
| Pepa | Happy printing! | `gui/screen/initial/screen_print_readiness.cpp:33` |
| Pepa | Hi, this is your MINI printer. (with the picture of Pepa) | `gui/screen/initial/screen_welcome.cpp:39` |
| Info | the explanation of one check of the file | `gui/screen/print/frame_compat_checks.cpp:73` |
| Warning | This operation cannot be undone. Your data will be lost! Do you want to proceed with the factory reset? | `gui/screen/screen_factory_reset.cpp:129` |
| Warning | This operation cannot be undone. Current configuration will be lost! You will need a USB drive with this firmware (MINI_firmware_<version>.bbf file) to start the printer again. Do you really want to continue? | `gui/screen/screen_factory_reset.cpp:182` |
| Question | Change filament now? Use same filament type as currently loaded. Current filament type: %s | `gui/screen/screen_m600.cpp:25` |
| Question | This change will apply to all toolheads. Do you want to continue? | `gui/screen/toolhead/screen_toolhead_settings_common.cpp:16` |
| Info | Wi-Fi credentials (SSID and password) discovered on the USB flash drive. Would you like to connect your printer to Wi-Fi now? | `gui/screen_home.cpp:391` |
| Info | Loaded successfully. Connect will activate shortly. | `gui/screen_menu_connect.cpp:123` |
| Info | Loaded successfully. Enable Connect to activate. | `gui/screen_menu_connect.cpp:125` |
| Error | Failed to load config. Make sure the ini file downloaded from Connect is on the USB drive and try again. | `gui/screen_menu_connect.cpp:128` |
| Question | Previous registration to Connect will be forgotten. Proceed? | `gui/screen_menu_connect.cpp:143` |
| Question | Do you want to save changes and reboot the printer? | `gui/screen_menu_experimental_settings.cpp:11` |
| Info | This feature allows you to gather diagnostic data to show in Grafana.  Be careful, it can send unencrypted data to the internet. | `gui/screen_menu_metrics.cpp:57` |
| Warning | Failed to enable metrics. Check your settings. | `gui/screen_menu_metrics.cpp:68` |
| Question | Continue running Calibrations & Tests? | `gui/screen_menu_selftest_snake.cpp:263` |
| Question | Previous Calibrations & Tests are not all done. Continue anyway? | `gui/screen_menu_selftest_snake.cpp:353` |
| Pepa | Run selftests and calibrations now? | `gui/screen_menu_selftest_snake.cpp:485` |
| Info | Before you continue, make sure the print sheet is installed on the heatbed. | `gui/screen_menu_selftest_snake.cpp:491` |
| Warning | Are you sure to stop this printing? | `gui/screen_printing.cpp:128` |
| Warning | Are you sure to stop this printing? | `gui/screen_printing_serial.cpp:82` |
| Error | The path is too long. | `gui/window_filebrowser.cpp:107` |

53 more message boxes are in the sources, but not in this firmware: their file or their line is not built for the MINI,
or the linker threw the text away because nothing calls it. They belong to printers with a tool changer, a door sensor, OpenPrintTag and so on.

## 10. Hidden and unusual ways

| What | How |
|---|---|
| Experimental settings | hold the knob in *Settings* or in *Settings > Hardware* |
| Move Z | hold the knob anywhere without another hold action |
| Rows for developers | only in a build with `DEVELOPMENT_ITEMS_ENABLED`, never in the release, see section 11 |
| `MI_ALWAYS_HIDDEN` | an empty placeholder at the end of Control, Hardware, Printer Functions and User Interface, never shown |
| Rows of the MMU | only while the MMU is on: the Filament menu of the MMU, Loading Test, Cutter, the MMU rows of the fail statistics |
| Serial printing screen | when a computer prints over the USB cable, can be switched off in Experimental |
| Crash dump | only after a crash restarted the printer |
| Printer type changed | only when the firmware of another printer ran before |
| Red screen with `prusa.io/<code>` | fatal errors of section 7, the printer must be restarted |
| Language menu without Return | the first start: the language must be chosen |
| Filament detail in the loaded mode | Loaded Filament: only the filament in the nozzle or the slot, with a Customize row |
| Blue screen | a crash of the program itself |

## 11. Rows only for developers

They are in the program, but a release (`DEVELOPMENT_ITEMS_ENABLED=NO`) never shows them.

| Menu | Row |
|---|---|
| `ScreenMenuSTSCalibrations` | Bypass Dependency Checks |
| `ScreenMenuFilamentMMU` | SW Reset |
| `ScreenMenuFilamentMMU` | HW Reset |
| `ScreenMenuFilamentMMU` | Power Cycle |
| `ScreenMenuSettings` | MMU BL Status |
| `ScreenToolheadDetail` | Filament Sensors Tuning |
| `ScreenMenuPrinterFunctions` | Crash Sensitivity XY |
| `ScreenMenuPrinterFunctions` | Crash Max. Period X |
| `ScreenMenuPrinterFunctions` | Crash Max. Period Y |
| `ScreenMenuPrusaLink` | QR Code |
| `ScreenMenuFailStat` | Last Print Crashes on X Axis |
| `ScreenMenuFailStat` | Last Print Crashes on Y Axis |
| `ScreenMenuFailStat` | Crashes on X Axis |
| `ScreenMenuFailStat` | Crashes on Y Axis |
| `ScreenMenuTune` | Invoke MMU Maintenance |

## 12. Check: every screen of the firmware is above

Every class of the release firmware that draws a screen, a dialog or a list, and where it is in this document.
Base classes that never show on their own are left out.

| Class | Section |
|---|---|
| `dialog_menu_virtual::Dialog` | 3 |
| `DialogConnectRegister` | 3 |
| `DialogQuickPause` | 4 |
| `DialogSafetyTimer` | 4 |
| `DialogTextInput` | 3 |
| `DialogWarning` | 5 |
| `MsgBoxIconned` | 9 |
| `MsgBoxIconnedError` | 9 |
| `MsgBoxIconPepaCentered` | 9 |
| `MsgBoxTitled` | 9 |
| `screen_menu_virtual::Screen` | 3 |
| `screen_filebrowser_data_t` | 2 |
| `screen_home_data_t` | 2 |
| `screen_messages_data_t` | 2 |
| `screen_printing_data_t` | 4 |
| `screen_printing_serial_data_t` | 4 |
| `ScreenCancelObjects` | 3 |
| `ScreenChangeAllFilaments` | 3 |
| `ScreenCrashDump` | 1 |
| `ScreenCrashRecovery` | 4 |
| `ScreenError` | 1 |
| `ScreenFactoryReset` | 3 |
| `ScreenFactoryResetDetail` | 3 |
| `ScreenFanSelftest` | 5 |
| `ScreenFilamentChange` | 5 |
| `ScreenFilamentDetail` | 3 |
| `ScreenFilamentManagement` | 3 |
| `ScreenFilamentManagementList` | 3 |
| `ScreenFilamentsReorder` | 3 |
| `ScreenFilamentsVisibility` | 3 |
| `ScreenHeatersSelftest` | 5 |
| `ScreenHelpFWUpdate` | 1 |
| `ScreenInitialLanguageSelection` | 1 |
| `ScreenInitialNetworkSetup` | 1 |
| `ScreenLiveAdjustZ` | 3 |
| `ScreenMenuBedLevelCorrection` | 3 |
| `ScreenMenuConnect` | 3 |
| `ScreenMenuControl` | 3 |
| `ScreenMenuEthernetSettings` | 3 |
| `ScreenMenuExperimentalSettings` | 3 |
| `ScreenMenuFailStat` | 3 |
| `ScreenMenuFilament` | 3 |
| `ScreenMenuFilamentMMU` | 3 |
| `ScreenMenuHardware` | 3 |
| `ScreenMenuHwMmu` | 3 |
| `ScreenMenuInfo` | 3 |
| `ScreenMenuInputShaper` | 3 |
| `ScreenMenuLangAndTime` | 3 |
| `ScreenMenuLanguages` | 3 |
| `ScreenMenuMetricsList` | 3 |
| `ScreenMenuMetricsSettings` | 3 |
| `ScreenMenuMMUPreloadAll` | 3 |
| `ScreenMenuMove` | 3 |
| `ScreenMenuNetwork` | 3 |
| `ScreenMenuNetworkStatus` | 3 |
| `ScreenMenuPrinterFunctions` | 3 |
| `ScreenMenuPrusaLink` | 3 |
| `ScreenMenuSensorInfo` | 3 |
| `ScreenMenuSettings` | 3 |
| `ScreenMenuSTSCalibrations` | 3 |
| `ScreenMenuSTSWizard` | 3 |
| `ScreenMenuSystem` | 3 |
| `ScreenMenuTemperatureAndFans` | 3 |
| `ScreenMenuTune` | 3 |
| `ScreenMenuUserInterface` | 3 |
| `ScreenMenuVersionInfo` | 2 |
| `ScreenMenuWifiSettings` | 3 |
| `ScreenMoveZ` | 2 |
| `ScreenNetworkSetup` | 3 |
| `ScreenPreheat` | 2 |
| `ScreenPrinterSetup` | 3 |
| `ScreenPrinterTypeChanged` | 1 |
| `ScreenPrintPreview` | 4 |
| `ScreenPrintReadiness` | 1 |
| `ScreenPrusaLinkQRCode` | 2 |
| `ScreenSelftest` | 5 |
| `ScreenSelftestFSensors` | 5 |
| `ScreenSelftestInvalidState` | 1 |
| `ScreenSelftestTemp` | 5 |
| `ScreenSplash` | 1 |
| `ScreenToolheadDetail` | 3 |
| `ScreenToolheadDetailFS` | 3 |
| `ScreenWelcome` | 1 |
| `SelftestFrameCalibZ` | 5 |
| `SelftestFrameFirstLayer` | 5 |
| `SelftestFrameFirstLayerQuestions` | 5 |
| `SelftestFrameRevisePrinterSetup` | 5 |
| `SelftestFrametAxis` | 5 |
| `SheetProfileMenuScreen` | 3 |
| `WindowMenuCancelObject` | 3 |
| `WindowMenuCompatibilityChecks` | 4 |
| `WindowMenuFactoryResetDetail` | 3 |
| `WindowMenuFilamentManagementList` | 3 |
| `WindowMenuFilamentsReorder` | 3 |
| `WindowMenuFilamentsVisibility` | 3 |
| `WindowMenuMetricsList` | 3 |
| `WindowMenuPreheat` | 5 |
| `WindowMenuWifiScan` | 3 |

