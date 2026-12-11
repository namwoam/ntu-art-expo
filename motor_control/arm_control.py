# /// script
# dependencies = ["pyserial>=3.5,<4"]
# ///
"""雙手臂控制：歸零、舉手、拍手。

動作曲線逐格移植自 robotic_audience/arduino/robotic_audience/MotionCore.h，
所以這裡測到的，就是展演韌體會做的動作。使用方式見 arm_control_guide.md。
"""

import argparse
import json
import math
import struct
import time
from pathlib import Path

from servo_wiggle import (LOCK_REGISTER, STEP_MODE, TICKS_PER_TURN, Servo,
                          ServoReplyError, ServoStatusError, decode_position)

# ── 機構常數：必須與韌體 robotic_audience.ino / MotionCore.h 一致 ──────────────
# 實機接線：ID 2 = 右手、ID 1 = 左手（2026-12-11 使用者確認，和韌體 robotic_audience.ino 的 1 = 右手相反）。
RIGHT_ID, LEFT_ID = 2, 1
RIGHT_SIGN, LEFT_SIGN = +1, +1  # 仰角增加時 tick 增加(+1)或減少(-1)。2026-12-11 換零件後右手改成 +1
CENTER_TICK = 2048              # 歸零後，tick 2048 = 手臂水平朝前（仰角 0°）
TICKS_PER_DEG = TICKS_PER_TURN / 360

# 每隻手的 (最低, 最高) 仰角，順序是 (右手, 左手)。右手要能舉到 130°（過頭往後）。
SOFT = ((-90.0, 135.0), (-90.0, 90.0))   # 動作範圍
HARD = ((-95.0, 140.0), (-95.0, 95.0))   # 寫進馬達 EEPROM 的硬限位，比動作範圍多留 5°
CONTACT = 2.2       # 兩掌在同一圓弧上：右手必須比左手高至少 2.2°（使用者實測決定；韌體是 3.8°）


def elevation(control):
    return 2 * control - 90


REST = (elevation(12), elevation(6))           # (−66°, −78°)
OPEN = (elevation(54), elevation(36))          # (+18°, −18°)
CLOSE = (CONTACT / 2, -CONTACT / 2)            # (+1.1°, −1.1°)：兩掌剛好接觸
RAISE = (elevation(80), REST[1])               # (+70°, −78°)：右手舉起，左手不動

# 用 record 指令教過的姿勢存在這裡，會覆蓋上面的預設值。
POSES_FILE = Path(__file__).with_name("poses.json")
POSE_NAMES = {"rest": "休息", "raise": "舉手最高點", "clap_open": "拍手張開", "clap_close": "拍手合起（兩掌剛好貼上）"}

# ── 暫存器（STS3215）────────────────────────────────────────────────────────
REG_RESPONSE_LEVEL = 0x08
REG_ANGLE_LIMITS = 0x09     # 最小、最大角度限制，各 2 bytes（EEPROM）
REG_RESOLUTION = 0x1E       # 0x1E 解析度、0x1F 位置偏移（EEPROM）、0x21 模式
REG_TORQUE_ENABLE = 0x28    # 0 關、1 開、128 = 把目前位置設成 2048（中位校正）
REG_TORQUE_LIMIT = 0x30     # 0–1000，RAM，斷電後恢復
REG_POSITION = 0x38
REG_LOAD = 0x3C
REG_VOLTAGE = 0x3E
REG_TEMPERATURE = 0x3F
CALIBRATE_MIDPOINT = 128

# ── 串流參數（與 sendPose() 相同）───────────────────────────────────────────
TICK = 1 / 30               # 30 Hz，與韌體 tick 相同
ACCELERATION = 40           # WritePosEx 的 acc
MIN_SPEED, MAX_SPEED = 300, 3000  # steps/s
APPROACH_SPEED = 20.0       # 開機、goto 時的最高速度（°/s）
SPEED_CAP = 90.0            # 預設最高角速度（°/s）；超過的段落自動放慢，約 STS3215 空載極限的 1/3
MAX_SPEED_CEILING = 180.0   # --max-speed 最多只能設到這裡
TRACK_ABORT_DEG = 20.0      # 實際位置落後指令超過這個角度……
TRACK_ABORT_SECONDS = 0.3   # ……持續這麼久，就判定卡住或撞到，立即停住
MAX_TEMPERATURE = 60        # °C


class MotionAbort(Exception):
    pass


def clamp(value, low, high):
    return low if value < low else high if value > high else value


def lerp(a, b, p):
    return a + (b - a) * clamp(p, 0, 1)


class Arm:
    def __init__(self, servo, sign, name):
        self.servo, self.sign, self.name = servo, sign, name
        self.last_tick = None

    def to_tick(self, degrees):
        return round(CENTER_TICK + self.sign * degrees * TICKS_PER_DEG)

    def to_degrees(self, tick):
        return (tick - CENTER_TICK) / TICKS_PER_DEG * self.sign

    def tick(self):
        return decode_position(self.servo.read(REG_POSITION, 2))

    def angle(self):
        return self.to_degrees(self.tick())


