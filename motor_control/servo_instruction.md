# Controlling two Feetech servos from macOS

This guide documents the setup tested on November 23–24, 2026. Both servos responded to position queries. Motion of servo 2 remained unconfirmed.

## Hardware and software

- Two Feetech STS3215-12V serial bus servos with IDs `1` and `2`.
- A Waveshare Bus Servo Adapter (A) connected to the Mac over USB, with its jumper in position **B**.
- A separate 12 V supply for the servos. Turn it off before connecting or disconnecting servo cables.
- `uv` and the [servo_wiggle.py](servo_wiggle.py) script. Run the commands below from the directory where you saved the script. `uv` installs the script's `pyserial` dependency automatically.

The script defaults to `/dev/cu.usbmodem5B910435131` at `1,000,000` baud. If the adapter appears under a different device name, use `ls /dev/cu.*` to find it and add `--port /dev/cu.usbmodemYOUR_DEVICE` to the script command.

## Verify both servo IDs

With both servos connected and powered, run a read-only position check. Expect a valid reply from each ID.

```sh
uv run servo_wiggle.py --check --id 1 --id 2
```

If the checks fail with both connected, power off and test each servo separately. Run the scan with one servo connected at a time. If both units report ID `1` when tested individually, connect only the unit that should become ID `2` and run the second command. Then reconnect both units and repeat the position check.

```sh
uv run servo_wiggle.py --scan --baud 1000000
uv run servo_wiggle.py --id 1 --set-id 2
```

## Run the motion sequence

Make sure both servo horns and any attached linkages can move freely. This command first homes both servos to encoder tick `0`. Servo `1` then moves to `+5°`, `−5°`, and back to `0°`, followed by servo `2`. The script spaces swing commands at least 10 seconds apart. It runs the sequence once unless you add `--repeat`.

```sh
uv run servo_wiggle.py --id 1 --id 2 --degrees 5 --interval 10
```

The `--home` option moves both servos to tick `0` and exits.

> **Not with arms attached.** Tick `0` sits on the 0/4095 wrap, so a homing move can take the long way round. For arm control, zeroing and safe motion, use [arm_control.py](arm_control.py) and [arm_control_guide.md](arm_control_guide.md), which put the arm's horizontal at tick `2048`.

```sh
uv run servo_wiggle.py --home --id 1 --id 2
```

## Troubleshooting

- **The script asks you to restore position mode.** The swing sequence leaves the servos in relative step mode. Turn the 12 V servo supply off and back on before homing or starting a new run. USB can stay connected, and the saved servo IDs persist.
- **Servo 2 appears stationary.** During the original test, servo 2 showed no visible motion even though the script logged estimated positions. After power-cycling the servo supply, use the command below to test ID `2` on its own. Watch the servo horn while the script reads the absolute encoder position during a `0° → +5° → 0°` move.

```sh
uv run servo_wiggle.py --probe-motion --id 2 --degrees 5 --interval 10
```
