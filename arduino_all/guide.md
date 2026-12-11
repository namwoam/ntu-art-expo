Arduino 控制 LED 與手臂：RPi 整合說明
2026年12月10日 · @樂高
系統架構
RPi 只透過一條 USB 線對 Arduino 送文字指令。Arduino 用 D7 開關繼電器（AC LED 燈管）、D8 控制眼睛燈，用 Serial1 經驅動板控制 6 顆 STS3215。RPi 端不用處理馬達協定，照下面的指令表送字串就好。
另一種做法：驅動板跳線帽放 B、Type-C 直接插 RPi，用 Python 版 SCServo SDK 控制手臂，Arduino 只管繼電器。這樣少一層，但馬達協定要在 RPi 端自己處理。
硬體接線
這份文件假設驅動板是 Waveshare Bus Servo Adapter (A)，搭配 STS3215（C018，12V）。Arduino 必須有第二組硬體 UART：Mega 2560、Leonardo 或 Micro 都可以，Uno 不行。
為什麼 Uno 不行：Uno 只有一組 UART（D0/D1），它已經被 USB 拿去跟 RPi 通訊了。STS3215 的預設鮑率是 1 Mbps，SoftwareSerial 跑不到這麼快。
驅動板改成 UART 模式
1.  跳線帽移到 A。A 是 UART 模式（給 Arduino、ESP32 這類 MCU），B 是 USB 模式（給電腦或 RPi 直接接 Type-C）。
2.  拔掉驅動板的 Type-C，USB 和 UART 不要同時接。
3.  驅動板的 DC 座接 12V，電壓要和 STS3215 C018 一致。電源容量要照馬達數量算，拍手時電流會突然拉高。
4.  照下表接到 Arduino。
驅動板 UART 腳
Arduino Mega 2560
Arduino Leonardo
備註
TX
TX1（D18）
TX（D1）
同名對接：官方說明是 RX 接 RX、TX 接 TX
RX
RX1（D19）
RX（D0）
同上
GND
GND
GND
一定要共地
如果馬達完全沒反應，先把 TX、RX 對調試一次，這是最常見的問題。
繼電器（AC LED）
繼電器模組
Arduino
VCC
5V
GND
GND
IN
D7
110V 這一側：電源線只剪斷一條，兩個斷頭鎖在藍色端子的 COM 和 NO，另一條線保持完整。
Arduino 與 RPi
Arduino 用 USB 線接 RPi。RPi 上的裝置名稱通常是 /dev/ttyACM0（Mega、Leonardo）或 /dev/ttyUSB0（CH340 副廠板）。
Serial 通訊協定
RPi 每次送一行文字，以 \n 結尾，大小寫都可以；連線設定是 115200 baud、8N1。
Arduino 開機或 RPi 打開序列埠時會重開機，開完送一行 ready，然後手臂會慢慢回到休息姿勢。RPi 要等到 ready 才開始送指令。
成功回 <指令>_ok；失敗回 error <指令> <原因>。會動的指令（raise_hand、down_hand、clap、eye_flash）是**做完才回 _ok**，做的過程中不會卡住其他指令。

| 指令 | 成功回應 | 作用 |
|---|---|---|
| ack | ack_ok | 確認 Arduino 還活著 |
| eye_on / eye_off | eye_on_ok / eye_off_ok | 眼睛燈開／關（D8） |
| eye_flash | eye_flash_ok（1 秒後） | 眼睛燈以 5 Hz 閃 1 秒，再回到原本的開／關狀態。也接受 eye_flask |
| light_on / light_off | light_on_ok / light_off_ok | 繼電器燈管開／關（D7） |
| raise_hand | raise_hand_ok（舉到了才回） | 舉手到教過的最高點，約 3 秒 |
| down_hand | down_hand_ok（放到了才回） | 回到休息姿勢 |
| clap | clap_ok（拍完回到休息才回） | 右手先上、左手跟上，拍 4 下，回休息 |

