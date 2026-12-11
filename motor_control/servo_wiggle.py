# /// script
# dependencies = ["pyserial>=3.5,<4"]
# ///

import argparse
import math
import struct
import time


HEADER = b"\xff\xff"
READ = 0x02
WRITE = 0x03
ID_REGISTER = 0x05
LOCK_REGISTER = 0x37
MAX_ANGLE_REGISTER = 0x0B
PHASE_REGISTER = 0x12
FULL_ANGLE_FEEDBACK = 0x10
MODE_REGISTER = 0x21
STEP_MODE = 3
POSITION_SIGN_BIT = 0x8000
TICKS_PER_TURN = 4096
DEGREES_PER_TICK = 360 / TICKS_PER_TURN
FINE_SPEED_UNITS = 0x04
ACCELERATION_UNIT = 100 * DEGREES_PER_TICK
POSITION_TOLERANCE_TICKS = 3
ZERO_TIMEOUT_SECONDS = 60
SWING_TIMEOUT_SECONDS = 5
ST_BAUD_RATES = (1_000_000, 500_000, 250_000, 128_000, 115_200, 76_800, 57_600, 38_400)


class ServoReplyError(OSError):
    pass


class ServoNoReplyError(ServoReplyError):
    pass


class ServoStatusError(OSError):
    pass


def packet(servo_id, instruction, parameters):
    body = bytes((servo_id, len(parameters) + 2, instruction)) + parameters
    return HEADER + body + bytes((~sum(body) & 0xff,))


def format_position(ticks):
    return f"tick {ticks} ({ticks * 360 / TICKS_PER_TURN:.2f}°)"


def decode_position(data):
    raw = int.from_bytes(data, "little")
    magnitude = raw & (POSITION_SIGN_BIT - 1)
    return -magnitude if raw & POSITION_SIGN_BIT else magnitude


class Servo:
    def __init__(self, port, servo_id, *, speed=None, acceleration=None):
        self.port = port
        self.id = servo_id
        self.acknowledge_writes = True
        self.requested_speed = speed
        self.requested_acceleration = acceleration
        self.motion_speed = 100
        self.motion_acceleration = 5

    def exchange(self, instruction, parameters, reply_size):
        self.port.reset_input_buffer()
        request = packet(self.id, instruction, parameters)
        if self.port.write(request) != len(request):
            raise OSError("Incomplete serial write")
        if reply_size is None:
            return

        expected = HEADER + bytes((self.id, reply_size + 2))
        frame_size = reply_size + 6
        window = bytearray()
        received = bytearray()
        deadline = time.monotonic() + self.port.timeout
        while time.monotonic() < deadline:
            chunk = self.port.read(1)
            if not chunk:
                break
            if len(received) < 24:
                received.extend(chunk)
            window.extend(chunk)
            if len(window) > frame_size:
                del window[0]
            # A sliding window can recover a header split across reads or preceded by stray bytes.
            if len(window) != frame_size or not window.startswith(expected):
                continue
            if window == request or (sum(window[2:]) & 0xff) != 0xff:
                continue
            status = window[4]
            if status:
                raise ServoStatusError(f"Servo ID {self.id} reported status 0x{status:02x}")
            return bytes(window[5:-1])

        register = f"register 0x{parameters[0]:02x}"
        if received:
            raise ServoReplyError(
                f"No valid reply from servo ID {self.id} for {register}. "
                f"Received bytes: {received.hex(' ')}."
            )
        raise ServoNoReplyError(
            f"No reply from servo ID {self.id} for {register}. "
            "Check external servo power and jumper B, then try --scan."
        )

    def read(self, address, size):
        return self.exchange(READ, bytes((address, size)), size)

    def write(self, address, data):
        self.exchange(WRITE, bytes((address,)) + data, 0 if self.acknowledge_writes else None)

    def move(self, target):
        # Acceleration, target position, reserved word, and speed.
        encoded = (POSITION_SIGN_BIT | -target) if target < 0 else target
        self.write(0x29, struct.pack("<BHHH", self.motion_acceleration, encoded, 0, self.motion_speed))

    def configure_motion_profile(self, phase):
        if self.requested_speed is not None:
            speed_unit = DEGREES_PER_TICK * (1 if phase & FINE_SPEED_UNITS else 50)
            if self.requested_speed > (POSITION_SIGN_BIT - 1) * speed_unit:
                raise ValueError(f"Requested speed is outside the register range for servo ID {self.id}.")
            self.motion_speed = max(1, round(self.requested_speed / speed_unit))
        if self.requested_acceleration is not None:
            self.motion_acceleration = max(1, round(self.requested_acceleration / ACCELERATION_UNIT))


