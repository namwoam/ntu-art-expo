"""把一次校正與教學的結果寫成某一塊 Arduino 要燒的程式。

不要直接執行這個檔案。跑完校正與教學流程後，在 motor_control 資料夾執行：
    uv run arm_control.py arduino robot1

它以 arduino_all.ino 為範本，只換掉「校正設定 BEGIN … END」之間的內容。
輸出：
    只給名稱（robot1 或 robot1.ino）→ arduino_all/boards/robot1/robot1.ino
    給路徑（~/Desktop/robot1.ino）   → ~/Desktop/robot1/robot1.ino
Arduino IDE 規定 .ino 要放在同名資料夾裡，所以一定會多一層資料夾。
"""

import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "arduino_all.ino"
BLOCK = re.compile(r"^// ===== 校正設定 BEGIN.*?^// ===== 校正設定 END =====$", re.M | re.S)


def output_path(name):
    path = Path(name).expanduser()
    stem = path.stem if path.suffix == ".ino" else path.name
    parent = path.parent if "/" in name else HERE / "boards"
    if parent.name == stem:
        parent = parent.parent
    return parent.resolve() / stem / f"{stem}.ino"


def settings_block(name, s):
    """s：ids、signs、rest、raise、open、shut（各為 (右, 左)）、ranges（((右低, 右高), (左低, 左高))）、note。"""
    def pair(key):
        right, left = s[key]
        return f"{right:.1f}, {key.upper()}_L = {left:.1f};"

    (right_low, right_high), (left_low, left_high) = s["ranges"]
    return "\n".join([
        "// ===== 校正設定 BEGIN（由 motor_control 的 arm_control.py arduino 產生，不要手改）=====",
        f"// {name}：{time.strftime('%Y-%m-%d %H:%M')} 由 arm_control.py arduino 產生。{s['note']}",
        f"const uint8_t PAIRS[][2] = {{ {{{s['ids'][0]}, {s['ids'][1]}}} }};        // {{右手 ID, 左手 ID}}",
        f"const int DIR_RIGHT = {s['signs'][0]:+d};                      // +1 = 往前抬（α 增加）時馬達位置值增加",
        f"const int DIR_LEFT  = {s['signs'][1]:+d};",
        f"const float REST_R  = {pair('rest')}    // 休息",
        f"const float RAISE_R = {pair('raise')}    // 舉手最高點",
        f"const float OPEN_R  = {pair('open')}    // 拍手張開",
        f"const float SHUT_R  = {pair('shut')}    // 拍手合起",
        f"const float MIN_R = {right_low:g}, MAX_R = {right_high:g};          // 右手可用範圍（POS 指令檢查）",
        f"const float MIN_L = {left_low:g}, MAX_L = {left_high:g};           // 左手可用範圍",
        "// ===== 校正設定 END =====",
    ])


def write_board(name, settings, force=False):
    target = output_path(name)
    if target == TEMPLATE:
        raise ValueError("不能覆蓋範本 arduino_all.ino，請換一個名稱。")
    if target.exists() and not force:
        raise ValueError(f"{target} 已經存在。要覆蓋請加 --force。")
    template = TEMPLATE.read_text(encoding="utf-8")
    if len(BLOCK.findall(template)) != 1:
        raise ValueError(f"範本 {TEMPLATE} 裡找不到唯一的「校正設定 BEGIN … END」區塊，範本是不是被改過？")
    text = BLOCK.sub(lambda _: settings_block(target.stem, settings), template)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


if __name__ == "__main__":
    raise SystemExit("請在 motor_control 資料夾執行：uv run arm_control.py arduino <名稱>")
