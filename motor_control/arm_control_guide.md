# 手臂控制：歸零、舉手、拍手

> **2026-12-11 起，請改照 [pose_procedure.md](pose_procedure.md) 操作。** 現在以自然下垂為 0°，姿勢用 `teach` 教。本文件裡「0° = 水平」與 ±80° 的描述已經過時。

用 [arm_control.py](arm_control.py) 控制一台機器人的兩隻手臂（STS3215，ID 1 = 右手，ID 2 = 左手）。動作曲線逐格移植自展演韌體 `robotic_audience/arduino/robotic_audience/MotionCore.h`，所以這裡測到的，就是展演時會跑的動作。

硬體接法與 [servo_instruction.md](servo_instruction.md) 相同：Waveshare 轉接板（跳線在 B）、獨立 12 V 電源。

## 角度怎麼算

| 仰角 | 意思 |
|---|---|
| 0° | 上臂水平朝前（= 馬達 tick 2048） |
| −90° | 自然下垂 |
| +70° | 舉手 |
| −66° / −78° | 休息：右手 / 左手 |

- 動作範圍限制在 ±80°。
- 兩手的手掌在同一條圓弧上，所以**右手永遠比左手高至少 3.8°**，否則兩掌會相撞。腳本每一格都會強制這條規則。
- 左右馬達鏡像安裝，同樣是「往上」，左手的 tick 是減少的（腳本裡的 `LEFT_SIGN = -1`）。

### 為什麼歸零點是 tick 2048，不是 0

`servo_wiggle.py --home` 會把馬達轉到 tick 0，那剛好是 360° 的接縫。從 tick 4090 走到 tick 0 時，馬達可能繞遠路轉將近一整圈。**裝了手臂之後不要再用 `servo_wiggle.py --home`。** 把 0° 放在 2048，整個 ±80° 的工作範圍（tick 1138–2958）都在中間，永遠碰不到接縫。

## 現在：只有馬達、沒有手臂

先用 `--dry-run` 預覽任何指令。它模擬兩顆馬達，不需要接電。

```sh
uv run arm_control.py demo --dry-run
```

1. **重開 12 V。** 如果之前跑過 `servo_wiggle.py`，馬達可能還停在步進模式。
2. **讀狀態**（不會動）：
   ```sh
   uv run arm_control.py status
   ```
3. **放鬆，在舵盤上做記號。** 先 `relax`，然後用麥克筆在每顆舵盤上畫一條線，指向你要當作「水平朝前」的方向。
   ```sh
   uv run arm_control.py relax
   ```
4. **歸零，一次一顆。** 把記號轉到水平，按 Enter：
   ```sh
   uv run arm_control.py zero right
   uv run arm_control.py zero left
   uv run arm_control.py status
   ```
   兩顆都應該顯示 +0.0°、tick 2048。
   歸零寫在馬達自己的 EEPROM，斷電後仍會記住。可以重做很多次。
5. **寫入硬限位**（建議）。限位是 ±95°，寫在馬達裡，就算程式出錯，馬達也不會轉到範圍外：
   ```sh
   uv run arm_control.py limits
   ```
   設了限位之後 `servo_wiggle.py` 會拒絕執行。要用它時先跑 `limits --clear`。
6. **確認方向**：右手先往上 30°，接著左手往上 30°，然後兩手一起回來。
   ```sh
   uv run arm_control.py check-direction
   ```
7. **動作測試**（預設半速、50% 扭力）：
   ```sh
   uv run arm_control.py rest
   uv run arm_control.py raise
   uv run arm_control.py raise --tremble --hold 3
   uv run arm_control.py clap
   uv run arm_control.py demo
   uv run arm_control.py goto 20 -20
   ```
   `goto` 的兩個數字是自己指定的右手、左手仰角。

每個動作都會先用 20°/s 的速度慢慢回到休息姿勢，最後印出最高速度與最大追隨誤差，結束後扭力保持開啟。

