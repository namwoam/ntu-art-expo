#!/bin/zsh
# 編譯並燒錄一塊板子的程式。
#   ./flash.sh boards/robot1/robot1.ino
#   ./flash.sh boards/robot1/robot1.ino --port /dev/cu.usbserial-140 --board leonardo
#   ./flash.sh boards/robot1/robot1.ino --compile-only
# 預設開發板是 Mega 2560。需要 arduino-cli（brew install arduino-cli）和 SCServo 函式庫（arduino-cli lib install SCServo）。
set -euo pipefail

sketch=""; port=""; board="mega"; compile_only=0; assume_yes=0
while (( $# )); do
  case "$1" in
    --port) port="$2"; shift 2 ;;
    --board) board="$2"; shift 2 ;;
    --compile-only) compile_only=1; shift ;;
    --yes) assume_yes=1; shift ;;
    -h|--help) sed -n 2,7p "$0"; exit 0 ;;
    *) sketch="$1"; shift ;;
  esac
done

case "$board" in
  mega) fqbn="arduino:avr:mega" ;;
  leonardo) fqbn="arduino:avr:leonardo" ;;
  micro) fqbn="arduino:avr:micro" ;;
  *) echo "錯誤：--board 只能是 mega、leonardo 或 micro（需要 Serial1，Uno 不行）。"; exit 1 ;;
esac

if [[ -z "$sketch" || ! -f "$sketch" ]]; then
  echo "錯誤：找不到程式檔「$sketch」。先在 motor_control 執行 uv run arm_control.py arduino <名稱> 產生。"
  exit 1
fi
if [[ "$sketch:t" == "arduino_all.ino" ]]; then
  echo "注意：這是範本，姿勢還沒校正。要燒的是 boards/<名稱>/<名稱>.ino。"
fi

echo "== 編譯 $sketch（$fqbn）"
arduino-cli compile --fqbn "$fqbn" "$sketch"
(( compile_only )) && exit 0

if [[ -z "$port" ]]; then
  # 驅動板是 usbmodem5B91…，不要燒到它；Arduino 通常是 usbserial-*（CH340）或 usbmodem 其他編號。
  candidates=(${(f)"$(ls /dev/cu.usbserial-* /dev/cu.usbmodem* 2>/dev/null | grep -v usbmodem5B91 || true)"})
  if (( ${#candidates} != 1 )); then
    echo "錯誤：找到 ${#candidates} 個可能的 Arduino 序列埠，請用 --port 指定："
    arduino-cli board list
    exit 1
  fi
  port="$candidates[1]"
fi

echo
echo "準備燒錄到 $port。"
echo "燒完 Arduino 會重開，一開機就把手臂移到休息姿勢。"
echo "請確認：手臂旁邊沒有人和東西，或先關掉 12 V。"
if (( ! assume_yes )); then
  read "answer?確認燒錄？輸入 y 繼續："
  [[ "$answer" == "y" ]] || { echo "已取消。"; exit 1; }
fi
arduino-cli upload --fqbn "$fqbn" --port "$port" "$sketch"
echo "完成。打開 test_panel.html 或序列埠監看視窗（115200），應該會看到 ready。"
