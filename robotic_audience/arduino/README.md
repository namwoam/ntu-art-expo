# Firmware · one board per robot

Open `robotic_audience/robotic_audience.ino` with the adjacent `MotionCore.h`.
Target **`arduino:avr:leonardo`** or `arduino:avr:micro` (ATmega32U4), library
**FTServo 2.0.0**. The supplied build uses 17,560 bytes of flash (61%) and 818
bytes of static RAM (31%). It compiles clean with `--warnings all`. **Nothing has
been uploaded to hardware and no physical run has happened.**

```sh
arduino-cli lib install FTServo
arduino-cli compile --fqbn arduino:avr:leonardo --output-dir robotic_audience/arduino/compiled robotic_audience/arduino/robotic_audience
```

## Why not an Uno

The STS3215 is a **1 Mbps half-duplex TTL bus servo**, not a PWM servo. An Uno has
one hardware UART and it is wired to the USB bridge; `SoftwareSerial` cannot reach
1 Mbps. The ATmega32U4 has a separate USB CDC (`Serial`) *and* a free hardware
UART (`Serial1` on D0/D1), which is exactly what this needs.

Wiring per [sheet 4](../fabrication/sheet4_electrical.svg): D1 TX drives the bus
through 1 kΩ, D0 RX taps the bus directly, PSU 0 V bonds to board GND. D2 is the
STOP auxiliary (normally closed), D3 the local ARM button, A0 the microphone.
Both servos on a board share one bus as **ID 1 (right)** and **ID 2 (left)**; the
three buses are electrically separate, so those ids repeat on every robot.

## A safety difference from the old PWM build

A bus servo holds position in its own hardware. **Resetting or unplugging a board
does not limp the arms — only opening the 12 V disconnect does.** Torque is
therefore explicitly disabled in `setup()` before anything else, and on every
disarm path.

For the same reason the hardware watchdog was removed on this target: a WDT reset
on a Caterina-bootloader 32U4 can trap the board in the bootloader, which would
leave the arms locked with nothing driving them. That is worse than no watchdog.
The heartbeat timeout and the STOP loop are the safety path.

## Commissioning

1. `ID 0|1|2` — assign this board its robot, stored in EEPROM. The identity picks
   the raise target (76 / 80 / 84) and the group stagger offset, so the host can
   simply broadcast `SHOUT` to all three.
2. Set each servo's bus id **with only that servo connected**. Two servos sharing
   an id collide and neither answers.
3. `CAL ch a b` while disarmed, per channel 0 and 1, in **encoder steps** (0…4095,
   4096 steps per 360°), not microseconds. Measure the endpoints on an unloaded
   bench. Calibration is checksummed into EEPROM; the shipped values are
   deliberately not marked valid.
4. Start a host heartbeat (`PING` at least once a second), close the disconnect,
   hold the local ARM button, then send `ARM`.

115200 baud, newline-terminated ASCII.

| Command | Behaviour |
|---|---|
| `STATUS` | Robot identity, armed state, torque state, calibration mask |
| `PING` | Heartbeat; replies `PONG` |
| `TEMP` | Per-servo temperature and supply voltage — use it after `CLAP` |
| `ID n` | Assign robot identity 0–2 while disarmed |
| `CAL ch a b` | Store measured encoder endpoints while disarmed |
| `ARM` / `DISARM` | Enable / disable servo torque |
| `Q 0` | Raise this robot |
| `KEY n` | Raise (host chooses which boards to send it to) |
| `SHOUT` | Raise with this robot's own stagger offset |
| `TREMBLE` | Hold with small shoulder oscillation |
| `QUIET` | Staggered drop to rest |
| `CLAP` | Prepare, two physical clap cycles, then park |
| `THRESHOLD hi lo` | Microphone peak-to-peak hysteresis, default 300 / 200 |

Opening STOP, losing the heartbeat for 2.5 s, or sending `DISARM` disables torque
on both servos. Re-arm explicitly after any interruption.

## Motion timing

`RAISE` was retimed from 24 to **46 frames**. The old profile put 86% of the travel
into 37% of the time, commanding **0.154 s/60°** in its middle segment — faster than
any affordable servo, DS3218 (0.16) and STS3215 (0.222) included. Simply stretching
the total was not enough; the segment split had to be flattened too. The fastest
segment now commands 0.465 s/60°, a 1.36× margin against a loaded STS3215 and 2.09×
unloaded.

Verify after any edit to the profile constants:

```sh
python scripts/robotic_audience/check_raise_profile.py
```

It reads the constants straight out of `MotionCore.h`, so it cannot drift from the
firmware. Note that `ANTICIPATE` dips the right arm 2.5 control units below rest
before the raise starts — that dip is part of the travel, and leaving it out
understates the peak rate.

## Host and tests

`host_console.py` supplies the heartbeat and an interactive console; run one per
board. `python host_console.py --dry-run` checks console behaviour without hardware.

Behavioural tests are in `scripts/robotic_audience/test_motion.cpp` — all layouts,
timing, motion limits, 140 clap-interruption cases, per-board identity, and a new
rate-limit assertion covering defect 2. **They were not executed** during this
change; the machine had no host C++ compiler. Run them with:

```sh
g++ -std=c++17 -O2 -o test_motion scripts/robotic_audience/test_motion.cpp && ./test_motion
```

The timing windows in the test were recomputed from `RAISE_FRAMES` rather than
hard-coded, so they track the firmware.