## 之後：裝上手臂

1. `relax`，再開 `status --watch`。用手轉舵盤，直到讀數接近 0°。
2. 斷 12 V，在這個齒位套上手臂，讓上臂盡量水平。花鍵一齒約 14°，不用完全對準。
3. 一次只處理一隻手：另一隻手讓它自然下垂。用水平儀（手機也可以）把上臂扶到水平，再執行 `zero right`（或 `zero left`）。這一步會補上花鍵對不準的誤差。
4. 裝上肩膀之後再跑一次 `check-direction`。如果某隻手往下走，就把 `arm_control.py` 開頭的 `RIGHT_SIGN` 或 `LEFT_SIGN` 改成相反號，並同時改韌體的 `cal.at5` / `cal.at85`。
5. 第一次動作要非常慢，兩掌之間留大間隙：
   ```sh
   uv run arm_control.py clap --slow 3 --gap 10 --torque 400
   ```
   每次只放寬一項，依序是 `--gap` → `--slow` → `--torque`。`--gap 0` 表示兩掌真的拍到。

**扭力不足的警告：** 拍手時兩隻手都接近水平，這是力矩最大的姿勢（約 14.7 kg·cm，見 CLAUDE.md 缺陷 1）。沒有裝平衡彈簧時，50% 扭力上限可能撐不住。手臂下垂、追隨誤差超過 20° 時，腳本會自動停住。**先裝平衡彈簧，再調高 `--torque`。**

## 保護機制

| 機制 | 作用 |
|---|---|
| 開扭力前先把目標設成目前位置 | 上電時不會猛然跳動 |
| 開機與 `goto` 用餘弦曲線，最高 20°/s | 從任何位置都慢慢回到休息 |
| `--slow`（預設 2） | 所有展演動作放慢 |
| `--torque`（預設 500 = 50%） | 撞到東西時的最大出力。這是 RAM 設定，斷電後恢復 |
| 每一段動作開始前計算最高速度 | 超過 180°/s 就拒絕執行 |
| 每一格都讀實際位置 | 落後超過 20° 達 0.3 秒，就停在原地（判定卡住或撞到） |
| 右手比左手高 ≥ 3.8° | 兩掌不會互撞 |
| ±80° 軟限位、±95° EEPROM 硬限位 | 不會轉過頭 |
| 溫度 ≥ 60 °C 拒絕執行 | 避免過熱 |
| `--gap`（預設 6°） | 拍手時兩掌先不碰到 |

## 緊急停止

- **Ctrl-C**：停在目前位置，扭力仍開著，手臂不會掉下來。
- **`relax`**：關扭力。裝了手臂時，手臂會掉到下垂位置，要先用手扶著。
- **關掉 12 V**：唯一真正斷電的方法。匯流排馬達會自己維持位置，拔 USB 或重開電腦都不會讓它放鬆。

## 已知問題：韌體的放手（DROP）太快

`MotionCore.h` 的 `DROP` 要在 14 格（0.47 秒）內把手從 +70° 放到 −66°，最高約 **290°/s**。這超過 STS3215 的空載極限（約 270°/s）。之前只修了 `RAISE`。所以：

- `raise --slow 1` 會被拒絕；至少要 `--slow 1.7`。
- 展演韌體目前會叫馬達做它做不到的動作。手臂往下甩時，可能壓過休息位置，撞到左手。建議把 `DROP` 延長到 28 格以上，再上機。

## 這份腳本沒有在實機上驗證過

目前只在 `--dry-run` 模擬下測過。模擬沒有加速度和負載，實機的追隨誤差會比較大。下面兩項是根據 Feetech 文件寫的，第一次在實機上執行時請確認：

- `zero`：寫 128 到暫存器 0x28 做中位校正。執行後用 `status` 確認 tick 是 2048。
- 速度單位是 steps/s，跟韌體 `WritePosEx` 相同。如果實機追隨誤差很大，回報給我。