def scan(port, baud_rates, preferred_id):
    other_ids = (servo_id for servo_id in range(254) if servo_id != preferred_id)
    ids = (preferred_id, *other_ids)
    port.timeout = 0.03
    for baud in baud_rates:
        port.baudrate = baud
        print(f"Checking {baud:,} baud...", flush=True)
        for servo_id in ids:
            try:
                Servo(port, servo_id).read(0x38, 2)
            except ServoReplyError:
                continue
            except ServoStatusError as error:
                print(error)
            print(f"Servo ID {servo_id} responded at {baud:,} baud. Use --id {servo_id} --baud {baud}.")
            return
    raise OSError("No servo responded. Check the separate power supply, jumper B, and the servo cable.")


def check_position(servo, baud, samples):
    mode = servo.read(MODE_REGISTER, 1)[0]
    label = "Remaining step" if mode == STEP_MODE else "Standard ST position"
    valid = 0
    for sample in range(1, samples + 1):
        if sample > 1:
            time.sleep(0.1)
        try:
            data = servo.read(0x38, 2)
        except (ServoReplyError, ServoStatusError) as error:
            print(f"[{sample}/{samples}] {error}", flush=True)
        else:
            valid += 1
            position = decode_position(data)
            print(
                f"[{sample}/{samples}] Servo ID {servo.id} returned a valid position reply "
                f"at {baud:,} baud. {label}: {format_position(position)}. "
                f"Position bytes: {data.hex(' ')}.",
                flush=True,
            )
    if valid != samples:
        raise OSError(f"{valid}/{samples} healthy position replies. Resolve the link before sending motion commands.")


def set_id(servo, new_id):
    if servo.read(ID_REGISTER, 1) != bytes((servo.id,)):
        raise OSError(f"Could not verify the current ID {servo.id}.")
    replacement = Servo(servo.port, new_id)
    try:
        replacement.read(ID_REGISTER, 1)
    except ServoNoReplyError:
        pass
    else:
        raise OSError(f"ID {new_id} is already in use. Connect only the servo you want to change.")

    # Verify register writes by reading them back. The ID write can change the ACK's address.
    servo.acknowledge_writes = replacement.acknowledge_writes = False
    active = servo
    try:
        servo.write(LOCK_REGISTER, b"\x00")
        if servo.read(LOCK_REGISTER, 1) != b"\x00":
            raise OSError("Could not verify that the servo EEPROM unlocked.")
        servo.write(ID_REGISTER, bytes((new_id,)))
        time.sleep(0.05)
        if replacement.read(ID_REGISTER, 1) != bytes((new_id,)):
            raise OSError(f"Could not verify the new ID {new_id}.")
        active = replacement
    finally:
        # Even if verification was interrupted, the ID write may have taken effect.
        if active is servo:
            try:
                if replacement.read(ID_REGISTER, 1) == bytes((new_id,)):
                    active = replacement
            except ServoReplyError:
                pass
            except ServoStatusError:
                active = replacement
        active.write(LOCK_REGISTER, b"\x01")
        if active.read(LOCK_REGISTER, 1) != b"\x01":
            raise OSError(f"Could not verify that the EEPROM lock was restored on ID {active.id}.")
    print(f"Changed servo ID {servo.id} to {new_id} and verified the EEPROM lock.")


def prepare_motion(servo, target, *, relative):
    if servo.read(0x02, 1) != b"\x00":
        raise ValueError(f"Servo ID {servo.id} must use the little-endian ST-series protocol.")
    response_level, minimum, maximum = struct.unpack("<BHH", servo.read(0x08, 5))
    servo.acknowledge_writes = response_level == 1
    resolution, _, mode = struct.unpack("<BHB", servo.read(0x1e, 4))
    if mode == STEP_MODE:
        raise ValueError(f"Power-cycle servo ID {servo.id} to restore position mode before homing again.")
    if mode != 0 or resolution != 1:
        raise ValueError(f"Servo ID {servo.id} needs position mode with standard resolution.")
    if minimum != 0 or (maximum and not target <= maximum < TICKS_PER_TURN):
        raise ValueError(f"Servo ID {servo.id} cannot move from tick 0 to {target} within its angle limits.")
    phase = servo.read(PHASE_REGISTER, 1)[0]
    servo.configure_motion_profile(phase)
    if maximum == 0 and not (phase & FULL_ANGLE_FEEDBACK):
        raise ValueError(f"Servo ID {servo.id} needs full-angle feedback before homing in multi-turn mode.")
    if relative:
        if maximum not in (0, TICKS_PER_TURN - 1):
            raise ValueError(f"Servo ID {servo.id} has custom angle limits that prevent a swing through zero.")
        if servo.read(LOCK_REGISTER, 1) != b"\x01":
            raise ValueError(f"Servo ID {servo.id} must have its EEPROM locked for a temporary mode change.")
    position = decode_position(servo.read(0x38, 2))
    if maximum and not minimum <= position <= maximum:
        raise ValueError(f"Servo ID {servo.id} starts outside its configured angle limits.")
    return position, servo.read(0x28, 1) == b"\x01", maximum


