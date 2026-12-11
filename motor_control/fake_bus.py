"""arm_control.py --dry-run 用的模擬匯流排：兩顆假的 STS3215，不需要任何硬體。

只模擬 arm_control.py 會用到的暫存器。馬達以 goal speed（steps/s）朝目標移動，
忽略加速度；所以預覽的追隨誤差會比真實馬達小。
"""

import struct
import time

FULL_SPEED = 3400  # steps/s，speed = 0 時的速度


class FakeBus:
    def __init__(self, ids, starting_ticks=(1700, 2600)):
        self.timeout = 0.2
        self.baudrate = 1_000_000
        self.pending = bytearray()
        self.servos = {}
        for servo_id, tick in zip(ids, starting_ticks):
            memory = bytearray(256)
            memory[0x05], memory[0x08], memory[0x1E], memory[0x37] = servo_id, 1, 1, 1
            memory[0x3E], memory[0x3F] = 120, 28
            memory[0x09:0x0D] = struct.pack("<HH", 0, 4095)
            self.servos[servo_id] = {"memory": memory, "position": float(tick), "time": time.monotonic()}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def reset_input_buffer(self):
        self.pending.clear()

    def read(self, size=1):
        chunk = bytes(self.pending[:size])
        del self.pending[:size]
        return chunk

    def write(self, data):
        servo = self.servos.get(data[2])
        if servo is None:
            return len(data)
        self._advance(servo)
        memory, instruction, parameters = servo["memory"], data[4], data[5:-1]
        reply = b""
        if instruction == 0x02:
            address, size = parameters
            reply = bytes(memory[address:address + size])
        elif instruction == 0x03:
            address, payload = parameters[0], parameters[1:]
            if address == 0x28 and payload[0] == 128:
                servo["position"] = 2048.0
                memory[0x28] = 0
            else:
                memory[address:address + len(payload)] = payload
            self._advance(servo)
        body = bytes((data[2], len(reply) + 2, 0)) + reply
        self.pending += b"\xff\xff" + body + bytes((~sum(body) & 0xff,))
        return len(data)

    def _advance(self, servo):
        now = time.monotonic()
        elapsed, servo["time"] = now - servo["time"], now
        memory = servo["memory"]
        goal, = struct.unpack("<H", memory[0x2A:0x2C])
        speed, = struct.unpack("<H", memory[0x2E:0x30])
        if memory[0x28] == 1:
            step = (speed or FULL_SPEED) * elapsed
            servo["position"] += max(-step, min(step, goal - servo["position"]))
        memory[0x38:0x3A] = struct.pack("<H", round(servo["position"]))
        memory[0x42] = int(abs(goal - servo["position"]) > 1)