def open_arm(port, servo_id, sign, name):
    servo = Servo(port, servo_id)
    for attempt in range(3):
        # 剛開埠時第一個封包偶爾會丟，重試幾次再判定沒回應。
        try:
            servo.acknowledge_writes = servo.read(REG_RESPONSE_LEVEL, 1)[0] == 1
            break
        except ServoReplyError as error:
            if attempt == 2:
                raise OSError(f"{name}（ID {servo_id}）沒有回應。12 V 有開嗎？{error}") from None
            time.sleep(0.1)
    resolution, _, mode = struct.unpack("<BHB", servo.read(REG_RESOLUTION, 4))
    if mode == STEP_MODE:
        raise ValueError(f"{name}（ID {servo_id}）還停在 servo_wiggle 的步進模式。請把 12 V 關掉再打開。")
    if mode != 0 or resolution != 1:
        raise ValueError(f"{name}（ID {servo_id}）不是標準位置模式（mode {mode}, resolution {resolution}）。")
    return Arm(servo, sign, name)


def safe_pose(pose, limit):
    """限制在每隻手的範圍內，並維持「右手比左手高 CONTACT」，與 MotionCore tick() 結尾相同。"""
    (right_low, right_high), (left_low, left_high) = limit
    right, left = clamp(pose[0], right_low, right_high), clamp(pose[1], left_low, left_high)
    if right - left < CONTACT:
        left = right - CONTACT
        if left < left_low:
            left, right = left_low, left_low + CONTACT
    return right, left


def outside(pose, limit):
    """回傳超出範圍的說明，沒超出就回傳 None。"""
    for name, value, (low, high) in zip(("右手", "左手"), pose, limit):
        if not low <= value <= high:
            return f"{name} {value:+.1f}° 超出 {low:+g}°～{high:+g}°"
    return None


class Motion:
    def __init__(self, right, left, slow, torque, max_speed=SPEED_CAP):
        self.arms = (right, left)
        self.slow, self.torque, self.max_speed = slow, torque, max_speed
        self.pose = None
        self.max_error = [0.0, 0.0]
        self.peak_speed = [0.0, 0.0]
        self.lagging_since = None
        self.last_send = None

    def enable(self):
        angles = []
        for arm in self.arms:
            temperature = arm.servo.read(REG_TEMPERATURE, 1)[0]
            if temperature >= MAX_TEMPERATURE:
                raise ValueError(f"{arm.name} {temperature} °C，太燙了，先讓它冷卻。")
            angles.append(arm.angle())
        problem = outside(angles, HARD)
        if problem:
            raise ValueError(f"{problem}。還沒歸零嗎？請先執行 zero。")
        for arm in self.arms:
            # 先把目標設成現在位置再上扭力，馬達就不會一開機就猛然跳動。
            arm.servo.write(REG_TORQUE_LIMIT, struct.pack("<H", self.torque))
            arm.last_tick = arm.tick()
            arm.servo.motion_speed, arm.servo.motion_acceleration = MIN_SPEED, ACCELERATION
            arm.servo.move(arm.last_tick)
            arm.servo.write(REG_TORQUE_ENABLE, b"\x01")
        self.pose = tuple(angles)
        print(f"扭力已開（上限 {self.torque / 10:g}%）。右手 {angles[0]:+.1f}°，左手 {angles[1]:+.1f}°。",
              flush=True)

    def send(self, pose, limit):
        pose = safe_pose(pose, limit)
        now = time.monotonic()
        elapsed = max(TICK, now - self.last_send) if self.last_send else None
        self.last_send = now
        for index, (arm, degrees) in enumerate(zip(self.arms, pose)):
            tick = arm.to_tick(degrees)
            steps_per_second = abs(tick - arm.last_tick) / TICK
            if elapsed:
                speed = abs(tick - arm.last_tick) / elapsed / TICKS_PER_DEG
                self.peak_speed[index] = max(self.peak_speed[index], speed)
            # 速度比這一格需要的快 40%，讓馬達跟著曲線走，而不是自己加減速。
            arm.servo.motion_speed = round(clamp(steps_per_second * 1.4, MIN_SPEED, MAX_SPEED))
            arm.servo.motion_acceleration = ACCELERATION
            arm.servo.move(tick)
            arm.last_tick = tick
        self.pose = pose

    def watch(self):
        worst = 0.0
        for index, arm in enumerate(self.arms):
            error = abs(arm.angle() - self.pose[index])
            self.max_error[index] = max(self.max_error[index], error)
            worst = max(worst, error)
        if worst <= TRACK_ABORT_DEG:
            self.lagging_since = None
        elif self.lagging_since is None:
            self.lagging_since = time.monotonic()
        elif time.monotonic() - self.lagging_since > TRACK_ABORT_SECONDS:
            raise MotionAbort(f"馬達落後指令 {worst:.1f}° 超過 {TRACK_ABORT_SECONDS:g} 秒：可能卡住、撞到或扭力不足。")

    def play(self, segments, *, limit=SOFT, slow=None):
        """segments：[(秒數, shape(t, 起點) -> (右, 左)), …]，秒數是展演速度下的時間。

        每一段都放慢 slow 倍；若某段仍超過 max_speed，只把那一段再放慢，拍手的節奏不受影響。
        """
        slow = self.slow if slow is None else slow
        plan, start, stretched = [], self.pose, []
        for index, (duration, shape) in enumerate(segments):
            peak, _ = preflight([(duration, shape)], start, limit)
            factor = max(slow, peak / self.max_speed)
            if factor > slow * 1.01:
                stretched.append(f"第 {index + 1} 段 1/{factor:.1f}")
            plan.append((duration, shape, factor))
            start = safe_pose(shape(duration, start), limit)
        if stretched:
            print(f"  為了不超過 {self.max_speed:g}°/s，自動放慢：{'、'.join(stretched)}", flush=True)

        steps = iter(plan)
        duration, shape, factor = next(steps)
        start, segment_began = self.pose, 0.0
        began = time.monotonic()
        while True:
            elapsed = time.monotonic() - began
            while elapsed >= segment_began + duration * factor:
                start = safe_pose(shape(duration, start), limit)
                segment_began += duration * factor
                following = next(steps, None)
                if following is None:
                    self.send(start, limit)
                    self.watch()
                    return
                duration, shape, factor = following
            self.send(shape((elapsed - segment_began) / factor, start), limit)
            self.watch()
            time.sleep(TICK - (time.monotonic() - began) % TICK)

    def move_to(self, pose, limit=SOFT):
        """以餘弦曲線慢慢移到指定姿勢，不受 --slow 影響。"""
        target = safe_pose(pose, limit)
        distance = max(abs(a - b) for a, b in zip(target, self.pose))
        if distance < 0.5:
            return
        self.play([smooth(target, max(1.0, distance * math.pi / 2 / APPROACH_SPEED))], limit=limit, slow=1)

    def freeze(self):
        """停在目前的實際位置，降低對障礙物的施力。"""
        for arm in self.arms:
            try:
                arm.servo.motion_speed = MIN_SPEED
                arm.servo.move(arm.tick())
            except (ServoReplyError, ServoStatusError, OSError) as error:
                print(f"{arm.name}無法停住：{error}")

    def report(self):
        for index, arm in enumerate(self.arms):
            print(f"  {arm.name}：最快指令 {self.peak_speed[index]:.0f}°/s，最大追隨誤差 {self.max_error[index]:.1f}°")
        print("馬達仍出力，保持在目前姿勢。執行 relax 可放鬆（裝了手臂時要先用手扶著）。")


