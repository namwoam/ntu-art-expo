# /// script
# dependencies = ["pyserial>=3.5,<4"]
# ///
"""假裝自己是樹莓派：用 USB 序列埠對 Mega 送指令，和 RPi 之後做的事完全一樣。

互動模式（按一個鍵送一個指令）：
    uv run rpi_console.py
照順序跑一串指令，每個都等到 _ok 或 error 才送下一個：
    uv run rpi_console.py run ack status raise_hand down_hand clap
不接硬體，用模擬的 Mega：
    uv run rpi_console.py --sim
"""

import argparse
import queue
import sys
import threading
import time
from pathlib import Path

BAUD = 115200
# 動作類指令做完才回 _ok，所以等久一點。
WAIT = {"raise_hand": 15, "down_hand": 15, "clap": 30, "eye_flash": 3, "eye_flask": 3}
KEYS = {
    "a": "ack", "s": "status",
    "r": "raise_hand", "d": "down_hand", "c": "clap",
    "e": "eye_on", "E": "eye_off", "f": "eye_flash",
    "l": "light_on", "L": "light_off",
    " ": "stop", "t": "torque on", "T": "torque off",
}
HELP = """按鍵：
  r 舉手 raise_hand    d 放下 down_hand    c 拍手 clap
  e 眼睛開 eye_on      E 眼睛關 eye_off     f 眼睛閃 eye_flash
  l 燈管開 light_on    L 燈管關 light_off
  a ack               s status
  空白鍵 stop（停在原地）  t / T 扭力開 / 關
  : 自己輸入指令       ? 顯示說明          q 離開"""


def find_port():
    ports = sorted(str(p) for p in Path("/dev").glob("cu.usbmodem*") if "5B91" not in p.name)
    ports += sorted(str(p) for p in Path("/dev").glob("cu.usbserial-*"))
    if len(ports) != 1:
        listing = "\n".join(f"  {p}" for p in ports) or "  （沒有）"
        sys.exit(f"錯誤：找到 {len(ports)} 個可能的 Mega 序列埠，請用 --port 指定：\n{listing}")
    return ports[0]


class Link:
    """序列埠或模擬 Mega；收到的每一行放進 lines，同時印出來。"""

    def __init__(self, port, sim):
        self.lines = queue.Queue()
        self.started = time.monotonic()
        self.sim = FakeMega(self._received) if sim else None
        if not sim:
            import serial
            try:
                self.serial = serial.Serial(port, BAUD, timeout=0.1)
            except serial.SerialException as error:
                sys.exit(f"錯誤：打不開 {port}（{error}）。test_panel 或 Arduino IDE 的序列埠監看視窗開著嗎？")
            threading.Thread(target=self._read_loop, daemon=True).start()

    def stamp(self):
        return f"{time.monotonic() - self.started:7.2f}s"

    def _received(self, line):
        mark = "✗" if line.startswith("error") else "✓" if line.endswith("_ok") or "_ok " in line or line == "ready" else " "
        print(f"\r{self.stamp()}  ← {mark} {line}", flush=True)
        self.lines.put(line)

    def _read_loop(self):
        buffer = b""
        while True:
            try:
                buffer += self.serial.read(256)
            except Exception as error:
                print(f"\r讀取中斷：{error}", flush=True)
                return
            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                line = raw.decode(errors="replace").strip()
                if line:
                    self._received(line)

    def send(self, command):
        print(f"\r{self.stamp()}  → {command}", flush=True)
        if self.sim:
            self.sim.receive(command)
        else:
            self.serial.write((command + "\n").encode())

    def wait_for(self, predicate, timeout):
        end = time.monotonic() + timeout
        while (left := end - time.monotonic()) > 0:
            try:
                line = self.lines.get(timeout=left)
            except queue.Empty:
                break
            if predicate(line):
                return line
        return None

    def drain(self):
        while not self.lines.empty():
            self.lines.get_nowait()


def answer_to(command):
    name = command.split()[0].lower()
    name = "eye_flash" if name == "eye_flask" else name
    if name == "torque":
        name = "torque_" + command.split()[1].lower()

    def matches(line):
        return line.startswith(name + "_ok") or line.startswith(f"error {name} ") or line.startswith("error unknown")
    return matches


def run_command(link, command):
    """送出並等回應，回傳 (回應, 秒數)。"""
    link.drain()
    began = time.monotonic()
    link.send(command)
    reply = link.wait_for(answer_to(command), WAIT.get(command.split()[0].lower(), 3))
    return reply, time.monotonic() - began


def wait_ready(link):
    print("等 Mega 重開機（打開序列埠會讓 Mega 重開）……", flush=True)
    if link.wait_for(lambda line: line == "ready", 5) is None:
        print("5 秒內沒收到 ready，可能已經開機過了，繼續。", flush=True)
        return
    # 開機時會慢慢回休息；等它做完，免得第一個指令收到 busy_boot。
    end = time.monotonic() + 15
    while time.monotonic() < end:
        reply, _ = run_command(link, "status")
        if reply and "job=none" in reply:
            return
        time.sleep(0.5)


