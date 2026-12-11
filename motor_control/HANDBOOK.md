# 機器人手臂操作手冊：從歸零、教姿勢到燒錄 Arduino

這份手冊帶你把一台機器人的雙手臂從零設定好，最後燒進它自己的 Arduino Mega。三台機器人各做一次。

整個流程分兩個階段，接線不一樣：

| 階段 | 驅動板跳線帽 | 誰控制馬達 | 做什麼 |
|---|---|---|---|
| A. 校正與教學 | **B** | Mac 直接透過驅動板的 Type-C | 確認方向、歸零、教姿勢、測試動作 |
| B. 燒錄與驗收 | **A** | Arduino Mega（Mac 只接 Mega） | 產生程式、燒錄、用終端機假裝 RPi 測試 |

> 每台機器人有兩顆 Feetech STS3215 馬達（右手、左手），接在 Waveshare Bus Servo Adapter (A) 驅動板上，12 V 供電。

---

## 1. 要安裝什麼（只做一次）

以下都在 Mac 的「終端機」執行。

1. **Homebrew**（已經有就跳過）：照 <https://brew.sh> 首頁那一行指令安裝。
2. **uv**（跑 Python 工具用，會自動裝 pyserial）：
   ```sh
   brew install uv
   ```
3. **arduino-cli、Mega 的板子支援、SCServo 函式庫**（燒錄用）：
   ```sh
   brew install arduino-cli
   arduino-cli core update-index
   arduino-cli core install arduino:avr
   arduino-cli lib install SCServo
   ```
4. **Chrome**（選用）：只有要用網頁版測試面板 `arduino_all/test_panel.html` 時才需要。

確認安裝成功：
```sh
uv --version
arduino-cli version
arduino-cli lib list
```
最後一行要看到 `SCServo`。

**專案資料夾：** 下面的指令都假設專案在 `~/Desktop/ntu-art-expo`。會用到兩個資料夾：

- `motor_control/`：Mac 直接控制馬達的工具（`arm_control.py`），以及姿勢檔 `poses.json`。
- `arduino_all/`：Arduino 程式範本、燒錄腳本 `flash.sh`、終端機測試工具 `rpi_console.py`。

---

## 2. 安全規則（每次都要遵守）

- **手臂裝上去之後，馬達斷電或關扭力時，手臂會因為重力往下掉。** 要先用手扶著，再執行 `relax`。
- 任何會動的指令，都可以按 **Ctrl-C** 停下來，手臂會停在原地。要讓馬達完全不出力，就關掉 12 V。
- 出現「緊急停止」或 `error … timeout` 時，表示卡住、撞到或扭力不足。先檢查，不要直接重跑。
- 終端機指令請一行一行貼上。不要在指令後面加 `#` 註解，zsh 會把註解當成參數，導致錯誤。
- 右手任何時候都要比左手高至少 **2.2°**，不然兩掌會相撞。工具會自動擋下違反這條規則的姿勢。

---

## 3. 階段 A：校正與教學（跳線帽 B）

### 3.0 接線與確認連線

1. 驅動板跳線帽放 **B**，Type-C 接 Mac，DC 接 12 V，打開電源。
2. 讀取狀態（馬達不會動）：
   ```sh
   cd ~/Desktop/ntu-art-expo/motor_control
   uv run arm_control.py status
   ```
   **通過條件：** 兩顆馬達都有讀數，電壓約 12 V，溫度低於 50 °C。

**連不上的話：**
- 找不到序列埠時，錯誤訊息會列出 Mac 上所有序列埠。用 `--port /dev/cu.usbmodemXXXX` 指定驅動板那一個。
- 「ID x 沒有回應」通常是 12 V 沒開。

**新馬達要先改 ID：** 出廠的馬達全部都是 ID 1。一次只接**一顆**馬達，把它改成 2：
```sh
uv run servo_wiggle.py --port /dev/cu.usbmodemXXXX --id 1 --set-id 2
```
目前的約定是 **右手 = ID 2、左手 = ID 1**。

### 3.1 設定這台的 ID 和方向

打開 `motor_control/arm_control.py`，最上面這兩行：
```python
RIGHT_ID, LEFT_ID = 2, 1
RIGHT_SIGN, LEFT_SIGN = +1, +1
```
每台機器人的值可能不同，**換機器人時一定要檢查**。

**檢查方向（馬達不會動）：**
1. 先扶好手臂，再關扭力：
   ```sh
   uv run arm_control.py relax
   ```
2. 開啟即時讀數：
   ```sh
   uv run arm_control.py status --watch
   ```
3. 用手把**一隻**手臂慢慢往前抬，看那隻手的角度：
   - 角度變大（正數）：方向正確。
   - 角度變小：把那隻手的 `SIGN` 正負對調（`+1` 改成 `-1`，或反過來）。
4. 另一隻手也照做一次，然後按 Ctrl-C 結束。
5. 如果扶右手時，畫面上動的卻是「左手」那一行，要對調的是 `RIGHT_ID, LEFT_ID`。