# ── 動作曲線（時間單位：秒，展演速度）────────────────────────────────────────
def preflight(segments, start, limit, step=1 / 600):
    """動之前先算整段的最高角速度（展演速度下），回傳 (°/s, 第幾段)。"""
    peak, where, previous = 0.0, 0, safe_pose(start, limit)
    for index, (duration, shape) in enumerate(segments):
        segment_start = previous
        for k in range(1, math.ceil(duration / step) + 1):
            pose = safe_pose(shape(min(k * step, duration), segment_start), limit)
            speed = max(abs(a - b) for a, b in zip(pose, previous)) / step
            if speed > peak:
                peak, where = speed, index
            previous = pose
    return peak, where


def frames(n):
    return n / 30


def linear(target, duration):
    return duration, lambda t, s: (lerp(s[0], target[0], t / duration), lerp(s[1], target[1], t / duration))


def smooth(target, duration):
    def shape(t, s):
        p = (1 - math.cos(math.pi * clamp(t / duration, 0, 1))) / 2
        return s[0] + (target[0] - s[0]) * p, s[1] + (target[1] - s[1]) * p
    return duration, shape


def hold(duration, jitter=0.0):
    def shape(t, s):
        ms = t * 1000
        return s[0] + jitter * (.62 * math.sin(ms * .017) + .38 * math.sin(ms * .029)), s[1]
    return duration, shape


def raise_hand(height, hold_seconds, tremble):
    """ANTICIPATE → RAISE → HOLD/TREMBLE → DROP：只有右手舉起，左手留在休息位置。"""
    def anticipate(t, s):
        return lerp(s[0], s[0] - 5, t / frames(9)), lerp(s[1], RAISE[1], t / frames(12))

    def rise(t, s):
        f = t * 30
        span = height - s[0]
        a, b = s[0] + span * 0.10, s[0] + span * 0.88
        over = min(height + 3, SOFT[0][1])
        if f <= 10:
            right = lerp(s[0], a, f / 10)
        elif f <= 37:
            right = lerp(a, b, (f - 10) / 27)
        elif f <= 42:
            right = lerp(b, over, (f - 37) / 5)
        else:
            right = lerp(over, height, (f - 42) / 4)
        return right, RAISE[1]

    return [(frames(12), anticipate), (frames(46), rise),
            hold(hold_seconds, 4.0 if tremble else 1.2), linear(REST, frames(14))]


def clap_close(gap):
    """拍手合起的位置：教的 clap_close 再留 gap° 間隙，按兩手各自的行程分配。"""
    travel_right, travel_left = OPEN[0] - CLOSE[0], CLOSE[1] - OPEN[1]
    total = travel_right + travel_left
    return (CLOSE[0] + gap * travel_right / total, CLOSE[1] - gap * travel_left / total) if total else CLOSE


