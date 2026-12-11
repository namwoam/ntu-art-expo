# 馬達控制工作記錄

下次回來先看這份文件，再看「下一步」那一節。操作細節在 [arm_control_guide.md](arm_control_guide.md)。

## 目前狀態（2026-12-10）

| 項目 | 狀態 |
|---|---|
| 硬體 | 2 顆 STS3215-12V（ID 1 = 右手，ID 2 = 左手），Waveshare 轉接板（跳線 B），獨立 12 V |
| 安裝 | 馬達放在桌上，**只裝了前臂**。還沒裝到肩膀，也沒有上臂 |
| 歸零 | ✅ 兩顆都完成：tick 2048 = 仰角 0°（水平）。這是桌上的暫時歸零 |
| 硬限位 | ❌ 還沒跑 `limits`（目前 0–4095） |
| 動作測試 | ❌ 實機還沒跑過任何會動的指令，只在 `--dry-run` 模擬下測過 |

最後一次 `status`：

```
右手(ID 1) 仰角    +0.0°  tick 2048  扭力關  限位 0–4095  偏移 -1676  12.4 V  31 °C
左手(ID 2) 仰角    -0.0°  tick 2048  扭力關  限位 0–4095  偏移 +1040  12.4 V  30 °C
```

## 檔案

| 檔案 | 用途 |
|---|---|
| [arm_control.py](arm_control.py) | 主要工具：歸零、限位、舉手、拍手。動作曲線移植自韌體 `MotionCore.h` |
| [fake_bus.py](fake_bus.py) | `--dry-run` 用的模擬馬達 |
| [arm_control_guide.md](arm_control_guide.md) | 完整操作說明與保護機制 |
| [servo_wiggle.py](servo_wiggle.py) | 舊的診斷工具：`--check`、`--scan`、`--set-id` 仍可用。**裝手臂後不要用 `--home`** |

## 這次做了什麼

1. 寫了 `arm_control.py`。指令：`status`、`relax`、`zero`、`limits`、`rest`、`goto`、`check-direction`、`raise`、`clap`、`demo`。
2. 決定歸零點是 **tick 2048 = 上臂水平朝前**，不是 tick 0。tick 0 在一圈的接縫上，會繞遠路轉。這也剛好等於韌體的出廠校正值。
3. 用模擬測過：所有指令、Ctrl-C 停在原地、卡住時自動停住、速度超過 180°/s 時拒絕執行。
4. 實機上已驗證：
   - 讀取狀態正常。
   - `zero` 有效：寫 128 到暫存器 0x28，tick 變成 2048。
   - `relax` 有效。
5. 在 `arm_control.py` 加上第一次連線失敗時重試 3 次。

## 踩過的坑

- **zsh 不吃指令後面的 `# 註解`**，會當成參數，出現 `unrecognized arguments`。複製指令時不要帶註解。
- **`arm_control.py` 一開始讀不到馬達，但 `servo_wiggle.py --check` 可以讀到。** 原因很可能是 12 V 當時還沒開。重試之後就正常了。
- **扭力關掉後，用手也轉不太動舵盤。** 這是正常的：齒輪箱減速比約 1:345，小舵盤又施不了力。沒裝手臂時直接在目前位置歸零，然後在舵盤上畫記號。
- 兩顆馬達原本的偏移都是 +85，代表以前有人校正過。`zero` 會直接覆蓋。

## 已知問題（待決定）

- **韌體的 `DROP`（放下手）太快**：要在 14 格（0.47 秒）內轉 136°，約 293°/s。STS3215 空載最快約 270°/s，所以馬達做不到。
  - 腳本因此拒絕 `raise --slow 1`，至少要 `--slow 1.7`。
  - 建議把 `MotionCore.h` 的 `DROP` 改成 28 格（約 146°/s）。**還沒改，等使用者決定。**
- 還沒裝平衡彈簧時，拍手那段（兩手接近水平）的扭力可能不夠。見 CLAUDE.md 缺陷 1。

## 2026-12-11 更新

- 使用者把馬達的安裝方向反過來了，也裝上了完整的手臂。所以要重新歸零，也要重新確認方向。
- 新增 `record <姿勢>`：用手把手臂擺到姿勢，倒數幾秒後記錄到 `poses.json`。可記錄的姿勢有 `rest`、`raise`、`clap_open`、`clap_close`。
- 新增 `poses`：列出目前使用的姿勢。
- `raise`、`clap`、`demo` 會改用教過的姿勢，動作時序仍用韌體的曲線。
- 兩掌接觸時的高度差，以 `clap_close` 實際量到的為準。
- 程式會檢查姿勢：範圍要在 ±80° 內，右手要比左手高，拍手張開的方向要正確。不合格的姿勢會被拒絕。

