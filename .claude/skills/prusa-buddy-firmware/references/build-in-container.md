# Building Prusa-Firmware-Buddy in a restricted container

Verified on tag v9.1.0 (Dec 2026) in a cloud container with an allow-listed proxy.

## Contents
1. Source and dependencies
2. When bootstrap cannot download the toolchain
3. Configure + build commands
4. Useful CMake switches
5. Known build errors and fixes
6. Hygiene after measurement builds

## 1. Source and dependencies

```bash
git clone --depth 1 --branch v9.1.0 https://github.com/prusa3d/Prusa-Firmware-Buddy buddy
cd buddy && python3 utils/bootstrap.py
```

- Git reads of public GitHub repos work through the proxy. GitHub *web* downloads
  (release assets, `archive/*.zip`) and the API may be refused for repos not attached
  to the session.
- `utils/bootstrap.py` fills `.dependencies/<name>-<version>/` (plus a `.venv`):
  cmake 3.28.3, ninja 1.10.2, gcc-arm-none-eabi 13.3.1 (developer.arm.com),
  bootloader-mini/-mk3.5/... 2.6.0 (Prusa S3), firmware-mmu 3.0.4 (MMU FW hex),
  mini404 0.9.10 (simulator), esp8266-rtos-sdk (GitHub archive zip), esp-idf.
  The exact URLs are in the `dependencies` dict at the top of `utils/bootstrap.py`.
- `python3 utils/bootstrap.py --print-dependency-directory <name>` prints where a
  dependency is expected (useful when placing a manual download).

## 2. When bootstrap cannot download the toolchain

developer.arm.com is often blocked. Do NOT route around a blocked host through a
mirror on your own (a switch to an xPack GitHub mirror was refused by the permission
system once); ask the user to allow the host, or use the distro toolchain, which the
repo supports via `cmake/AnyGccArmNoneEabi.cmake`:

```bash
apt-get install -y gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
```

Distro GCC 13.2.1 builds the firmware with two shims (measurement builds only; sizes
differ from the official 13.3.1 toolchain by a few KB):

| Problem | Shim |
|---|---|
| `PRId64` undefined (distro newlib `inttypes.h`) | `-DCUSTOM_COMPILE_OPTIONS="-D__int64_t_defined=1"` |
| undefined `libsysbase_syscalls_init` at link (C vs C++ linkage) | `-DCMAKE_EXE_LINKER_FLAGS="-Wl,--defsym=libsysbase_syscalls_init=_Z24libsysbase_syscalls_initv"` |

ESP Wi-Fi firmware is built from the ESP8266 RTOS SDK during the firmware build
(`lib/AddEspNic.cmake`, `lib/esp-nic/build.py`). If the SDK cannot be downloaded, use
`scripts/esp_stub.sh create <repo>` for a measurement build and `remove` right after.

## 3. Configure + build

```bash
cd buddy
export PATH=$PWD/.dependencies/cmake-3.28.3/bin:$PWD/.dependencies/ninja-1.10.2:$PATH
cmake --preset mini_release_boot -B ../build-mini \
  -DCMAKE_TOOLCHAIN_FILE=$PWD/cmake/AnyGccArmNoneEabi.cmake \
  -DCUSTOM_COMPILE_OPTIONS="-D__int64_t_defined=1" \
  -DCMAKE_EXE_LINKER_FLAGS="-Wl,--defsym=libsysbase_syscalls_init=_Z24libsysbase_syscalls_initv"
cd ../build-mini && ninja -j$(nproc) firmware
```

- Preset names: `<printer>_<debug|release>_<boot|noboot>`, e.g. `mini_release_boot`,
  `mk3.5_release_boot`, `mk4_release_boot`, `coreone_release_boot`; language variants
  like `mini-en-cs_release_boot`; `unittests_debug` / `unittests_release`.
  Without the toolchain the presets refer to `.dependencies` gcc - override as above.
- `ninja firmware` builds the ELF; the linker prints `Memory region ... FLASH: used`.
- A full build takes 3-5 min on 4 cores: run it in the background and poll the log
  (a foreground `sleep` may be blocked). Two builds in parallel share the CPU.
- The official release pipeline: `utils/build.py --preset ... --final`; `--final` only
  clears the version suffix.

## 4. Useful CMake switches

| Switch | Effect |
|---|---|
| `-DHAS_<FEATURE>=YES/NO` | overrides any feature set by `set_feature_for_printers(...)` in `ProjectOptions.cmake` (it honours an already DEFINED variable) |
| `-DCONNECT=NO` | drop Prusa Connect (MINI: -100 KB) |
| `-DWUI=NO` | drop PrusaLink web server; needs `CONNECT=NO` ("Connect needs WUI!") |
| `-DDEVELOPMENT_ITEMS_ENABLED=NO` | default is YES; dev (green) menu items and dev features such as `HAS_E2EE_SUPPORT` |
| `-DCUSTOM_COMPILE_OPTIONS="a;b"` | extra compile flags, `;`-separated, e.g. `-DLOG_LOWEST_SEVERITY=3` (drop info logs) |
| `-DCMAKE_C_FLAGS_RELEASE/CMAKE_CXX_FLAGS_RELEASE="-Os -DNDEBUG"` | link line otherwise gets CMake's default `-O3`; compile already uses `-Os` (MINI: only -2 KB) |
| `-DTRANSLATIONS_ENABLED=...` | MINI default build is English only already |

## 5. Known build errors

| Error | Cause / fix |
|---|---|
| `expected ')' before 'PRId64'` | distro newlib, add `-D__int64_t_defined=1` |
| `undefined reference to libsysbase_syscalls_init` | add the `--defsym` shim |
| `No such preset ... "mini"` | presets are `mini_release_boot` etc. |
| MK3.5 with `-DHAS_MMU2=NO`: `'unload_ptfe' is not a member of 'PhasesColdPull'` in `src/marlin_stubs/M1702.cpp` | upstream: PTFE phases exist only with toolchanger/MMU, `unload_ptfe()`/`load_ptfe()` are unguarded. For a measurement wrap them in `#if HAS_TOOLCHANGER() \|\| HAS_MMU2()` and revert afterwards (`git checkout -- <file>`). MINI has no cold pull, so it is unaffected. |
| ESP build step fails, SDK missing | real SDK via bootstrap, or `scripts/esp_stub.sh` for size measurement only |

- Firmware 9.2 with our patches needs no `--defsym` and no ESP SDK: `-DESP_NIC_PREBUILT_DIR=<dir>` takes the images cut out of the official `.bbf`
  (`tools/bbf_tool.py` in MINI_MMU). `utils/build.py` has no `--generate-bbf` any more, the `.bbf` is always built.

## 6. Hygiene after measurement builds

- `scripts/esp_stub.sh remove <repo>` - a firmware built with the stub carries zeroed
  ESP images in its resources and would break Wi-Fi if flashed.
- Revert any temporary source edits; `git status` must be clean.
- Tell the user which build dirs are measurement-only and must not be flashed.