def clap(times, gap):
    """右手先舉到張開位置 → 左手跟上 → 拍 times 下（每拍 34 格：8 格合、10 格開、16 格停）→ 一起回休息。"""
    # 間隙按兩手各自的拍手行程分配：只有左手在拍時，間隙全部留在左手。
    close = clap_close(gap)

    def cycle(t, s):
        c = (t * 30) % 34
        p = clamp(c / 8 if c < 8 else 1 - (c - 8) / 10, 0, 1)
        return lerp(OPEN[0], close[0], p), lerp(OPEN[1], close[1], p)

    def right_up(t, s):
        return lerp(s[0], OPEN[0], t / frames(18)), s[1]

    def left_follows(t, s):
        return s[0], lerp(s[1], OPEN[1], t / frames(18))

    return [(frames(18), right_up), (frames(18), left_follows),
            (frames(34 * times), cycle), linear(REST, frames(26))]


# ── 姿勢 ──────────────────────────────────────────────────────────────────────
# 每個動作需要哪些已記錄的姿勢。預設值的角度基準和使用者的不同，所以動作一律不用預設值。
REQUIRED_POSES = {
    "rest": ("rest",), "goto": ("rest",), "check-direction": ("rest",),
    "raise": ("rest", "raise"), "clap": ("rest", "clap_open", "clap_close"),
    "demo": tuple(POSE_NAMES), "arduino": tuple(POSE_NAMES),
}


def read_poses():
    """讀 poses.json。回傳 (姿勢, 記錄時間, 問題清單)；只含檔案裡有的姿勢。"""
    saved = json.loads(POSES_FILE.read_text()) if POSES_FILE.exists() else {}
    poses = {name: (float(saved[name]["right"]), float(saved[name]["left"])) for name in POSE_NAMES if name in saved}
    recorded = {name: saved[name].get("recorded", "") for name in poses}
    problems = {}
    for name, pose in poses.items():
        problem = outside(pose, SOFT)
        if problem:
            problems[name] = problem
        elif pose[0] - pose[1] < CONTACT - 0.05:
            problems[name] = f"右手只比左手高 {pose[0] - pose[1]:.1f}°，小於 {CONTACT:g}°，兩掌會相撞"
    if "clap_open" in poses and "clap_close" in poses:
        (open_right, open_left), (close_right, close_left) = poses["clap_open"], poses["clap_close"]
        if close_left < open_left:
            problems["clap_close"] = f"合起時左手（{close_left:+.1f}°）比張開時（{open_left:+.1f}°）還低，拍手時左手會往下走"
        elif close_right > open_right:
            problems["clap_close"] = f"合起時右手（{close_right:+.1f}°）比張開時（{open_right:+.1f}°）還高，拍手時右手會往上走"
        elif (open_right, open_left) == (close_right, close_left):
            problems["clap_close"] = "和張開姿勢完全一樣，拍手不會動"
    return poses, recorded, problems


def apply_poses(poses):
    global REST, RAISE, OPEN, CLOSE
    REST, RAISE, OPEN, CLOSE = (poses.get(name, default) for name, default in
                                zip(POSE_NAMES, (REST, RAISE, OPEN, CLOSE)))


def show_poses():
    poses, recorded, problems = read_poses()
    print(f"{'':2}{'姿勢':<16}{'右手':>8}{'左手':>8}   記錄時間")
    for name, label in POSE_NAMES.items():
        mark = "✗ " if name in problems else "✓ " if name in poses else "  "
        if name in poses:
            right, left = poses[name]
            print(f"{mark}{label:<16}{right:+8.1f}{left:+8.1f}   {recorded[name]}")
        else:
            print(f"{mark}{label:<16}{'（還沒記錄）':>16}")
    for name, problem in problems.items():
        print(f"✗ {POSE_NAMES[name]}：{problem}。請重新記錄 {name}。")
    print(f"規則：右手任何時候都要比左手高至少 {CONTACT:g}°。右手範圍 {SOFT[0][0]:+g}°～{SOFT[0][1]:+g}°，"
          f"左手 {SOFT[1][0]:+g}°～{SOFT[1][1]:+g}°。")


def save_pose(name, right, left):
    saved = json.loads(POSES_FILE.read_text()) if POSES_FILE.exists() else {}
    # 一起記下當時的 ID 和方向：之後改了方向，產生 Arduino 程式時才知道這個姿勢要重教。
    saved[name] = {"right": round(right, 1), "left": round(left, 1), "recorded": time.strftime("%Y-%m-%d %H:%M"),
                   "ids": [RIGHT_ID, LEFT_ID], "signs": [RIGHT_SIGN, LEFT_SIGN]}
    POSES_FILE.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n")


def record_pose(arms, name, delay):
    print(f"記錄「{POSE_NAMES[name]}」：先執行 relax，用手把兩隻手臂扶到這個姿勢。")
    end = time.monotonic() + delay
    while (left_time := end - time.monotonic()) > 0:
        right, left = (arm.angle() for arm in arms)
        print(f"\033[2K{left_time:4.1f} 秒後記錄……  右手 {right:+6.1f}°  左手 {left:+6.1f}°", end="\r", flush=True)
        time.sleep(0.1)
    right, left = (arm.angle() for arm in arms)
    print(f"\033[2K記錄：右手 {right:+.1f}°  左手 {left:+.1f}°")
    # 一律照實儲存；有問題只標示出來。會動的指令在姿勢修好之前會被擋下。
    save_pose(name, right, left)
    print(f"已存到 {POSES_FILE.name}。\n")
    show_poses()