### 使用者的決定（2026-12-11）

- **舉手到 130°**（過頭往後）。兩手的方向使用者已確認正確。
  - 動作範圍：右手 −90°～+135°，左手 ±90°。
  - EEPROM 硬限位：右手 −95°～+140°，左手 ±95°。改完後**要重新跑 `limits`**。
- **`record` 一律照實存下角度，不再拒絕**，這是使用者要求的。姿勢有問題時只會警告，讓馬達動的指令在姿勢修好之前會被擋下。
- **兩掌接觸改成 2.2°**。韌體是 3.8°，實測拍不到手，所以改小。
- **速度不要太快**：新增 `--max-speed`，預設 90°/s。超過的那一段會自動放慢，其他段落維持原本的時序，所以拍手的節奏不會變。
- 姿勢檔有問題時，只會擋住讓馬達動的指令。`record` 仍然能用，才能把姿勢改好。
- 序列埠會自動尋找 `/dev/cu.usbmodem*`。目前的驅動板是 `usbmodem5B910300511`。
- 換到 Arduino 韌體之前，要把 130°、2.2°、90°/s 這三個值同步過去。`MotionCore.h` 現在最高只到 +80°。
- 目前 `poses.json` 裡的「休息」是右 +0.8°、左 −2.3°，兩隻手都接近水平，記錄錯了，要重新 `record rest`。

- **拍手流程改成使用者的編排**：右手先舉到 `clap_open` 的高度，左手接著跟上，然後拍 4 下，最後兩手一起回到休息。
  - `--times` 預設是 4。
  - 允許拍手時只有左手動、右手不動。
  - `--gap` 間隙會照兩手各自的拍手行程分配。
- 目前 `poses.json` 已有 `rest`（右 +4.2°、左 +2.0°）和 `raise`（右 +127.8°、左 +4.8°）。`clap_open`、`clap_close` 還沒記錄。
- 待確認：歸零時手臂是下垂還是水平？從休息姿勢約 0° 來看，比較像是下垂。

### 姿勢跑掉的原因（2026-12-11）

- 用手記錄 `clap_close` 時，左手往下滑了：張開時是 56.3°，合起時記成 54.1°。合起時兩掌也還沒貼上，相差 5.8°。
- 當時的程式只要一個姿勢不合格，就把**全部**姿勢改成顯示預設值，看起來像全部跑掉。實際上檔案沒有壞。
- 修正：
  - `poses` 會照實顯示記錄的值，用 ✓ / ✗ 標示，並寫出原因。
  - 讓馬達動的指令只用你記錄的姿勢，不再用預設值，因為預設值的角度基準不同。
  - 新增 `teach`：開著扭力，用鍵盤一次移動 0.5° 來教姿勢。
- 完整流程寫在 [pose_procedure.md](pose_procedure.md)。
- 角度基準：從記錄的姿勢判斷，0° 是自然下垂，這和 `arduino_all` 的 α 相同。之前提醒的「過了垂直會往後倒」不成立：128° 只比水平高 38°。

### 左右手 ID 對調（2026-12-11）

- 實機接線是 **ID 2 = 右手、ID 1 = 左手**。程式原本標反了，所以「右手比左手高」的規則實際上要求左手掌在上面，一直撞到極限。
- 使用者曾把 `CONTACT` 改成 −2.2 來繞過，但這樣會讓兩掌失去防撞保護。現在已改回 +2.2，並把 ID 對調。
- 方向（sign）跟著馬達走：ID 2 是 −1，ID 1 是 +1。
- `teach` 按鍵改成跟鍵盤位置一致：`a`/`z` 控制左手，`s`/`x` 控制右手。
- 舊的姿勢存成 `poses.backup-20261211-labels-swapped.json`，裡面的左右是相反的，不要再用。使用者會重新跑一次完整流程。
- 對調後**要重新跑 `limits`**：右手的 +140° 硬限位現在要寫進 ID 2。
- 換到韌體時，`robotic_audience.ino` 和 `arduino_all` 都寫成 ID 1 = 右手。要嘛韌體也對調，要嘛用 `servo_wiggle.py --set-id` 把兩顆馬達的 ID 對換。

## 下一步

**A. 現在（桌上，只有前臂）：驗證馬達和通訊**