錯誤回應：

| 回應 | 什麼時候 |
|---|---|
| error raise_hand already_up | 手已經舉著，又叫它舉手 |
| error down_hand already_down | 手已經放下，又叫它放下 |
| error clap hand_up | 手舉著時叫它拍手，要先 down_hand |
| error clap not_at_rest | 手不在休息姿勢（stop、pos、扭力關或逾時之後），要先 down_hand |
| error <指令> busy_raise_hand（或 busy_down_hand、busy_clap、busy_boot） | 手臂還在做上一個動作；busy_boot 是開機正在回休息 |
| error eye_on busy_eye_flash（eye_off、eye_flash 也是） | 眼睛正在閃 |
| error <動作> timeout | 手臂在預估時間內沒到位：卡住、撞到或 12 V 沒開。手臂會停在原地，之後要先 down_hand |
| error unknown <原指令> | 不認得的指令 |

維修用指令（test_panel 會用到）：stop → stop_ok（停在原地）、torque on / torque off → torque_on_ok / torque_off_ok、pos <id> <deg> → pos_ok、read <id> → read_ok <id> pos=… load=… temp=…、status → status_ok hand=down|up|unknown job=… eye=0|1 light=0|1。
角度一律用 α（度）：0° 是手臂自然下垂（馬達位置 2048），往前抬為正。
眼睛燈
眼睛燈接 D8 和 GND，HIGH = 亮。Mega 一支腳最多約 20 mA：一般 LED 串一顆 220 Ω 電阻直接接；如果是燈條或 12 V 的燈，要經過電晶體或 MOSFET 模組，不能直接接腳位。
馬達 ID
• 預設一條 bus 上接 3 台機器人共 6 顆馬達：右手 ID 1、3、5，左手 ID 2、4、6，同一台的右手、左手是一組。
• STS3215 出廠全部都是 ID 1，上 bus 之前要一顆一顆用 Waveshare／Feetech 的工具改 ID，不然多顆同 ID 會互相干擾。
• 每塊板子的 ID、方向和姿勢，都由 motor_control 的 `uv run arm_control.py arduino <名稱>` 產生，不要手改。流程見 motor_control/pose_procedure.md 第 0.5 和第 4 節。
Arduino 程式碼
上傳前先安裝 SCServo 函式庫：在 Arduino IDE 的程式庫管理員搜尋 SCServo，或把 Waveshare ST 系列範例壓縮檔裡的 SCServo 資料夾複製到 Documents/Arduino/libraries。開發板選 Mega 2560 或 Leonardo。
程式碼不再貼在這份文件裡。範本是 arduino_all/arduino_all.ino；每塊板子要燒的程式由 `uv run arm_control.py arduino <名稱>` 產生，放在 arduino_all/boards/<名稱>/<名稱>.ino。繼電器腳位、拍手速度和節奏在範本裡改，改完要重新產生每塊板子的程式。

這份程式還沒在實機上編譯和測試過，第一次上傳請照最後一節的步驟測。
RPi 端 Python 範例（pyserial）
RPi 端只需要開序列埠、一行一行送指令、讀回應。先安裝套件並把使用者加進 dialout 群組（加完要重新登入）：
pip install pyserial
sudo usermod -aG dialout $USER
import time
import serial