# 姿勢的索引 0 = 右手、1 = 左手。鍵盤左邊的 a/z 控制左手，右邊的 s/x 控制右手。
TEACH_KEYS = {"s": (0, 0.5), "x": (0, -0.5), "S": (0, 5), "X": (0, -5),
              "a": (1, 0.5), "z": (1, -0.5), "A": (1, 5), "Z": (1, -5)}
TEACH_SAVE = dict(zip("1234", POSE_NAMES))


def read_keys():
    """一次讀一個按鍵，不用按 Enter。輸入不是終端機時（測試用）就逐字讀。"""
    import sys
    if not sys.stdin.isatty():
        while (key := sys.stdin.read(1)):
            yield key
        return
    import termios
    import tty
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        while True:
            yield sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def teach(motion):
    """扭力開著，用鍵盤一點一點移動手臂，存成姿勢。比用手扶準確。"""
    motion.enable()
    target = safe_pose(motion.pose, SOFT)
    motion.move_to(target, limit=HARD)
    print("\n教姿勢模式（扭力開著，手臂會照按鍵移動）")
    print("  左手：a 上 0.5°  z 下 0.5°   A 上 5°  Z 下 5°")
    print("  右手：s 上 0.5°  x 下 0.5°   S 上 5°  X 下 5°")
    print("  存檔：1 休息  2 舉手最高點  3 拍手張開  4 拍手合起（兩掌剛好貼上）")
    print("  p 列出姿勢   q 結束（手臂停在原地）")
    print(f"  右手永遠會比左手高至少 {CONTACT:g}°，左手往上推到底就是兩掌接觸。\n")
    for key in read_keys():
        if key in TEACH_KEYS:
            index, step = TEACH_KEYS[key]
            wanted = list(motion.pose)
            wanted[index] += step
            target = safe_pose(wanted, SOFT)
            if target == motion.pose:
                print("\033[2K已到極限", end="\r", flush=True)
                continue
            motion.play([smooth(target, max(0.15, abs(step) * math.pi / 2 / APPROACH_SPEED))], slow=1)
            right, left = (arm.angle() for arm in motion.arms)
            print(f"\033[2K指令 右 {motion.pose[0]:+6.1f}° 左 {motion.pose[1]:+6.1f}°   "
                  f"實際 右 {right:+6.1f}° 左 {left:+6.1f}°", end="\r", flush=True)
        elif key in TEACH_SAVE:
            name = TEACH_SAVE[key]
            save_pose(name, *motion.pose)
            print(f"\033[2K已存「{POSE_NAMES[name]}」：右 {motion.pose[0]:+.1f}°  左 {motion.pose[1]:+.1f}°")
        elif key == "p":
            print("\033[2K", end="")
            show_poses()
        elif key in "qQ":
            break
    print("\n結束教姿勢。手臂停在原地，扭力仍開著。")


# ── 指令 ──────────────────────────────────────────────────────────────────────
def crossing(start, end):
    """韌體讓兩顆馬達用同樣的速度各自走直線；回傳途中右手比左手高最少的角度。"""
    distance = max(abs(b - a) for a, b in zip(start, end))
    worst = start[0] - start[1]
    for step in range(1, 201):
        travelled = distance * step / 200
        right, left = (a + math.copysign(min(abs(b - a), travelled), b - a) for a, b in zip(start, end))
        worst = min(worst, right - left)
    return worst


def export_arduino(name, gap, force):
    """用 poses.json 和目前的 ID、方向、範圍，產生一塊 Arduino 的程式。不用接硬體。"""
    saved = json.loads(POSES_FILE.read_text())
    stale = [name_ for name_ in POSE_NAMES
             if saved[name_].get("ids") != [RIGHT_ID, LEFT_ID] or saved[name_].get("signs") != [RIGHT_SIGN, LEFT_SIGN]]
    if stale:
        raise ValueError(f"這些姿勢不是用目前的 ID（右 {RIGHT_ID}、左 {LEFT_ID}）和方向（右 {RIGHT_SIGN:+d}、"
                         f"左 {LEFT_SIGN:+d}）教的：{'、'.join(stale)}。方向或 ID 改過，請重新 teach。")
    shut = clap_close(gap)
    poses = {"休息": REST, "舉手": RAISE, "拍手張開": OPEN, "拍手合起": shut}
    for label, pose in poses.items():
        if outside(pose, SOFT) or pose[0] - pose[1] < CONTACT - 0.05:
            raise ValueError(f"「{label}」({pose[0]:+.1f}, {pose[1]:+.1f}) 超出範圍或兩掌太近。")
    # 韌體的 REST、RAISE、CLAP 隨時都可能被叫到，所以每兩個姿勢之間都要檢查。
    # CLAP 是右手先到張開位置、左手再跟上，所以中間多一個只有右手到位的姿勢。
    for start_label, start in poses.items():
        for end_label, end in poses.items():
            if start is end:
                continue
            path = [start, (OPEN[0], start[1]), end] if end is OPEN else [start, end]
            worst = min(crossing(a, b) for a, b in zip(path, path[1:]))
            if worst < CONTACT - 0.05:
                raise ValueError(f"從「{start_label}」到「{end_label}」途中右手只比左手高 {worst:+.1f}°，"
                                 f"兩掌會相撞。請調整這兩個姿勢。")
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "arduino_all"))
    from make_board import write_board
    target = write_board(name, {
        "ids": (RIGHT_ID, LEFT_ID), "signs": (RIGHT_SIGN, LEFT_SIGN), "ranges": SOFT,
        "rest": REST, "raise": RAISE, "open": OPEN, "shut": shut,
        "note": f"拍手合起比教的 clap_close 多留 {gap:g}° 間隙。",
    }, force)
    print(f"已產生：{target}")
    print(f"  右手 ID {RIGHT_ID}，方向 {RIGHT_SIGN:+d}；左手 ID {LEFT_ID}，方向 {LEFT_SIGN:+d}")
    for label, (right, left) in poses.items():
        print(f"  {label:<6}右 {right:+6.1f}°  左 {left:+6.1f}°")
    print("用 Arduino IDE 打開這個 .ino 燒錄。")