1. 寫入硬限位，馬達不會動：
   ```sh
   uv run arm_control.py limits
   ```
2. 第一次動作。馬達會先往下轉約 70° 到休息姿勢，執行前確認前臂不會撞到東西：
   ```sh
   uv run arm_control.py check-direction
   ```
3. 用 `goto` 檢查幾個姿勢：
   ```sh
   uv run arm_control.py goto 70 -78
   uv run arm_control.py goto 18 -18
   uv run arm_control.py goto 8 -8
   uv run arm_control.py rest
   ```
4. 舉手，從慢到快：
   ```sh
   uv run arm_control.py raise --slow 3
   uv run arm_control.py raise --slow 2
   ```
5. 拍手，間隙從大到小：
   ```sh
   uv run arm_control.py clap --slow 3 --gap 10
   uv run arm_control.py clap --slow 2 --gap 6
   uv run arm_control.py clap --slow 2 --gap 0
   ```
6. 整套流程：
   ```sh
   uv run arm_control.py demo
   ```

每一步都看報告裡的「最大追隨誤差」：10° 以內是健康的，接近 20° 時要再放慢。

**B. 裝到肩膀、接上整隻手臂後：真正校正**

1. 一次處理一隻手：`relax`，用水平儀把上臂扶到水平，再跑 `zero right` 或 `zero left`。這次會取代桌上的歸零。
2. 跑 `check-direction`。如果某隻手往下走，就改 `arm_control.py` 開頭的 `RIGHT_SIGN` 或 `LEFT_SIGN`。
3. 跑 `goto 8 -8`，確認兩掌在正中間對齊。

**C. 換成 Arduino 韌體時**

用 `host_console.py` 下 `CAL 0 1138 2958` 和 `CAL 1 2958 1138`。韌體的角度就會跟這支腳本一致。

## 給 Claude：下次接手時

- 角度換算：`tick = 2048 + sign × 仰角 × 4096/360`，右手 sign = +1，左手 sign = −1。
- 韌體的換算是 `elevation = 2 × control − 90`。
- 每一格都要維持「右手比左手高 ≥ 3.8°」。
- 使用者要求：**沒經過同意，不要執行會讓馬達動的指令。**

## 2026-12-11 晚：換零件後 raise 緊急停止

- 使用者換掉壞掉的零件、重新裝回後，`raise --slow 3 --max-speed 40` 在第 4 段觸發「落後 32.3°」緊急停止，懷疑有一隻手轉錯方向。
- **修正一個安全 bug：** 以前緊急停止時，`freeze()` 是在序列埠已關閉後才執行，結果 `PortNotOpenError`，馬達**沒有**停住，還會繼續往最後的目標出力。現在錯誤處理移進 `with bus` 裡面，模擬卡住測試確認停止後 goal = 實際位置。
- `check-direction` 的提示改成正確的 ID（右手 ID 2、左手 ID 1）。
- 判斷方向不需要上扭力：`relax` 後跑 `status --watch`，用手把手臂往前抬，角度應該變**正**。哪隻變負，就把那隻的 `RIGHT_SIGN`/`LEFT_SIGN` 正負對調，然後重新 `zero`、`limits`、`teach`。
- 使用者用 `status --watch` 確認**右手反了**，`RIGHT_SIGN` 改成 `+1`（現在左右都是 +1）。
- `pose_procedure.md` 新增「0.5 確認方向」：怎麼檢查、怎麼改 `arm_control.py` 和三塊 Arduino 各自的 `PAIRS`／`DIR_RIGHT`／`DIR_LEFT`，以及每台記錄表。注意 `arduino_all.ino` 預設 `DIR_LEFT = -1`，跟這台實測不同。
- `arduino_all.ino` 改成機器人 1 的設定：`PAIRS = { {2, 1} }`、`DIR_RIGHT = +1`、`DIR_LEFT = +1`。拍手角度、速度沒動。
- 新增 `arduino_all/make_board.py`：以 `arduino_all.ino` 為範本，產生其他板子的 `.ino`（預設輸出到 `arduino_all/boards/<名稱>/<名稱>.ino`）。尚未在 Arduino IDE 實際編譯（這台 Mac 沒有 arduino-cli）。
- `test_panel.html` 的 `PAIRS` 還是 `[[1,2],[3,4],[5,6]]`，接單台板子時要改成那塊的 ID。
- **改成「跑完流程就產生 Arduino 程式」：** `uv run arm_control.py arduino <名稱> [--gap N] [--force]`，不用接硬體。輸出 `arduino_all/boards/<名稱>/<名稱>.ino`。
  - 抄進去：`RIGHT_ID/LEFT_ID` → `PAIRS`、`RIGHT_SIGN/LEFT_SIGN` → `DIR_*`、poses.json 的休息／舉手／張開、合起再加 `--gap`、左右手各自的 SOFT 範圍。
  - 擋下：姿勢沒教完或有 ✗；姿勢不是在目前 ID／方向下教的（`save_pose` 現在會記下 `ids`、`signs`，舊的 poses.json 沒有，所以要重教）；韌體路徑上兩掌太近。
  - `make_board.py` 改成只被 arm_control 呼叫的模組，只換範本裡「校正設定 BEGIN … END」區塊。