def enable_step_mode(servo, maximum):
    if maximum:
        servo.write(MAX_ANGLE_REGISTER, b"\x00\x00")
        if servo.read(MAX_ANGLE_REGISTER, 2) != b"\x00\x00":
            raise OSError(f"Servo ID {servo.id} did not accept the angle limits required for step mode.")
    servo.write(MODE_REGISTER, bytes((STEP_MODE,)))
    if servo.read(MODE_REGISTER, 1) != bytes((STEP_MODE,)):
        raise OSError(f"Servo ID {servo.id} did not enter relative step mode.")


def wait_for_position(servos, target, timeout, tolerance=POSITION_TOLERANCE_TICKS):
    deadline = time.monotonic() + timeout
    while True:
        measured = {}
        pending = []
        for servo in servos:
            position = decode_position(servo.read(0x38, 2))
            measured[servo.id] = position
            if abs(position - target) > tolerance:
                pending.append(f"ID {servo.id} at {format_position(position)}, outside tolerance")
            elif servo.read(0x42, 1) != b"\x00":
                pending.append(f"ID {servo.id} at {format_position(position)}, still reports motion")
        if not pending:
            return measured
        if time.monotonic() >= deadline:
            details = " | ".join(pending)
            raise OSError(f"Target {format_position(target)}. After {timeout:g} s: {details}.")
        time.sleep(0.1)


def wait_for_step(servo, delta, tolerance):
    deadline = time.monotonic() + SWING_TIMEOUT_SECONDS
    started = abs(delta) <= POSITION_TOLERANCE_TICKS
    peak_speed = 0
    while True:
        feedback = servo.read(0x38, 4)
        remaining = decode_position(feedback[:2])
        peak_speed = max(peak_speed, abs(decode_position(feedback[2:])))
        if abs(remaining) > abs(delta) + tolerance:
            raise OSError(f"Servo ID {servo.id} reported an unexpected step distance of {remaining} ticks.")
        if abs(remaining) > tolerance or servo.read(0x42, 1) != b"\x00":
            started = True
        elif started:
            return remaining, peak_speed
        if time.monotonic() >= deadline:
            raise OSError(f"Servo ID {servo.id} did not finish its {delta:+d}-tick step ({remaining:+d} ticks remaining).")
        time.sleep(0.02)


def home(servos, starting_states):
    group = ", ".join(str(servo.id) for servo in servos)
    print(f"Moving servo IDs {group} to tick 0.", flush=True)
    for servo, (position, torque_enabled, _) in zip(servos, starting_states):
        if not torque_enabled:
            servo.move(position)
            servo.write(0x28, b"\x01")
        servo.move(0)
    return wait_for_position(servos, 0, ZERO_TIMEOUT_SECONDS)