def show_status(arms, watch):
    while True:
        lines = []
        for arm in arms:
            servo = arm.servo
            tick = arm.tick()
            torque = servo.read(REG_TORQUE_ENABLE, 1)[0]
            low, high = struct.unpack("<HH", servo.read(REG_ANGLE_LIMITS, 4))
            offset = struct.unpack("<H", servo.read(REG_RESOLUTION + 1, 2))[0]
            offset = -(offset & 0x7FF) if offset & 0x800 else offset & 0x7FF
            volts = servo.read(REG_VOLTAGE, 1)[0] / 10
            temperature = servo.read(REG_TEMPERATURE, 1)[0]
            lines.append(f"{arm.name}(ID {servo.id}) 仰角 {arm.to_degrees(tick):+7.1f}°  tick {tick:4d}  "
                         f"扭力{'開' if torque else '關'}  限位 {low}–{high}  偏移 {offset:+d}  "
                         f"{volts:.1f} V  {temperature} °C")
        if not watch:
            print("\n".join(lines))
            return
        print("\033[2K" + " | ".join(line.split("  tick")[0] for line in lines), end="\r", flush=True)
        time.sleep(0.2)


def relax(arms):
    for arm in arms:
        arm.servo.write(REG_TORQUE_ENABLE, b"\x00")
    print("扭力已關，可以用手轉動。")


def unlocked(servo, action):
    servo.write(LOCK_REGISTER, b"\x00")
    if servo.read(LOCK_REGISTER, 1) != b"\x00":
        raise OSError(f"ID {servo.id} 的 EEPROM 無法解鎖。")
    try:
        action()
    finally:
        servo.write(LOCK_REGISTER, b"\x01")
        if servo.read(LOCK_REGISTER, 1) != b"\x01":
            raise OSError(f"ID {servo.id} 的 EEPROM 沒有重新上鎖，請斷電重開後用 status 檢查。")


def zero(arm, assume_yes):
    servo = arm.servo
    servo.write(REG_TORQUE_ENABLE, b"\x00")
    print(f"{arm.name}（ID {servo.id}）扭力已關。現在讀數 {arm.angle():+.1f}°。")
    print("請讓手臂停在 0° 參考位置（目前使用：自然下垂、靜止不動）。")
    if not assume_yes:
        input("扶好後按 Enter 寫入（Ctrl-C 取消）……")
    before = arm.tick()
    unlocked(servo, lambda: (servo.write(REG_TORQUE_ENABLE, bytes((CALIBRATE_MIDPOINT,))), time.sleep(0.1)))
    servo.write(REG_TORQUE_ENABLE, b"\x00")
    after = arm.tick()
    if abs(after - CENTER_TICK) > 2:
        raise OSError(f"歸零後讀到 tick {after}，不是 {CENTER_TICK}。請斷電重開再試一次。")
    print(f"完成：tick {before} → {after}。此位置現在是 0°，斷電後仍會記住。")


def set_limits(arms, clear):
    if not clear:
        problem = outside([arm.angle() for arm in arms], HARD)
        if problem:
            raise ValueError(f"{problem}，請先歸零再設限位。")
    for arm, (low_deg, high_deg) in zip(arms, HARD):
        low, high = (0, TICKS_PER_TURN - 1) if clear else sorted((arm.to_tick(low_deg), arm.to_tick(high_deg)))
        servo = arm.servo
        unlocked(servo, lambda: servo.write(REG_ANGLE_LIMITS, struct.pack("<HH", low, high)))
        if struct.unpack("<HH", servo.read(REG_ANGLE_LIMITS, 4)) != (low, high):
            raise OSError(f"{arm.name}的限位沒有寫入成功。")
        if not clear:
            print(f"{arm.name}：硬限位 tick {low}–{high}（{low_deg:+g}°～{high_deg:+g}°）")
    if clear:
        print("已清除限位（0–4095）。servo_wiggle.py 需要這個設定才能執行。")
    else:
        print("馬達自己會拒絕超出這個範圍的指令。")