def run_sequence(link, commands):
    wait_ready(link)
    results = []
    for command in commands:
        reply, seconds = run_command(link, command)
        ok = reply is not None and not reply.startswith("error")
        results.append((command, reply or "（逾時，沒有回應）", seconds, ok))
        if not ok and command.split()[0] in WAIT:
            print("動作失敗，後面的指令不跑了。", flush=True)
            break
    print("\n結果：")
    for command, reply, seconds, ok in results:
        print(f"  {'✓' if ok else '✗'} {command:<12} {seconds:5.1f}s  {reply}")
    return all(ok for *_, ok in results)


def read_key():
    if not sys.stdin.isatty():  # 用管線餵指令時（測試用）一次讀一個字
        return sys.stdin.read(1) or "q"
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def interactive(link):
    wait_ready(link)
    print(HELP, flush=True)
    while True:
        key = read_key()
        if key in ("q", "\x04"):
            return
        if key == "?":
            print(HELP, flush=True)
        elif key == ":":
            command = input("指令> ").strip()
            if command:
                link.send(command)
        elif key in KEYS:
            link.send(KEYS[key])


class FakeMega:
    """模擬 arduino_all.ino 的回應和大約的動作時間，給 --sim 用。"""

    def __init__(self, emit):
        self.emit = lambda text, delay=0.02: threading.Timer(delay, emit, (text,)).start()
        self.hand, self.job, self.eye, self.light, self.flashing = "unknown", "boot", False, False, False
        self.timer = None
        self.emit("ready", 0.3)
        self._run(1.5, lambda: setattr(self, "hand", "down"))

    def _run(self, seconds, done, reply=None):
        def finish():
            self.job = "none"
            done()
            if reply:
                self.emit(reply, 0)
        self.timer = threading.Timer(seconds, finish)
        self.timer.start()

    def _busy(self, name):
        if self.job == "none":
            return False
        self.emit(f"error {name} busy_{self.job}")
        return True

    def receive(self, line):
        words = line.lower().split()
        name = words[0] if words else ""
        if name == "ack":
            self.emit("ack_ok")
        elif name in ("eye_on", "eye_off"):
            if self.flashing:
                return self.emit(f"error {name} busy_eye_flash")
            self.eye = name == "eye_on"
            self.emit(f"{name}_ok")
        elif name in ("eye_flash", "eye_flask"):
            if self.flashing:
                return self.emit("error eye_flash busy_eye_flash")
            self.flashing = True
            threading.Timer(1.0, lambda: (setattr(self, "flashing", False), self.emit("eye_flash_ok", 0))).start()
        elif name in ("light_on", "light_off"):
            self.light = name == "light_on"
            self.emit(f"{name}_ok")
        elif name == "raise_hand":
            if self._busy(name):
                return
            if self.hand == "up":
                return self.emit("error raise_hand already_up")
            self.job = name
            self._run(2.8, lambda: setattr(self, "hand", "up"), "raise_hand_ok")
        elif name == "down_hand":
            if self._busy(name):
                return
            if self.hand == "down":
                return self.emit("error down_hand already_down")
            self.job = name
            self._run(2.8, lambda: setattr(self, "hand", "down"), "down_hand_ok")
        elif name == "clap":
            if self._busy(name):
                return
            if self.hand != "down":
                return self.emit(f"error clap {'hand_up' if self.hand == 'up' else 'not_at_rest'}")
            self.job = name
            self._run(7.0, lambda: None, "clap_ok")
        elif name == "stop":
            if self.timer:
                self.timer.cancel()
            self.job, self.hand = "none", "unknown"
            self.emit("stop_ok")
        elif name == "torque" and len(words) > 1 and words[1] in ("on", "off"):
            if words[1] == "off" and self.timer:
                self.timer.cancel()
                self.job = "none"
            self.hand = "unknown"
            self.emit(f"torque_{words[1]}_ok")
        elif name == "status":
            self.emit(f"status_ok hand={self.hand} job={self.job} eye={int(self.eye)} light={int(self.light)}")
        else:
            self.emit(f"error unknown {line.lower()}")


def main():
    parser = argparse.ArgumentParser(description="假裝是樹莓派，對 Mega 送指令。")
    parser.add_argument("--port", help="Mega 的序列埠（預設自動找）")
    parser.add_argument("--sim", action="store_true", help="不接硬體，用模擬的 Mega")
    sub = parser.add_subparsers(dest="mode")
    run = sub.add_parser("run", help="照順序跑一串指令，每個都等到回應")
    run.add_argument("commands", nargs="+", help="例如 ack status raise_hand down_hand clap")
    args = parser.parse_args()

    link = Link(None if args.sim else (args.port or find_port()), args.sim)
    try:
        if args.mode == "run":
            sys.exit(0 if run_sequence(link, args.commands) else 1)
        interactive(link)
    except KeyboardInterrupt:
        print("\nCtrl-C：送出 stop，手臂停在原地。", flush=True)
        link.send("stop")
        time.sleep(0.3)


if __name__ == "__main__":
    main()