- 韌體範本 `arduino_all.ino`：新增 `RAISE` 指令；`POS` 改成左右手各自的範圍（MIN_R/MAX_R/MIN_L/MAX_L）；`CLAP` 改成右手先上、1.5 秒後左手跟上；`SPEED_CLAP` 1500 → 1000（≈88°/s）。用 stub 標頭以 clang 檢查過語法，**還沒用 Arduino IDE 編譯或上傳**。
- `guide.md` 不再內嵌舊的程式碼副本，改指向範本和產生指令。`test_panel.html` 還沒加 RAISE 按鈕（可用指令列送 `RAISE`），`PAIRS` 仍是 1–6。
- 裝好 `arduino-cli` 1.6.0（Homebrew）和 `SCServo` 1.0.2 函式庫（Arduino 函式庫管理員裡的版本，裝在 ~/Documents/Arduino/libraries，Arduino IDE 也會用到）。範本對 Mega 2560 和 Leonardo 都編譯通過。
- 新增 `arduino_all/flash.sh`：編譯 + 燒錄，燒錄前會要求確認（Arduino 開機會把手臂移到休息姿勢）。Arduino 目前出現在 `/dev/cu.usbserial-140`（CH340，arduino-cli 認不出型號，要自己指定 `--board`）。
- 2026-12-11：使用者手上是 **Uno**，不能用：只有一組硬體 UART（和 USB 共用），而 `SCServo` 的 `pSerial` 是 `HardwareSerial*`，不能接 SoftwareSerial。使用者決定**換 Mega 2560**，程式和產生、燒錄流程都不用改。
- **新指令協定（韌體 + guide.md + test_panel.html）：** ack、eye_on/off（D8）、eye_flash（也收 eye_flask，5 Hz 閃 1 秒後回原狀態）、light_on/off（D7 繼電器）、raise_hand、down_hand、clap（固定 4 下，右手先上、到位後左手跟上）。成功回 `<指令>_ok`，動作類做完才回；失敗回 `error <指令> <原因>`（already_up、already_down、hand_up、not_at_rest、busy_<動作>、timeout、unknown）。clap 只在手放下時接受。到位判斷是每 50 ms 讀位置、誤差 4° 內；逾時 = 預估 ×1.5 + 2 秒，逾時就停在原地、hand=unknown。舊的大寫指令（PING、LED、REST、CLAP n）已移除；維修指令改小寫：stop、torque on/off、pos、read、status。
- 韌體編譯通過（Mega）。`robot1.ino` 已重新產生。燒錄：第一次是 Uno 所以失敗；換 Mega 後 Mac 上看不到任何 USB 序列裝置，還沒燒成。
- 2026-12-11：拔掉 D0/D1 的線後，`robot1.ino` 成功燒進 Mega 2560（`/dev/cu.usbmodem141021`）。實測回 `ready`、`ack_ok`；因為驅動板沒接，開機回 `error boot timeout`、`hand=unknown`，符合預期。燒錄失敗的原因就是 D0/D1 上有接線。
- 還沒測：接上驅動板（D18/D19）後的 down_hand、raise_hand、clap 和到位判斷，以及眼睛燈、繼電器。
- 新增 `arduino_all/rpi_console.py`：假裝是 RPi 的終端機工具。互動模式一鍵一指令（r/d/c/e/E/f/l/L/a/s、空白鍵 stop）、`run` 模式照順序跑並等每個回應、`--sim` 不接硬體。
- **實機測試通過（2026-12-11，Mega + 驅動板 D18/D19）：** `run ack status raise_hand down_hand clap status` 全部 ✓。raise_hand 2.9 s、down_hand 2.8 s、clap（4 下含回休息）6.8 s，到位判斷沒有逾時。拍手是預設 6° 間隙，沒有真的拍到。眼睛燈、繼電器還沒測。