### 3.2 歸零

0° 的定義是**手臂自然下垂**，往前抬為正。

1. 扶好手臂，執行：
   ```sh
   uv run arm_control.py relax
   ```
2. 讓右手自然下垂、靜止，執行下面的指令，再按 Enter：
   ```sh
   uv run arm_control.py zero right
   ```
3. 左手也一樣：
   ```sh
   uv run arm_control.py zero left
   ```
4. 把硬限位寫進馬達（馬達不會動）：
   ```sh
   uv run arm_control.py limits
   ```

**通過條件：** `status` 顯示兩手都是 +0.0°。

**歸零之後，凡是改過 ID 或方向，都要從 3.2 重做。** 這包括：
- 重新跑 `limits`，因為右手的範圍（−95°～+140°）不對稱。
- 重新教姿勢。

### 3.3 用鍵盤教姿勢

```sh
uv run arm_control.py teach --torque 500
```
執行後扭力會打開，手臂照你的按鍵移動。

| 按鍵 | 作用 |
|---|---|
| `a` / `z` | 左手上 / 下 0.5°（大寫 `A` / `Z` 一次 5°） |
| `s` / `x` | 右手上 / 下 0.5°（大寫 `S` / `X` 一次 5°） |
| `1` `2` `3` `4` | 存成：休息 / 舉手最高點 / 拍手張開 / 拍手合起 |
| `p` | 列出目前的姿勢 |
| `q` | 結束，手臂停在原地 |

**依這個順序教：**

1. **休息（`1`）：** 兩手放低，右手比左手高一點。
2. **舉手最高點（`2`）：** 右手用 `S` 推到大約 130°，左手不動。存好之後，用 `X` 把右手放回低處。
3. **拍手張開（`3`）：** 右手推到拍手的高度，左手在右手下方，兩掌分開大約 5–10°。
4. **拍手合起（`4`）：** **只動左手**，用 `a` 一次往上 0.5°，推到兩掌剛好貼上，或出現「已到極限」為止。

最後確認四個姿勢都打 ✓：
```sh
uv run arm_control.py poses
```

姿勢存在 `motor_control/poses.json`，每次存檔都會一起記下當時的 ID 和方向。

### 3.4 用 Mac 測試動作（由慢到快）

每一步跑完，看最後印出的「最大追隨誤差」：
- 10° 以內：通過。
- 10–20°：不要加速，先檢查。
- 出現「緊急停止」：停下來檢查。

```sh
uv run arm_control.py rest
uv run arm_control.py raise --slow 3 --max-speed 40
uv run arm_control.py raise --slow 2
uv run arm_control.py clap --slow 3 --max-speed 40 --gap 10 --times 2
uv run arm_control.py clap --slow 2 --gap 4
uv run arm_control.py clap --slow 1 --gap 0
uv run arm_control.py demo --slow 1
```
`--gap` 是拍手合起時兩掌保留的間隙，單位是度，`0` 代表真的拍到。記下你最滿意的值，下一步產生程式時會用到。

---

## 4. 階段 B：產生程式、燒錄、驗收（跳線帽 A）

### 4.1 產生這台的 Arduino 程式（不用接硬體）

```sh
cd ~/Desktop/ntu-art-expo/motor_control
uv run arm_control.py arduino robot1 --gap 0
```

- `robot1` 換成這台的名字，例如 `robot2`、`robot3`。
- `--gap` 填 3.4 測到最滿意的值。不寫的話是 6°，兩掌不會真的拍到。
- 產生的檔案在 `arduino_all/boards/robot1/robot1.ino`。
- 同名檔案已經存在時會拒絕。要覆蓋就加 `--force`。

**程式裡會自動放進：**
- 這台的 ID 和方向。
- 四個姿勢。
- 左右手各自的可用範圍。

**這些情況會拒絕產生：**
- 姿勢沒教完，或有 ✗。
- 姿勢是在別的 ID 或方向下教的。
- 兩掌在動作途中會太近。

> **換下一台之前**，先把這台的姿勢備份，例如 `cp poses.json poses-robot1.json`。下一台教姿勢時，會覆蓋 `poses.json`。

### 4.2 接線

先**關掉 12 V**，然後：
1. 拔掉驅動板的 Type-C，跳線帽換到 **A**。
2. 照下表接線：

| 從 | 接到 Mega 2560 |
|---|---|
| 驅動板 TX | **D18（TX1）** |
| 驅動板 RX | **D19（RX1）** |
| 驅動板 GND | GND |
| 繼電器模組 IN（燈管） | D7（繼電器 VCC 接 5V、GND 接 GND） |
| 眼睛燈 | D8 → LED（一般 LED 串 220 Ω）→ GND |

- **D0 / D1 絕對不能接任何東西。** 這兩支腳和 USB 共用，接了就會燒錄失敗。
- 如果馬達完全沒反應，先試著把 TX、RX 對調。
- 眼睛燈如果是燈條或 12 V 的燈，要經過電晶體或 MOSFET 模組，不能直接接 D8。

