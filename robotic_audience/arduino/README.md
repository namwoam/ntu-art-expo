# Arduino Mega firmware

Open `robotic_audience/robotic_audience.ino` with the adjacent `MotionCore.h`. Target `arduino:avr:mega`, AVR core and Servo 1.3.0. The supplied build uses 15,594 bytes of flash and 851 bytes of static RAM. Source compilation and the host motion tests passed; no hardware upload or physical run has been performed.

Default layout: three robots / six positional servos on D2…D7. D22 is the normally closed RUN auxiliary loop, D23 the local normally open ARM button, A0 the microphone. STOP and ARM use internal pull-ups with dry contacts to ground. See [the circuit guide](../circuit/README.md).

## Calibration and startup

The control scale 5–85 corresponds to shoulder elevation −80°…+80°, not servo degrees. Measure each channel's safe endpoint PWM values using an unloaded bench setup before installing arms. Nominal values are approximately 907/2093 µs for right and reversed for left; they are illustrative and intentionally not marked calibrated in EEPROM.

While disarmed, send `CAL channel pulse_at_5 pulse_at_85` for each active channel 0…5, using measured values. Calibration is checksummed and stored in EEPROM. The firmware validates range and span but cannot prove the mechanical endpoint is safe. Right/left are interleaved by robot. A changed mechanism or replacement servo requires recalibration.

Use 115200 baud, newline-terminated ASCII. Start a host heartbeat (`PING` at least once per second), release the physical disconnect into RUN, hold the local ARM button and explicitly send `ARM`. All active channels must have stored calibration. The controller starts at rest. Opening STOP, losing heartbeat for 2.5 seconds, restarting the MCU or sending `DISARM` detaches all servo signals. Restore power and re-arm explicitly after an interruption; an AVR one-second watchdog also resets stalled firmware.

| Command | Behavior |
|---|---|
| `STATUS` | Robot count, armed state and calibration mask |
| `PING` | Heartbeat; replies `PONG` |
| `CAL ch a b` | Store measured endpoints while disarmed |
| `LAYOUT 3`, `4`, `6` | Select count while disarmed; six requires extra hardware |
| `ARM` / `DISARM` | Explicitly enable / detach outputs |
| `Q 0` | Raise one indexed robot (indices start at 0) |
| `KEY 2` / `KEY 3` | Raise a staggered subset, rotating selection |
| `SHOUT` | Staggered full-group raise |
| `TREMBLE` | Hold/raise with small shoulder oscillation |
| `QUIET` | Staggered drop to rest |
| `CLAP` | Prepare, two physical clap cycles, then park |
| `THRESHOLD high low` | Microphone peak-to-peak hysteresis; default 300 / 200 ADC counts |

The local microphone detects amplitude only. Student identity, question selection and semantic keywords must come from the host. The firmware controls shoulders, not head yaw or artwork lighting. Its motion core preserves palm ordering through interrupted claps and clamps logical commands to 5–85.

`host_console.py` supplies heartbeat and an interactive serial console. Install `pyserial`, then run `python3 host_console.py --port /dev/cu.usbmodemXXXX`. It never calibrates or arms automatically; type commands explicitly. On exit it sends `DISARM`. Without hardware, `python3 host_console.py --dry-run` checks console behavior without opening a port.

Rebuild from the repository root with `arduino-cli compile --fqbn arduino:avr:mega --output-dir robotic_audience/arduino/compiled robotic_audience/arduino/robotic_audience`. The C++ behavioral checks are in `scripts/robotic_audience/test_motion.cpp`; they exercise all layouts, timing, motion limits and 140 clap-interruption cases.
