/// @file
/// The genuine MMU3 firmware running on a PC, wired to a simulated MINI.
///
/// All the logic (protocol, motion planner, homing, tool changes, FINDA debouncing, ...) is the code from
/// Prusa-Firmware-MMU. This file replaces only the hardware: ATmega32U4 peripherals, the motors with their end stops
/// and the filaments. The filament model ties both machines together: it reads the position of the extruder
/// out of the simulator and drives its filament sensor.
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <fcntl.h>
#include <string>
#include <sys/socket.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

#include "application.h"
#include "config/config.h"
#include "hal/adc.h"
#include "hal/cpu.h"
#include "hal/eeprom.h"
#include "hal/shr16.h"
#include "hal/tmc2130.h"
#include "logic/start_up.h"
#include "modules/buttons.h"
#include "modules/finda.h"
#include "modules/fsensor.h"
#include "modules/globals.h"
#include "modules/idler.h"
#include "modules/leds.h"
#include "modules/motion.h"
#include "modules/protocol.h"
#include "modules/pulley.h"
#include "modules/selector.h"
#include "modules/serial.h"
#include "modules/timebase.h"
#include "modules/user_input.h"
#include "panic.h"
#include "pins.h"

namespace {

// ---- Arguments ------------------------------------------------------------------------------------------------------
const char *uart_path = nullptr; ///< UART of the printer
const char *script_path = nullptr; ///< script console of the simulator
const char *eeprom_path = nullptr;
const char *trace_path = nullptr;
const char *uart_log_path = nullptr;
const char *control_path = nullptr; ///< named pipe
char **global_argv;

// ---- Geometry of the filament path [mm], 0 = gears of the MMU -----------------------------------------------------
constexpr double finda_x = 33.0 + 22.85;
double fsensor_x = finda_x + 420;
double gears_x = 0; ///< extruder gears
double nozzle_x = 0;

const int64_t *shared_clock = nullptr; ///< time of the simulator [ns]

double now_s() {
    if (shared_clock) {
        return __atomic_load_n(shared_clock, __ATOMIC_RELAXED) * 1e-9;
    }
    timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}
double start_s;

void event(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void event(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    printf("%9.3f ", now_s() - start_s);
    vprintf(fmt, args);
    printf("\n");
    fflush(stdout);
    va_end(args);
}

// ---- Sockets --------------------------------------------------------------------------------------------------------
class Socket {
public:
    void connect(const char *path) {
        for (int i = 0; i < 300; i++) {
            fd = ::socket(AF_UNIX, SOCK_STREAM, 0);
            sockaddr_un addr {};
            addr.sun_family = AF_UNIX;
            strncpy(addr.sun_path, path, sizeof(addr.sun_path) - 1);
            if (::connect(fd, reinterpret_cast<sockaddr *>(&addr), sizeof(addr)) == 0) {
                fcntl(fd, F_SETFL, O_NONBLOCK);
                return;
            }
            ::close(fd);
            usleep(100'000);
        }
        fprintf(stderr, "Cannot connect to %s\n", path);
        exit(1);
    }

    void poll() {
        if (fd < 0) {
            return;
        }
        char buf[256];
        ssize_t n = ::read(fd, buf, sizeof(buf));
        if (n > 0) {
            rx.append(buf, n);
        } else if (n == 0) {
            event("simulator closed the connection");
            exit(0);
        }
    }

    void write(const char *data, size_t len) {
        if (fd >= 0 && ::write(fd, data, len) != ssize_t(len)) {
            event("write failed");
        }
    }

    std::string rx;
    int fd = -1;
};

Socket uart, script;

/// Both directions keep the pace of the real line. The simulator itself passes any amount of data immediately.
constexpr double uart_byte_s = 10.0 / 115200;
std::string uart_tx, uart_rx;
int uart_muted = 0; ///< The cable is disconnected
int uart_noise = 0; ///< Every n-th byte for the printer is broken
char uart_answer[8] = "-"; ///< What the printer gets when it asks about the running command, "-" = the truth
double uart_tx_s = 0, uart_rx_s = 0;

void uart_step() {
    const double now = now_s();
    uart.poll();
    if (uart.rx.empty()) {
        uart_rx_s = now + uart_byte_s;
    }
    for (; !uart.rx.empty() && uart_rx_s <= now; uart_rx_s += uart_byte_s) {
        uart_rx += uart.rx[0];
        uart.rx.erase(0, 1);
    }
    if (uart_tx.empty()) {
        uart_tx_s = now + uart_byte_s;
    }
    for (; !uart_tx.empty() && uart_tx_s <= now; uart_tx_s += uart_byte_s) {
        uart.write(uart_tx.data(), 1);
        uart_tx.erase(0, 1);
    }
}

/// Conversation of the printer (>) and the MMU (<), repeating messages are left out
void log_uart(char dir, const char *data, size_t len) {
    static FILE *f = uart_log_path ? fopen(uart_log_path, "w") : nullptr;
    static std::string line[2];
    static std::string last[2][128];
    if (!f) {
        return;
    }
    std::string &l = line[dir == '<'];
    for (size_t i = 0; i < len; i++) {
        if (data[i] != '\n') {
            l += data[i];
            continue;
        }
        // Registers are told apart by their address
        std::string &previous = last[dir == '<'][l.empty() ? 0 : (l[0] == 'R' ? strtoul(l.c_str() + 1, nullptr, 16) : l[0]) & 127];
        if (previous != l) {
            fprintf(f, "%9.3f %c %s\n", now_s() - start_s, dir, l.c_str());
            fflush(f);
            previous = l;
        }
        l.clear();
    }
}

// ---- Motors ---------------------------------------------------------------------------------------------------------
struct Motor {
    int32_t steps; ///< physical position
    int32_t min, max; ///< mechanical end stops
    bool stalled = false;
};
constexpr double pulley_steps_per_mm = config::pulley.stepsPerUnit;
constexpr double selector_steps_per_mm = config::selector.stepsPerUnit;
constexpr double idler_steps_per_deg = config::idler.stepsPerUnit;

Motor motors[3] = {
    { 0, INT32_MIN, INT32_MAX }, // pulley
    { int32_t(30 * selector_steps_per_mm), 0, int32_t(75.5 * selector_steps_per_mm) },
    { int32_t(18 * idler_steps_per_deg), 0, int32_t(225 * idler_steps_per_deg) },
};
bool motor_dir[3];

double idler_deg() { return motors[config::Idler].steps / idler_steps_per_deg; }
double selector_mm() { return motors[config::Selector].steps / selector_steps_per_mm; }

/// @returns the slot the idler pushes on, -1 if none
int idler_slot(bool &fully) {
    for (int i = 0; i < config::toolCount; i++) {
        const double d = std::abs(idler_deg() - config::idlerSlotPositions[i].v);
        if (d < 12) {
            fully = d < 6;
            return i;
        }
    }
    return -1;
}

int selector_slot() {
    for (int i = 0; i < config::toolCount; i++) {
        if (std::abs(selector_mm() - config::selectorSlotPositions[i].v) < 2) {
            return i;
        }
    }
    return -1;
}

// ---- Filaments ------------------------------------------------------------------------------------------------------
double tip[config::toolCount]; ///< position of the front end of the filament
double length[config::toolCount]; ///< how much of the filament is left, infinite if not told otherwise
double extruder_mm = 0; ///< position of the extruder motor in the simulator
double extruded_mm = 0; ///< total length of filament that went through the nozzle
double conflict_mm = 0; ///< how much both motors disagreed while both were holding the filament
bool finda_state = false, fsensor_state = false;
int finda_override = -1; ///< for simulating errors: -1 = real, 0/1 = stuck
int fsensor_override = -1; ///< The same for the filament sensor in the extruder
int bad_gears = 0; ///< for simulating errors: 1 = the extruder does not catch the filament, 2 = does not let go of it
double blocked_mm = 0; ///< for simulating errors: how far behind the extruder gears the filament gets stuck, 0 = nowhere

/// @returns position of the rear end of the filament
double tail(int slot) { return tip[slot] - length[slot]; }

void move_tip(int slot, double delta) {
    double &t = tip[slot];
    t += delta;
    if (t > nozzle_x) {
        extruded_mm += t - nozzle_x;
        length[slot] -= t - nozzle_x;
        t = nozzle_x;
    }
}

/// @returns slot of the filament which is held by the extruder, -1 if none
int slot_in_extruder() {
    for (int i = 0; i < config::toolCount; i++) {
        if (tip[i] > gears_x && tail(i) < gears_x) {
            return i;
        }
    }
    return -1;
}

void pulley_moved(double delta) {
    bool fully = false;
    const int slot = idler_slot(fully);
    if (slot < 0 || tail(slot) > 0) {
        return; // nothing to hold
    }
    delta = std::min(delta, -tail(slot));
    if (tip[slot] > gears_x) {
        // The extruder holds the filament, the pulley slips
        if (fully) {
            conflict_mm += delta;
        }
        return;
    }
    if (tip[slot] < 0 && delta > 0 && !fully) {
        return;
    }
    if (selector_slot() != slot && tip[slot] + delta > 33) {
        event("slot %d: filament sticks out of the MMU, the selector is elsewhere", slot);
        return;
    }
    // Standing gears are an obstacle, the filament bends a little in the PTFE tube
    tip[slot] = std::min(tip[slot] + delta, gears_x + 0.5);
}

void extruder_moved(double delta) {
    const int slot = slot_in_extruder();
    if (slot < 0) {
        return;
    }
    if ((bad_gears == 1 && delta > 0 && tip[slot] < gears_x + 1) || (bad_gears == 2 && delta < 0)) {
        return;
    }
    if (blocked_mm > 0 && delta > 0) {
        delta = std::min(delta, std::max(gears_x + blocked_mm - tip[slot], 0.0)); // the gears slip
    }
    bool fully = false;
    if (idler_slot(fully) == slot && fully) {
        conflict_mm -= delta;
    }
    move_tip(slot, delta);
    if (tip[slot] <= gears_x) {
        event("slot %d: filament left the extruder gears", slot);
        tip[slot] = gears_x - 0.01;
    }
}

void update_sensors() {
    const int slot = selector_slot();
    bool finda = false;
    for (int i = 0; i < config::toolCount; i++) {
        finda |= (i == slot || slot < 0) && tip[i] >= finda_x && tail(i) < finda_x;
    }
    if (finda_override >= 0) {
        finda = finda_override;
    }
    if (finda != finda_state) {
        finda_state = finda;
        event("FINDA %d", finda);
    }
    hal::gpio::WritePin(FINDA_PIN, finda ? hal::gpio::Level::high : hal::gpio::Level::low);

    bool fsensor = false;
    for (int i = 0; i < config::toolCount; i++) {
        fsensor |= tip[i] >= fsensor_x && tail(i) < fsensor_x;
    }
    if (fsensor_override >= 0) {
        fsensor = fsensor_override;
    }
    if (fsensor != fsensor_state) {
        fsensor_state = fsensor;
        event("fsensor %d", fsensor);
    }
}

// ---- Script console of the simulator --------------------------------------------------------------------------------
std::deque<std::string> script_queue; ///< lines passed from the control pipe
double script_wait_until_s = 0; ///< waiting for the answer
bool script_wait_position = false;
int script_fsensor = -1; ///< Unknown, the simulated sensor starts as triggered
bool script_position_known = false;

/// The console processes only one line at a time and tells nothing when it is done
void script_step() {
    script.poll();
    if (script_wait_position) {
        const size_t end = script.rx.find('\n');
        if (end == std::string::npos && now_s() < script_wait_until_s) {
            return;
        }
        if (end != std::string::npos) {
            char *rest;
            const double v = strtod(script.rx.c_str(), &rest);
            if (rest != script.rx.c_str()) {
                if (script_position_known) {
                    extruder_moved(v - extruder_mm);
                }
                extruder_mm = v;
                script_position_known = true;
            }
        }
        script_wait_position = false;
    } else if (now_s() < script_wait_until_s) {
        return;
    }
    script.rx.clear();

    std::string line;
    if (script_fsensor != fsensor_state) {
        script_fsensor = fsensor_state;
        line = fsensor_state ? "ir-sensor::Set(1)" : "ir-sensor::Set(0)";
    } else if (!script_queue.empty()) {
        line = script_queue.front();
        script_queue.pop_front();
    } else {
        line = "E::GetPosFloat()";
        script_wait_position = true;
    }
    line += '\n';
    script.write(line.c_str(), line.size());
    script_wait_until_s = now_s() + (script_wait_position ? 1 : 0.05);
}

// ---- Commands from the control pipe ---------------------------------------------------------------------------------
int control_fd = -1;
uint16_t button_adc = 1023;
double button_release_s = 0;

void control_step() {
    static std::string line;
    char c;
    while (control_fd >= 0 && ::read(control_fd, &c, 1) == 1) {
        if (c != '\n') {
            line += c;
            continue;
        }
        int slot;
        double value;
        if (line.rfind("sim ", 0) == 0) {
            script_queue.push_back(line.substr(4));
        } else {
            if (sscanf(line.c_str(), "tip %d %lf", &slot, &value) == 2 && slot >= 0 && slot < config::toolCount) {
                tip[slot] = value; // a new filament
                length[slot] = INFINITY;
            } else if (sscanf(line.c_str(), "left %d %lf", &slot, &value) == 2 && slot >= 0 && slot < config::toolCount) {
                length[slot] = tip[slot] + value; // the spool is empty, this much is left in front of the MMU
            } else if (sscanf(line.c_str(), "finda %d", &finda_override) == 1) {
            } else if (sscanf(line.c_str(), "sensor %d", &fsensor_override) == 1) {
            } else if (sscanf(line.c_str(), "gears %d", &bad_gears) == 1) {
            } else if (sscanf(line.c_str(), "block %lf", &blocked_mm) == 1) {
            } else if (sscanf(line.c_str(), "mute %d", &uart_muted) == 1) {
            } else if (sscanf(line.c_str(), "noise %d", &uart_noise) == 1) {
            } else if (sscanf(line.c_str(), "answer %7s", uart_answer) == 1) {
            } else if (sscanf(line.c_str(), "button %d", &slot) == 1) {
                button_adc = slot * 85 + 5;
                button_release_s = now_s() + 0.3;
            } else {
                event("unknown command: %s", line.c_str());
            }
            event("command: %s", line.c_str());
        }
        line.clear();
    }
}

uint8_t eeprom_data[1024];

void eeprom_save() {
    if (eeprom_path) {
        if (FILE *f = fopen(eeprom_path, "wb")) {
            fwrite(eeprom_data, 1, sizeof(eeprom_data), f);
            fclose(f);
        }
    }
}

} // namespace

// ---- HAL ------------------------------------------------------------------------------------------------------------
namespace hal {

namespace cpu {
    void Reset() {
        event("MMU reset");
        // The filaments survive a reset
        std::string tips, lengths;
        for (int i = 0; i < config::toolCount; i++) {
            tips += std::to_string(tip[i]) + " ";
            lengths += std::to_string(length[i]) + " ";
        }
        setenv("MMU_TIPS", tips.c_str(), 1);
        setenv("MMU_LENGTHS", lengths.c_str(), 1);
        setenv("MMU_MOTORS", (std::to_string(motors[config::Selector].steps) + " " + std::to_string(motors[config::Idler].steps)).c_str(), 1);
        close(uart.fd);
        close(script.fd);
        execv("/proc/self/exe", global_argv);
    }
} // namespace cpu

namespace eeprom {
    EEPROM eeprom;
    void EEPROM::WriteByte(addr_t offset, uint8_t value) {
        if (eeprom_data[offset] != value) {
            eeprom_data[offset] = value;
            eeprom_save();
        }
    }
    void EEPROM::UpdateByte(addr_t offset, uint8_t value) { WriteByte(offset, value); }
    uint8_t EEPROM::ReadByte(addr_t offset) { return eeprom_data[offset]; }
    uint8_t EEPROM::ReadByte(addr_t offset, uint8_t default_value) {
        return eeprom_data[offset] == 0xff ? default_value : eeprom_data[offset];
    }
    void EEPROM::WriteWord(addr_t offset, uint16_t value) {
        WriteByte(offset, value & 0xff);
        WriteByte(offset + 1, value >> 8);
    }
    void EEPROM::UpdateWord(addr_t offset, uint16_t value) { WriteWord(offset, value); }
    uint16_t EEPROM::ReadWord(addr_t offset) { return eeprom_data[offset] | (eeprom_data[offset + 1] << 8); }
} // namespace eeprom

namespace adc {
    uint16_t ReadADC(uint8_t channel) {
        return channel == config::buttonsADCIndex ? button_adc : 200;
    }
} // namespace adc

namespace shr16 {
    SHR16 shr16;
    void SHR16::Init() {}
    void SHR16::SetLED(uint16_t) {}
    void SHR16::SetTMCEnabled(uint8_t, bool) {}
    void SHR16::SetTMCDir(uint8_t index, bool dir) { motor_dir[index] = dir; }
    void SHR16::Write(uint16_t) {}
} // namespace shr16

namespace tmc2130 {
    void TMC2130::SetMode(const MotorParams &, MotorMode) {}
    bool TMC2130::Init(const MotorParams &, const MotorCurrents &, MotorMode) {
        sg_filter_threshold = 4;
        ClearStallguard();
        return true;
    }
    void TMC2130::SetEnabled(const MotorParams &, bool enabled) { this->enabled = enabled; }
    void TMC2130::SetCurrents(const MotorParams &, const MotorCurrents &) {}
    void TMC2130::SetSGTHRS(const MotorParams &) {}
    bool TMC2130::CheckForErrors(const MotorParams &) { return false; }

    /// Gets called after each step
    void TMC2130::Isr(const MotorParams &params) {
        Motor &m = motors[params.idx];
        const bool forward = motor_dir[params.idx] ^ params.dirOn;
        const int32_t delta = forward ? 1 : -1;
        if (m.steps + delta < m.min || m.steps + delta > m.max) {
            if (sg_filter_counter) {
                --sg_filter_counter;
            }
            return;
        }
        m.steps += delta;
        if (params.idx == config::Pulley) {
            pulley_moved(delta / pulley_steps_per_mm);
        }
    }
} // namespace tmc2130

} // namespace hal

hal::gpio::GPIO_TypeDef _GPIOA, _GPIOB, _GPIOC, _GPIOD, _GPIOE, _GPIOF, _GPIOG, _GPIOH, _GPIOJ, _GPIOK, _GPIOL;

namespace modules {

namespace serial {
    bool WriteToUSART(const uint8_t *src, uint8_t len) {
        if (uart_muted) {
            return true;
        }
        uint8_t fake[32];
        char command, status[2];
        unsigned param, value;
        if (sscanf(std::string(reinterpret_cast<const char *>(src), len).c_str(), "%c%x %1[PEF]", &command, &param, status) == 3
            && sscanf(uart_answer, "%c%x", status, &value) == 2) {
            using namespace modules::protocol;
            len = Protocol::EncodeResponseQueryOperation(RequestMsg(RequestMsgCodes(command), param), ResponseCommandStatus(ResponseMsgParamCodes(status[0]), value), fake);
            src = fake;
        }
        static int sent = 0;
        for (uint8_t i = 0; i < len; ++i) {
            uart_tx += char(uart_noise && ++sent % uart_noise == 0 ? src[i] ^ 0x15 : src[i]);
        }
        log_uart('<', reinterpret_cast<const char *>(src), len);
        return true;
    }
    bool Available() { return !uart_rx.empty(); }
    uint8_t ConsumeByte() {
        const uint8_t rv = uart_rx.front();
        log_uart('>', uart_rx.data(), 1);
        uart_rx.erase(0, 1);
        return rv;
    }
} // namespace serial

namespace time {
    Timebase timebase;
    void Timebase::Init() {}
    void Timebase::Isr() {}
    uint16_t Timebase::Millis() const { return uint16_t(uint64_t((now_s() - start_s) * 1000)); }
    bool Timebase::Elapsed(uint16_t start, uint16_t timeout) const { return uint16_t(Millis() - start) > timeout; }
} // namespace time

} // namespace modules

void Panic(ErrorCode ec) {
    application.Panic(ec);
}

namespace {

void trace_step() {
    static FILE *f = trace_path ? fopen(trace_path, "w") : nullptr;
    static double next = 0;
    const double t = now_s() - start_s;
    if (!f || t < next) {
        return;
    }
    static bool header = (fprintf(f, "t,tip0,tip1,tip2,tip3,tip4,finda,fsensor,idler,selector,pulley,extruder,extruded,conflict\n"), true);
    (void)header;
    next = t + 0.05;
    fprintf(f, "%.3f,%.2f,%.2f,%.2f,%.2f,%.2f,%d,%d,%.1f,%.1f,%.2f,%.2f,%.2f,%.2f\n", t, tip[0], tip[1], tip[2], tip[3], tip[4],
        finda_state, fsensor_state, idler_deg(), selector_mm(), motors[0].steps / pulley_steps_per_mm, extruder_mm, extruded_mm, conflict_mm);
    fflush(f);
}

/// Report what the filaments are doing in a readable form
void report_step() {
    static uint8_t last_command = 0xff;
    static uint8_t last_progress = 0xff;
    static uint16_t last_error = 0xffff;
    static int last_idler = -2;
    static bool last_fully = false;
    auto *cmd = application.currentCommand;
    const uint8_t progress = uint8_t(cmd->State());
    const uint16_t error = uint16_t(cmd->Error());
    bool fully = false;
    const int idler = idler_slot(fully);
    if (progress != last_progress || error != last_error) {
        event("progress %u error 0x%04x | tips %.1f %.1f %.1f %.1f %.1f", progress, error, tip[0], tip[1], tip[2], tip[3], tip[4]);
        last_progress = progress;
        last_error = error;
    }
    (void)last_command;
    if (!mm::motion.QueueEmpty(mm::Idler)) {
        return; // passing by the other slots
    }
    if (idler != last_idler || (idler >= 0 && fully != last_fully)) {
        event("idler %s slot %d | conflict %.1f mm", idler < 0 ? "released" : fully ? "engaged"
                                                                                      : "half engaged",
            idler, conflict_mm);
        last_idler = idler;
        last_fully = fully;
        conflict_mm = 0;
    }
}

} // namespace

int main(int argc, char **argv) {
    global_argv = argv;
    double sensor_to_gears = 0, gears_to_nozzle = 340, ptfe = 420;
    for (int i = 1; i + 1 < argc; i += 2) {
        const std::string a = argv[i];
        const char *v = argv[i + 1];
        if (a == "--uart") {
            uart_path = v;
        } else if (a == "--script") {
            script_path = v;
        } else if (a == "--eeprom") {
            eeprom_path = v;
        } else if (a == "--trace") {
            trace_path = v;
        } else if (a == "--uart-log") {
            uart_log_path = v;
        } else if (a == "--control") {
            control_path = v;
        } else if (a == "--clock") {
            int fd;
            while ((fd = open(v, O_RDONLY | O_CLOEXEC)) < 0 || lseek(fd, 0, SEEK_END) < off_t(sizeof(int64_t))) {
                usleep(100'000);
            }
            shared_clock = static_cast<const int64_t *>(mmap(nullptr, sizeof(int64_t), PROT_READ, MAP_SHARED, fd, 0));
        } else if (a == "--ptfe") {
            ptfe = atof(v);
        } else if (a == "--sensor-to-gears") {
            sensor_to_gears = atof(v);
        } else if (a == "--gears-to-nozzle") {
            gears_to_nozzle = atof(v);
        } else {
            fprintf(stderr, "unknown argument %s\n", argv[i]);
            return 1;
        }
    }
    fsensor_x = finda_x + ptfe;
    gears_x = fsensor_x + sensor_to_gears;
    nozzle_x = gears_x + gears_to_nozzle;
    start_s = now_s();

    // Filaments are ready in all slots, 13 mm in front of the cutting edge like after preloading
    std::fill(std::begin(tip), std::end(tip), 20);
    std::fill(std::begin(length), std::end(length), INFINITY);
    if (const char *tips = getenv("MMU_TIPS")) {
        sscanf(tips, "%lf %lf %lf %lf %lf", &tip[0], &tip[1], &tip[2], &tip[3], &tip[4]);
    }
    if (const char *lengths = getenv("MMU_LENGTHS")) {
        sscanf(lengths, "%lf %lf %lf %lf %lf", &length[0], &length[1], &length[2], &length[3], &length[4]);
    }
    if (const char *steps = getenv("MMU_MOTORS")) {
        sscanf(steps, "%d %d", &motors[config::Selector].steps, &motors[config::Idler].steps);
    } else {
        for (int i = 0; i < config::toolCount; i++) {
            if (tip[i] >= finda_x) { // a loaded filament holds the selector in place
                motors[config::Selector].steps = int32_t(config::selectorSlotPositions[i].v * selector_steps_per_mm);
            }
        }
    }
    memset(eeprom_data, 0xff, sizeof(eeprom_data));
    if (eeprom_path) {
        if (FILE *f = fopen(eeprom_path, "rb")) {
            (void)!fread(eeprom_data, 1, sizeof(eeprom_data), f);
            fclose(f);
        }
    }

    if (uart_path) {
        uart.connect(uart_path);
    }
    if (script_path) {
        script.connect(script_path);
    }
    if (control_path) {
        mkfifo(control_path, 0600);
        control_fd = open(control_path, O_RDWR | O_NONBLOCK | O_CLOEXEC);
    }
    event("connected, filament sensor at %.1f, extruder gears at %.1f, nozzle at %.1f mm", fsensor_x, gears_x, nozzle_x);

    // The same order as in main.cpp of the MMU firmware
    mg::globals.Init();
    mm::Init();
    update_sensors();
    for (double t = now_s(); now_s() < t + 0.2;) {
        mf::finda.Step();
    }
    logic::startUp.Reset(0);
    mi::idler.Init();
    ms::selector.Init();
    uart.rx.clear();

    constexpr double timer_s = 1.0 / (F_CPU / config::stepTimerFrequencyDivider);
    double motion_s = now_s();
    for (;;) {
        // stepper interrupt
        for (const double now = now_s(); motion_s < now;) {
            const auto next = mm::motion.Step();
            motion_s = next ? motion_s + next * timer_s : std::max(motion_s + 128e-6, now);
        }

        uart_step();
        if (script_path) {
            script_step();
        }
        control_step();
        if (now_s() > button_release_s) {
            button_adc = 1023;
        }
        update_sensors();

        mb::buttons.Step();
        ml::leds.Step();
        mf::finda.Step();
        mfs::fsensor.Step();
        mi::idler.Step();
        ms::selector.Step();
        mpu::pulley.Step();
        mui::userInput.Step();
        application.Step();

        report_step();
        trace_step();
        usleep(200);
    }
}
