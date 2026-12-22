# Simulator

A MINI and an MMU3 without a MINI and an MMU3: [MINI404](https://github.com/vintagepc/MINI404) runs the real printer firmware, `mmu_emulator` runs the real
MMU firmware 3.0.4 with simulated motors, FINDA and filament. A UART goes between them.

**1. Simulator of the printer**

```bash
git clone --depth 1 --branch v0.9.10 --recurse-submodules https://github.com/vintagepc/MINI404 mini404 && cd mini404
git apply ../mini404/mini404-v0.9.10.patch
mkdir build && cd build && ../configure --target-list=buddy-softmmu --disable-docs --disable-werror --disable-tools && ninja
```

The patch: heaters controlled by the hardware PWM and losing heat, factory calibration of the ADC, answers of the TMC2209 not sooner than the real chip sends them, no bytes lost or doubled between the serial port and the DMA, a timer that matches its compare value in every period.

**2. MMU**

```bash
git clone --branch v3.0.4 https://github.com/prusa3d/Prusa-Firmware-MMU mmu-fw
mmu_emulator/build.sh mmu-fw mmu_emulator.elf
```

**3. Run**

```bash
SIM=mini404/build/qemu-system-buddy MMU_EMULATOR=$PWD/mmu_emulator.elf mmu_emulator/simrun.sh run/ firmware 3600
```

`run/usb/` is the USB stick. `mmu_emulator/simctl.py run/ push "wait 5" "shot menu.png"` turns the knob, pulls the filament (`mmu tip 0 20`),
disconnects the cable (`mmu mute 1`), makes the extruder gears miss the filament (`mmu gears 1`) or hold it forever (`mmu gears 2`), repairs them
(`mmu gears 0`) and takes screenshots. `--sensor-to-gears 0` at the end of the `simrun.sh` line puts the filament sensor right to the gears.

**4. Network**

```bash
SIM_ARGS="-netdev user,id=mini-eth,hostfwd=tcp:127.0.0.1:8080-:80 -global stm32f4xx-ethernet.connected=true"
```

PrusaLink is then on `http://localhost:8080`. `net/fake_connect.py 8888 run/` plays the server of Prusa Connect: logs the printer, sends it commands.
