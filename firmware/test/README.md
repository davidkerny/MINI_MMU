# Simulator

A MINI and an MMU3 without a MINI and an MMU3: [MINI404](https://github.com/vintagepc/MINI404) runs the real printer firmware, `mmu_emulator` runs the real
MMU firmware 3.0.4 with simulated motors, FINDA and filament. A UART goes between them. All commands run in this directory.

**0. Packages** (Ubuntu 24.04)

```bash
apt-get install -y gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib gdb-multiarch gettext \
  curl dosfstools mtools tesseract-ocr libglib2.0-dev libpixman-1-dev libpng-dev libglew-dev freeglut3-dev libslirp-dev \
  libgcrypt20-dev meson ninja-build flex bison pkg-config
pip install pillow
```

**1. Simulator of the printer**

```bash
git clone --depth 1 --branch v0.9.10 https://github.com/vintagepc/MINI404 mini404-src && cd mini404-src
git apply ../mini404/mini404-v0.9.10.patch
mkdir build && cd build && ../configure --target-list=buddy-softmmu --disable-docs --disable-werror --disable-tools && ninja
```

The patch: heaters controlled by the hardware PWM and losing heat, factory calibration of the ADC, answers of the TMC2209 not sooner than the real chip sends them, no bytes lost or doubled between the serial port and the DMA, a timer that matches its compare value in every period, 325 steps per mm of the extruder, a clock shared with the MMU.

**2. MMU**

```bash
git clone --branch v3.0.4 https://github.com/prusa3d/Prusa-Firmware-MMU mmu-fw
mmu_emulator/build.sh mmu-fw mmu_emulator.elf
```

**3. Run**

```bash
./scenarios.sh memories                      # first start of the printer, once for every firmware
./scenarios.sh                               # list of the scenarios
./scenarios.sh print gcode/t0-t1-t4.gcode    # pictures of the display and logs are then in run/print-t0-t1-t4-on/
./scenarios.sh print ~/something.bgcode      # straight from the slicer, the nozzle is as hot as the file wants
```

It takes the firmware and the bootloader left by `../build.sh`, another one with `FW=<directory with firmware and firmware.bbf>`.

**By hand**

```bash
mkdir -p run/usb && cp ../release/*.bbf run/usb/firmware.bbf      # the first start needs it on the stick, fonts and icons are inside
mmu_emulator/mkimg.py ../src/.dependencies/bootloader-mini-*/bootloader.bin run/usb/firmware.bbf run/fw.bin
SIM=$PWD/mini404-src/build/qemu-system-buddy MMU_EMULATOR=$PWD/mmu_emulator.elf mmu_emulator/simrun.sh run/ fw.bin 3600
```

**For measuring put `EXACT=1` in front of it.** The time then counts instructions and the MMU follows the same clock. It runs at half of the real speed, but every step comes on time.
Without it the simulator is fast enough for menus and errors, but the extruder lags behind the MMU by centimetres.

`run/usb/` is the USB stick. `--sensor-to-gears 165` at the end of the `simrun.sh` line puts the filament sensor on the tube, where Prusa has it.
`mmu_emulator/simctl.py run/ push "wait 5" "shot menu.png"` presses the knob, takes a screenshot, `twist -1` turns the knob. Trouble on demand:

| Command | What happens |
|---|---|
| `mmu tip 0 20` | new filament ready in slot 1, `-20` = held in front of the gears during a load, `-5000` = the slot is empty |
| `mmu left 0 40` | the spool ends, 40 mm of filament is left in front of the MMU |
| `mmu gears 1`, `2`, `0` | extruder gears miss the filament, never let go of it, are fine again |
| `mmu sensor 1`, `0`, `-1` | the filament sensor sees a filament all the time, never, tells the truth again |
| `mmu block 150`, `0` | the filament gets stuck 150 mm behind the extruder gears and they slip, the tube is free again |
| `mmu mute 1`, `mmu noise 7` | cable disconnected, every 7th byte broken |
| `mmu answer E8001`, `mmu answer -` | the MMU reports the error 0x8001, tells the truth again |

`mmu_emulator/errors.py run/ pictures/` takes pictures of all errors of the MMU and checks that each has a button.

**4. Network**

```bash
SIM_ARGS="-netdev user,id=mini-eth,hostfwd=tcp:127.0.0.1:8080-:80 -global stm32f4xx-ethernet.connected=true"
```

PrusaLink is then on `http://localhost:8080`. `net/fake_connect.py 8888 run/` plays the server of Prusa Connect: logs the printer, sends it commands.