def probe_motion(servo, degrees, interval):
    target = round(degrees * TICKS_PER_TURN / 360)
    state = prepare_motion(servo, target, relative=False)
    home([servo], [state])
    tolerance = min(POSITION_TOLERANCE_TICKS, target // 2)
    for position in (target, 0):
        print(f"Servo ID {servo.id} moving to {format_position(position)}.", flush=True)
        servo.move(position)
        measured = wait_for_position([servo], position, SWING_TIMEOUT_SECONDS, tolerance)
        print(f"Servo ID {servo.id} measured absolute position: {format_position(measured[servo.id])}.", flush=True)
        if position:
            time.sleep(interval)


def wiggle(servos, degrees, interval, repeat=False):
    target = round(degrees * TICKS_PER_TURN / 360)
    starting_states = [prepare_motion(servo, target, relative=True) for servo in servos]
    positions = home(servos, starting_states)
    for servo, (_, _, maximum) in zip(servos, starting_states):
        enable_step_mode(servo, maximum)

    tolerance = min(POSITION_TOLERANCE_TICKS, target // 2)
    next_move_at = time.monotonic()
    while True:
        for servo in servos:
            for position in (target, -target, 0):
                delay = next_move_at - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
                next_move_at = time.monotonic() + interval
                delta = position - positions[servo.id]
                print(f"Servo ID {servo.id} moving {delta:+d} ticks toward {format_position(position)}.", flush=True)
                if delta:
                    servo.move(delta)
                    remaining, peak_speed = wait_for_step(servo, delta, tolerance)
                    positions[servo.id] = position - remaining
                    print(f"Servo ID {servo.id} estimated position: {format_position(positions[servo.id])}. "
                          f"Peak sampled speed register: {peak_speed}.", flush=True)
        if not repeat:
            return


def main():
    parser = argparse.ArgumentParser(description="Move ST3215 servos to tick 0, then swing each in order.")
    parser.add_argument("--port", default="/dev/cu.usbmodem5B910435131")
    parser.add_argument("--id", type=int, action="append", help="Servo ID (default 1). Repeat to move multiple servos.")
    parser.add_argument("--baud", type=int, help="Baud rate (default 1000000, or all ST rates with --scan)")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="Read position from the selected ID")
    actions.add_argument("--scan", action="store_true", help="Find the first servo using read requests only")
    actions.add_argument("--home", action="store_true", help="Move the selected servos to tick 0 and finish")
    actions.add_argument("--probe-motion", action="store_true",
                         help="Test one servo with a positive move and absolute encoder feedback")
    actions.add_argument("--set-id", type=int, metavar="NEW_ID", help="Save a new ID with only one servo connected")
    parser.add_argument("--samples", type=int, help="Number of position reads with --check (default 1)")
    parser.add_argument("--degrees", type=float, default=5, help="Degrees from tick 0 (default 5)")
    parser.add_argument("--interval", type=float, default=2, help="Seconds between moves (default 2)")
    parser.add_argument("--speed", type=float, help="Travel speed limit in degrees per second")
    parser.add_argument("--acceleration", type=float, help="Acceleration in degrees per second squared")
    parser.add_argument("--repeat", action="store_true", help="Repeat the sequence until stopped")
    args = parser.parse_args()
    ids = args.id or [1]
    if any(not 0 <= servo_id <= 253 for servo_id in ids) or (args.baud is not None and args.baud <= 0):
        parser.error("Use a servo ID from 0 to 253 and a positive baud rate.")
    if len(set(ids)) != len(ids):
        parser.error("Specify each servo ID only once.")
    if (args.scan or args.probe_motion or args.set_id is not None) and len(ids) != 1:
        parser.error("Use a single --id with --scan, --probe-motion, or --set-id.")
    if not 0.1 <= args.degrees <= 15 or not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("Use --degrees between 0.1 and 15 and a positive, finite --interval.")
    if args.speed is not None and (not math.isfinite(args.speed) or args.speed <= 0):
        parser.error("Use a positive, finite --speed.")
    if args.acceleration is not None and not 0 < args.acceleration <= 254 * ACCELERATION_UNIT:
        parser.error(f"Use a positive --acceleration up to {math.floor(254 * ACCELERATION_UNIT)} degrees/s².")
    if args.samples is not None and (not args.check or args.samples < 1):
        parser.error("Use --samples with --check and a positive sample count.")
    if args.set_id is not None and (not 0 <= args.set_id <= 253 or args.set_id == ids[0]):
        parser.error("Use a new ID from 0 to 253 that differs from --id.")

    import serial

    baud = args.baud or ST_BAUD_RATES[0]
    try:
        with serial.Serial(args.port, baud, timeout=0.2, write_timeout=0.2, exclusive=True) as port:
            if args.scan:
                scan(port, (baud,) if args.baud is not None else ST_BAUD_RATES, ids[0])
            elif args.check:
                for servo_id in ids:
                    check_position(Servo(port, servo_id), baud, args.samples or 1)
            elif args.set_id is not None:
                set_id(Servo(port, ids[0]), args.set_id)
            else:
                servos = [
                    Servo(port, servo_id, speed=args.speed, acceleration=args.acceleration) for servo_id in ids
                ]
                if args.home:
                    starting_states = [prepare_motion(servo, 0, relative=False) for servo in servos]
                    positions = home(servos, starting_states)
                    details = ", ".join(
                        f"ID {servo_id} at {format_position(tick)}" for servo_id, tick in positions.items()
                    )
                    print(f"Settled near tick 0 ({details}).", flush=True)
                elif args.probe_motion:
                    probe_motion(servos[0], args.degrees, args.interval)
                else:
                    wiggle(servos, args.degrees, args.interval, args.repeat)
    except KeyboardInterrupt:
        if args.scan or args.check:
            print("\nDiagnostic stopped.")
        elif args.set_id is not None:
            parser.exit(1, "\nID change interrupted. Use --scan with this servo alone to check its current ID.\n")
        else:
            print("\nStopped sending commands. The servo holds its last target while powered.")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