def run_motion(motion, command, args):
    motion.enable()
    print(f"先慢慢回到休息姿勢（右 {REST[0]:+.0f}°、左 {REST[1]:+.0f}°）……", flush=True)
    motion.move_to(REST, limit=HARD)
    if command == "rest":
        pass
    elif command == "goto":
        target = safe_pose((args.right, args.left), SOFT)
        if target != (args.right, args.left):
            print(f"為了安全調整為：右 {target[0]:+.1f}°、左 {target[1]:+.1f}°")
        motion.move_to(target)
    elif command == "check-direction":
        print(f"1/3 只有右手（ID {RIGHT_ID}）往前抬 30°。如果它往後轉，馬上按 Ctrl-C。", flush=True)
        motion.move_to((REST[0] + 30, REST[1]))
        time.sleep(1.5)
        print(f"2/3 左手（ID {LEFT_ID}）也往前抬 30°。如果它往後轉，馬上按 Ctrl-C。", flush=True)
        motion.move_to((REST[0] + 30, REST[1] + 30))
        time.sleep(1.5)
        print("3/3 兩手回到休息位置。", flush=True)
        motion.move_to(REST)
    if command in ("raise", "demo"):
        height = args.height if command == "raise" and args.height is not None else RAISE[0]
        print(f"舉手到 {height:+.0f}°（速度 1/{motion.slow:g}）……", flush=True)
        motion.play(raise_hand(height, args.hold if command == "raise" else 2.0,
                               command == "raise" and args.tremble))
    if command == "demo":
        time.sleep(1.0)
    if command in ("clap", "demo"):
        times, gap = (args.times, args.gap) if command == "clap" else (4, 6.0)
        print(f"拍手 {times} 下，兩掌保留 {gap:g}° 間隙（速度 1/{motion.slow:g}）……", flush=True)
        motion.play(clap(times, gap))
    motion.report()


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--port", help="序列埠（預設自動尋找驅動板 /dev/cu.usbmodem*）")
    common.add_argument("--baud", type=int, default=1_000_000)
    common.add_argument("--dry-run", action="store_true", help="不接硬體，用模擬馬達預覽")
    moving = argparse.ArgumentParser(add_help=False)
    moving.add_argument("--slow", type=float, default=2.0,
                        help="放慢倍數：1 = 展演速度，2 = 一半速度（預設 2）")
    moving.add_argument("--torque", type=int, default=500, help="扭力上限 100–1000（預設 500 = 50%%）")
    moving.add_argument("--max-speed", type=float, default=SPEED_CAP,
                        help=f"最高角速度 °/s（預設 {SPEED_CAP:g}，最多 {MAX_SPEED_CEILING:g}）；超過的段落自動放慢")

    parser = argparse.ArgumentParser(description="機器人雙手臂：歸零、舉手、拍手。")
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status", parents=[common], help="讀取角度、溫度、電壓（不會動）")
    status.add_argument("--watch", action="store_true", help="持續顯示，Ctrl-C 結束")
    commands.add_parser("relax", parents=[common], help="關閉扭力")
    zero_parser = commands.add_parser("zero", parents=[common], help="把目前位置設為 0°（自然下垂）")
    zero_parser.add_argument("side", choices=("right", "left"))
    zero_parser.add_argument("--yes", action="store_true", help="不等待 Enter")
    limits = commands.add_parser("limits", parents=[common], help="在馬達 EEPROM 寫入硬限位（不會動）")
    limits.add_argument("--clear", action="store_true", help="恢復 0–4095")
    commands.add_parser("rest", parents=[common, moving], help="回到休息姿勢")
    goto = commands.add_parser("goto", parents=[common, moving], help="移到指定仰角")
    goto.add_argument("right", type=float, help="右手仰角（°）")
    goto.add_argument("left", type=float, help="左手仰角（°）")
    commands.add_parser("check-direction", parents=[common, moving], help="逐一抬起左右手確認方向")
    lift = commands.add_parser("raise", parents=[common, moving], help="舉手")
    lift.add_argument("--height", type=float, help="舉到幾度（預設用教過的舉手姿勢）")
    lift.add_argument("--hold", type=float, default=2.0, help="停留秒數（預設 2）")
    lift.add_argument("--tremble", action="store_true", help="停留時發抖")
    clap_parser = commands.add_parser("clap", parents=[common, moving], help="拍手")
    clap_parser.add_argument("--times", type=int, default=4, help="拍幾下（預設 4）")
    clap_parser.add_argument("--gap", type=float, default=6.0,
                             help="兩掌合起時保留的角度間隙，0 = 真的碰到（預設 6）")
    commands.add_parser("demo", parents=[common, moving], help="休息 → 舉手 → 拍手 → 休息")
    record = commands.add_parser("record", parents=[common], help="用手擺姿勢，記錄成舉手／拍手的位置（不會動）")
    record.add_argument("name", choices=tuple(POSE_NAMES))
    record.add_argument("--delay", type=float, default=5.0, help="倒數幾秒後記錄（預設 5），讓你有時間扶好")
    commands.add_parser("teach", parents=[common, moving], help="扭力開著，用鍵盤微調手臂並存成姿勢")
    commands.add_parser("poses", help="列出已記錄的姿勢與問題（不用接硬體）")
    arduino = commands.add_parser("arduino", help="用這次的校正和姿勢產生一塊 Arduino 的程式（不用接硬體）")
    arduino.add_argument("name", help="輸出名稱，例如 robot1（→ arduino_all/boards/robot1/robot1.ino），也可以給路徑")
    arduino.add_argument("--gap", type=float, default=6.0, help="拍手合起時保留的間隙，和 clap 相同（預設 6）")
    arduino.add_argument("--force", action="store_true", help="檔案已存在時覆蓋")
    args = parser.parse_args()

    if hasattr(args, "slow") and not (1 <= args.slow <= 10 and 100 <= args.torque <= 1000
                                      and 10 <= args.max_speed <= MAX_SPEED_CEILING):
        parser.error(f"--slow 要在 1–10，--torque 要在 100–1000，--max-speed 要在 10–{MAX_SPEED_CEILING:g}。")
    try:
        poses, _, problems = read_poses()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        parser.exit(1, f"錯誤：{POSES_FILE.name} 讀不懂（{error}）。可以把它改名備份，再重新記錄。\n")
    if args.command == "poses":
        show_poses()
        return
    needed = REQUIRED_POSES.get(args.command, ())
    missing = [name for name in needed if name not in poses]
    broken = [name for name in needed if name in problems]
    if missing or broken:
        show_poses()
        print(end="", flush=True)
        reason = "還沒記錄：" + "、".join(missing) if missing else "有問題：" + "、".join(broken)
        parser.exit(1, f"\n這個動作需要的姿勢{reason}。先用 teach 或 record 記錄好。\n")
    apply_poses(poses)
    if args.command == "raise" and not ((args.height is None or 0 <= args.height <= SOFT[0][1]) and 0 <= args.hold <= 30):
        parser.error(f"--height 要在 0–{SOFT[0][1]:g}，--hold 要在 0–30 秒。")
    if args.command == "clap" and not (1 <= args.times <= 10 and 0 <= args.gap <= 30):
        parser.error("--times 要在 1–10，--gap 要在 0–30。")
    if args.command == "arduino":
        if not 0 <= args.gap <= 30:
            parser.error("--gap 要在 0–30。")
        try:
            export_arduino(args.name, args.gap, args.force)
        except ValueError as error:
            parser.exit(1, f"錯誤：{error}\n")
        return

    if args.dry_run:
        from fake_bus import FakeBus
        bus = FakeBus((RIGHT_ID, LEFT_ID))
    else:
        import serial
        if args.port is None:
            ports = sorted(str(path) for path in Path("/dev").glob("cu.usbmodem*"))
            if len(ports) != 1:
                listing = "\n".join(f"  {port}" for port in ports) or "  （沒有）"
                parser.exit(1, f"錯誤：找到 {len(ports)} 個驅動板序列埠，請用 --port 指定：\n{listing}\n"
                               "驅動板的跳線帽要在 B，Type-C 要接 Mac。\n")
            args.port = ports[0]
        try:
            bus = serial.Serial(args.port, args.baud, timeout=0.2, write_timeout=0.2, exclusive=True)
        except serial.SerialException as error:
            ports = sorted(str(path) for path in Path("/dev").glob("cu.usb*"))
            found = "\n".join(f"  {port}" for port in ports) or "  （沒有任何 USB 序列裝置）"
            parser.exit(1, f"錯誤：打不開 {args.port}（{error.strerror or error}）。\n"
                           f"驅動板的跳線帽要在 B，Type-C 要接 Mac。目前找到：\n{found}\n"
                           f"如果驅動板換了名稱，加上 --port <名稱>。\n")

    motion = None
    with bus as port:
        try:
            right = open_arm(port, RIGHT_ID, RIGHT_SIGN, "右手")
            left = open_arm(port, LEFT_ID, LEFT_SIGN, "左手")
            if args.command == "status":
                show_status((right, left), args.watch)
            elif args.command == "relax":
                relax((right, left))
            elif args.command == "zero":
                zero(right if args.side == "right" else left, args.yes)
            elif args.command == "record":
                record_pose((right, left), args.name, args.delay)
            elif args.command == "limits":
                set_limits((right, left), args.clear)
            else:
                motion = Motion(right, left, args.slow, args.torque, args.max_speed)
                if args.command == "teach":
                    teach(motion)
                else:
                    run_motion(motion, args.command, args)
        except KeyboardInterrupt:
            print()
            if motion and motion.pose:
                motion.freeze()
                print("已中止：停在目前位置，扭力仍開著。用 relax 放鬆，或直接關掉 12 V。")
        except MotionAbort as error:
            motion.freeze()
            parser.exit(1, f"緊急停止：{error}\n停在目前位置。檢查後用 relax 放鬆，或直接關掉 12 V。\n")
        except (OSError, ValueError) as error:
            if motion and motion.pose:
                motion.freeze()
            parser.exit(1, f"錯誤：{error}\n")


if __name__ == "__main__":
    main()