### 4.3 燒錄

Mega 用 USB 接 Mac：
```sh
cd ~/Desktop/ntu-art-expo/arduino_all
./flash.sh boards/robot1/robot1.ino
```
- 腳本會先編譯，再問你確認，然後燒錄。
- 燒完 Mega 會重開，開機後手臂會慢慢回到休息姿勢。
- 有好幾個序列埠時，加 `--port /dev/cu.usbmodemXXXX` 指定。用 `arduino-cli board list` 可以看到哪一個是 Mega。

**燒錄失敗（`stk500v2_getsync() failed`）的話，依序檢查：**
1. 拔掉 D0 / D1 上的線。
2. 關掉佔用序列埠的程式：測試面板、Arduino IDE 的序列埠監看視窗、`rpi_console.py`。
3. 重燒，在畫面出現「上傳」的瞬間按一下 Mega 的 reset 鍵。
4. 換一條 USB 線，或直接插在 Mac 上，不要經過 hub。

### 4.4 驗收：讓 Mac 假裝是樹莓派

燒好之後，打開 12 V，在 `arduino_all` 資料夾跑完整測試：
```sh
uv run rpi_console.py run ack status raise_hand down_hand clap status
```
最後的結果表要全部打 ✓。在第一台上，舉手和放下各約 3 秒，拍手約 7 秒。

也可以用互動模式，一個鍵送一個指令：
```sh
uv run rpi_console.py
```

| 按鍵 | 指令 |
|---|---|
| `r` / `d` / `c` | 舉手 / 放下 / 拍手 |
| `e` / `E` / `f` | 眼睛燈開 / 關 / 閃 |
| `l` / `L` | 燈管開 / 關 |
| `a` / `s` | ack / status |
| 空白鍵 | stop（停在原地） |
| `:` | 自己輸入指令 |
| `q` | 離開 |

不接硬體想先熟悉操作的話，加 `--sim`：`uv run rpi_console.py --sim`。

---

## 5. RPi 指令表（Mega 的序列埠協定）

- 連線設定：115200 baud。
- 每行一個指令，以換行結尾，大小寫都可以。
- 開機會先送 `ready`。
- 成功回 `<指令>_ok`，失敗回 `error <指令> <原因>`。
- 會動的指令（舉手、放下、拍手、眼睛閃）**做完才回 `_ok`**。動作進行中，其他指令照常處理。

| 指令 | 回應 | 作用 |
|---|---|---|
| `ack` | `ack_ok` | 確認 Arduino 還活著 |
| `eye_on` / `eye_off` | `eye_on_ok` / `eye_off_ok` | 眼睛燈開／關 |
| `eye_flash` | `eye_flash_ok`（1 秒後） | 眼睛閃 1 秒，再回到原本的狀態 |
| `light_on` / `light_off` | `light_on_ok` / `light_off_ok` | 繼電器燈管開／關 |
| `raise_hand` | `raise_hand_ok` | 舉手 |
| `down_hand` | `down_hand_ok` | 放下回休息 |
| `clap` | `clap_ok` | 右手先上、左手跟上，拍 4 下，回休息 |

| 錯誤 | 原因 |
|---|---|
| `error raise_hand already_up` | 手已經舉著 |
| `error down_hand already_down` | 手已經放下 |
| `error clap hand_up` | 手舉著的時候叫它拍手，要先 `down_hand` |
| `error clap not_at_rest` | 手的位置不明，要先 `down_hand` |
| `error <指令> busy_<動作>` | 上一個動作還沒做完（`busy_boot` 是開機正在回休息） |
| `error <動作> timeout` | 沒在預估時間內到位：卡住、撞到或 12 V 沒開 |

維修用指令：
- `stop`：停在原地。
- `torque on` / `torque off`：開／關扭力。
- `pos <id> <角度>`：把一顆馬達轉到指定角度。
- `read <id>`：讀取一顆馬達的狀態。
- `status`：回報手的狀態、目前的動作、燈的開關。

---

## 6. 每台記錄（做完就填）

| 機器人 | 右手 ID | 左手 ID | 右手方向 | 左手方向 | `--gap` | 程式檔 | 完成日期 |
|---|---|---|---|---|---|---|---|
| 1 | 2 | 1 | +1 | +1 | 6 | `boards/robot1/robot1.ino` | 2026-12-11 |
| 2 | | | | | | | |
| 3 | | | | | | | |

---

## 7. 更多資料

- `motor_control/pose_procedure.md`：校正與教學的完整細節和常見問題。
- `motor_control/WORKLOG.md`：開發過程、做過的決定、踩過的坑。
- `arduino_all/guide.md`：Arduino、RPi 和繼電器的接線細節與安全注意事項。
- `arduino_all/test_panel.html`：網頁版測試面板（Chrome）。