class Robot:
    """透過 USB 序列埠控制 Arduino（LED 繼電器 + 手臂）。"""

    def __init__(self, port="/dev/ttyACM0", baud=115200):
        self.ser = serial.Serial(port, baud, timeout=1)
        try:
            self._wait_for("READY", timeout=4)   # Mega 開埠時會重開機
        except TimeoutError:
            self.send("PING")                    # Leonardo 不會重開機，改用 PING 確認

    def _readline(self):
        return self.ser.readline().decode(errors="ignore").strip()

    def _wait_for(self, prefix, timeout):
        end = time.time() + timeout
        while time.time() < end:
            line = self._readline()
            if line.startswith(prefix):
                return line
        raise TimeoutError(f"等不到 {prefix}")

    def send(self, cmd, timeout=2):
        self.ser.write((cmd + "\n").encode())
        end = time.time() + timeout
        while time.time() < end:
            line = self._readline()
            if line.startswith("OK"):
                return line
            if line.startswith("ERR"):
                raise RuntimeError(line)
            # 其他行（例如 DONE CLAP）略過
        raise TimeoutError(f"{cmd} 沒有回應")

    # ---- 高階函式 ----
    def led(self, on: bool):
        return self.send("LED ON" if on else "LED OFF")

    def pos(self, servo_id: int, deg: float):
        return self.send(f"POS {servo_id} {deg}")

    def rest(self):
        return self.send("REST")

    def clap(self, n: int, wait=True):
        self.send(f"CLAP {n}")
        if wait:
            self._wait_for("DONE CLAP", timeout=3 + n * 1.0)

    def stop(self):
        return self.send("STOP")

    def read(self, servo_id: int):
        # 回傳 {'pos': 2048, 'load': 0, 'temp': 30}
        parts = self.send(f"READ {servo_id}").split()[3:]
        return {k: int(v) for k, v in (p.split("=") for p in parts)}


if __name__ == "__main__":
    r = Robot("/dev/ttyACM0")
    r.led(True)
    r.clap(5)        # 拍 5 下，拍完自動回待機
    r.led(False)
    print(r.read(1))
• 拍手時 Arduino 仍然會接收其他指令，所以可以一邊拍手一邊開關 LED（clap(n, wait=False) 再呼叫 led()）。
• 用 wait=False 時，DONE CLAP 可能被下一個 send() 略過；要知道拍完了沒，改用 STATUS 查 CLAP=0。
• 序列埠名稱不確定時，在 RPi 上執行 ls /dev/ttyACM* /dev/ttyUSB*。
測試步驟與 110V 安全注意
照順序測，前一步通過再做下一步。
1.  不接 110V、不接馬達：上傳程式，打開 Serial Monitor（115200，行尾選 Newline），應該看到 READY。輸入 PING 回 OK PONG；輸入 LED ON／LED OFF，繼電器要「喀」一聲、板上小燈跟著亮滅。開和關剛好相反的話，把 RELAY_ON 改成 LOW。
2.  接一顆馬達（手臂先不要裝）：輸入 READ 1，要回位置和溫度。回 ERR NO SERVO 1 的話，依序檢查：跳線帽是否在 A、TX/RX 是否對調、12V 有沒有接、是否共地、ID 是否已改好。
3.  確認方向：POS 1 20，手臂應該往前抬。方向反了就改 DIR_RIGHT，左手（ID 2）同樣測一次改 DIR_LEFT。
4.  裝上手臂、找拍手位置：照設計報告第 7 節，用 POS 慢慢調，記下兩手剛好貼上的角度，填回 SHUT_R、SHUT_L，張開角度各多 5–6°。
5.  低速拍手：先把 SPEED_CLAP 調低、CLAP 5 試；沒問題再回到正常速度，跑 10 分鐘後用 READ 看溫度，60°C 以下 OK。
6.  最後才接 110V LED，再跑一次 LED ON／LED OFF。
110V 安全注意：
• 接線、改線時一律拔掉插頭。
• 插電前用電錶確認：插頭兩腳互量不通；插頭兩腳、藍色端子對 VCC／GND／IN 三根針全部不通。
• 繼電器模組背面焊點帶 110V，要裝進盒子或底下墊絕緣板，通電時不要用手拿。
• 台灣插頭多半不分極，繼電器關掉時 LED 那端仍可能帶電，碰燈之前先拔插頭。
• 拍手時兩臂不要長時間停在 60° 以上，程式拍完會自動回待機；待機時兩臂角度要錯開，不然會互撞。