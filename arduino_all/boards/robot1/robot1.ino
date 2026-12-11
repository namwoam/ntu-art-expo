// 繼電器燈管、眼睛燈、手臂（STS3215 匯流排馬達）控制
// 板子：Arduino Mega 2560（需要 Serial1）
// RPi ── USB(Serial, 115200) ── Arduino ── Serial1(1 Mbps) ── Bus Servo Adapter (A)，跳線帽在 A
//   驅動板 TX → Mega TX1（D18）、驅動板 RX → Mega RX1（D19）、GND 共地（Waveshare 說明是同名對接）
// 函式庫：SCServo（SMS_STS）
// 指令表見 guide.md。每行一個指令，以 \n 結尾；成功回 <指令>_ok，失敗回 error <指令> <原因>。

#include <SCServo.h>

// ===== 可調設定 =====
const int RELAY_PIN = 7;               // 繼電器燈管
const int RELAY_ON  = HIGH;            // 繼電器若是 LOW 觸發，改成 LOW
const int RELAY_OFF = (RELAY_ON == HIGH) ? LOW : HIGH;
const int EYE_PIN   = 8;               // 眼睛燈：一支 GPIO，HIGH = 亮

// ===== 校正設定 BEGIN（由 motor_control 的 arm_control.py arduino 產生，不要手改）=====
// robot1：2026-12-11 15:41 由 arm_control.py arduino 產生。拍手合起比教的 clap_close 多留 6° 間隙。
const uint8_t PAIRS[][2] = { {2, 1} };        // {右手 ID, 左手 ID}
const int DIR_RIGHT = +1;                      // +1 = 往前抬（α 增加）時馬達位置值增加
const int DIR_LEFT  = +1;
const float REST_R  = -6.9, REST_L = -9.1;    // 休息
const float RAISE_R = 135.0, RAISE_L = 0.1;    // 舉手最高點
const float OPEN_R  = 60.2, OPEN_L = 45.5;    // 拍手張開
const float SHUT_R  = 56.8, SHUT_L = 48.6;    // 拍手合起
const float MIN_R = -90, MAX_R = 135;          // 右手可用範圍（POS 指令檢查）
const float MIN_L = -90, MAX_L = 90;           // 左手可用範圍
// ===== 校正設定 END =====
const uint8_t N_PAIRS = sizeof(PAIRS) / sizeof(PAIRS[0]);

const uint8_t  CLAP_TIMES      = 4;       // clap 拍幾下
const unsigned long HALF_PERIOD_MS = 333; // 1.5 Hz 拍手 → 半週期約 333 ms
const unsigned long FLASH_MS   = 1000;    // eye_flash 總長
const unsigned long BLINK_MS   = 100;     // eye_flash 每 100 ms 切換一次（5 Hz）
const uint16_t SPEED_MOVE = 600,  ACC_MOVE = 30;   // 一般移動（600 steps/s ≈ 53°/s）
const uint16_t SPEED_CLAP = 1000, ACC_CLAP = 50;   // 拍手（1000 steps/s ≈ 88°/s）
const float    ARRIVE_DEG = 4;            // 離目標這麼近就算到了
const unsigned long CHECK_MS = 50;        // 每 50 ms 讀一次馬達位置
// =====================

SMS_STS st;
bool lightOn = false, eyeOn = false;

// 手臂狀態：DOWN = 在休息姿勢，UP = 在舉手姿勢，UNKNOWN = 停在別處（stop、pos、扭力關、逾時後）
enum Hand { HAND_DOWN, HAND_UP, HAND_UNKNOWN };
Hand hand = HAND_UNKNOWN;

// 正在進行的手臂動作
enum Job { JOB_NONE, JOB_BOOT, JOB_RAISE, JOB_DOWN, JOB_CLAP };
enum Step { STEP_MOVE, STEP_RIGHT_UP, STEP_LEFT_UP, STEP_SHUT, STEP_OPEN, STEP_RETURN };
Job job = JOB_NONE;
Step step = STEP_MOVE;
float targetR = 0, targetL = 0;
unsigned long stepStart = 0, stepTimeout = 0, lastCheck = 0;
uint8_t clapsLeft = 0;

// 眼睛閃爍
bool flashing = false, eyeBefore = false;
unsigned long flashStart = 0;

char buf[48];
uint8_t len = 0;

const char *jobName(Job j) {
  switch (j) {
    case JOB_RAISE: return "raise_hand";
    case JOB_DOWN:  return "down_hand";
    case JOB_CLAP:  return "clap";
    case JOB_BOOT:  return "boot";
    default:        return "none";
  }
}

int sideOf(uint8_t id) {  // 0 = 右手、1 = 左手、-1 = 不在清單裡
  for (uint8_t i = 0; i < N_PAIRS; i++) {
    if (PAIRS[i][0] == id) return 0;
    if (PAIRS[i][1] == id) return 1;
  }
  return -1;
}

int16_t degToPos(uint8_t id, float deg) {
  int dir = sideOf(id) == 0 ? DIR_RIGHT : DIR_LEFT;
  return 2048 + (int16_t)(dir * deg * 4096.0 / 360.0);
}

void moveTo(uint8_t id, float deg, uint16_t speed, uint8_t acc) {
  st.WritePosEx(id, degToPos(id, deg), speed, acc);
}

// 開始一段移動。right / left 為 false 的那隻手不動；逾時依距離估算。
void startMove(float r, float l, bool right, bool left, uint16_t speed, uint8_t acc) {
  float far = 0;
  for (uint8_t i = 0; i < N_PAIRS; i++) {
    for (uint8_t j = 0; j < 2; j++) {
      if ((j == 0 && !right) || (j == 1 && !left)) continue;
      float deg = j == 0 ? r : l;
      int pos = st.ReadPos(PAIRS[i][j]);
      if (pos >= 0) far = max(far, abs(pos - degToPos(PAIRS[i][j], deg)) * 360.0 / 4096.0);
      moveTo(PAIRS[i][j], deg, speed, acc);
    }
  }
  if (right) targetR = r;
  if (left)  targetL = l;
  stepStart = millis();
  stepTimeout = (unsigned long)(far / (speed * 360.0 / 4096.0) * 1500.0) + 2000;  // 預估時間 × 1.5 + 2 秒
}

// 兩隻手都到目標了嗎？
bool arrived() {
  for (uint8_t i = 0; i < N_PAIRS; i++) {
    for (uint8_t j = 0; j < 2; j++) {
      uint8_t id = PAIRS[i][j];
      int pos = st.ReadPos(id);
      if (pos < 0) return false;
      if (abs(pos - degToPos(id, j == 0 ? targetR : targetL)) > ARRIVE_DEG * 4096.0 / 360.0) return false;
    }
  }
  return true;
}

// 停在目前位置
void holdHere() {
  for (uint8_t i = 0; i < N_PAIRS; i++) {
    for (uint8_t j = 0; j < 2; j++) {
      int pos = st.ReadPos(PAIRS[i][j]);
      if (pos >= 0) st.WritePosEx(PAIRS[i][j], pos, SPEED_MOVE, ACC_MOVE);
    }
  }
}

void finishJob(Hand result) {
  Job done = job;
  job = JOB_NONE;
  hand = result;
  if (done == JOB_BOOT) return;  // 開機回休息不回覆
  Serial.print(jobName(done)); Serial.println(F("_ok"));
}

void failJob(const char *reason) {
  Job failed = job;
  holdHere();
  job = JOB_NONE;
  hand = HAND_UNKNOWN;
  Serial.print(F("error ")); Serial.print(jobName(failed)); Serial.print(' '); Serial.println(reason);
}

void updateJob() {
  if (job == JOB_NONE) return;
  unsigned long now = millis(), t = now - stepStart;

  // 拍手的開合是照節奏走，不等到位
  if (job == JOB_CLAP && (step == STEP_SHUT || step == STEP_OPEN)) {
    if (t < HALF_PERIOD_MS) return;
    if (step == STEP_SHUT) {
      clapsLeft--;
      startMove(OPEN_R, OPEN_L, true, true, SPEED_CLAP, ACC_CLAP);
      step = STEP_OPEN;
    } else if (clapsLeft > 0) {
      startMove(SHUT_R, SHUT_L, true, true, SPEED_CLAP, ACC_CLAP);
      step = STEP_SHUT;
    } else {
      startMove(REST_R, REST_L, true, true, SPEED_MOVE, ACC_MOVE);  // 拍完回休息
      step = STEP_RETURN;
    }
    return;
  }

  if (now - lastCheck < CHECK_MS) return;
  lastCheck = now;
  if (!arrived()) {
    if (t > stepTimeout) failJob("timeout");  // 卡住、撞到或扭力不足
    return;
  }
  switch (job) {
    case JOB_BOOT:
    case JOB_DOWN:  finishJob(HAND_DOWN); break;
    case JOB_RAISE: finishJob(HAND_UP);   break;
    case JOB_CLAP:
      if (step == STEP_RIGHT_UP) {          // 右手到了，左手跟上
        startMove(OPEN_R, OPEN_L, false, true, SPEED_MOVE, ACC_MOVE);
        step = STEP_LEFT_UP;
      } else if (step == STEP_LEFT_UP) {    // 兩手都到張開位置，開始拍
        clapsLeft = CLAP_TIMES;
        startMove(SHUT_R, SHUT_L, true, true, SPEED_CLAP, ACC_CLAP);
        step = STEP_SHUT;
      } else if (step == STEP_RETURN) {
        finishJob(HAND_DOWN);
      }
      break;
    default: break;
  }
}

void setEye(bool on) {
  digitalWrite(EYE_PIN, on ? HIGH : LOW);
}

void updateFlash() {
  if (!flashing) return;
  unsigned long t = millis() - flashStart;
  if (t >= FLASH_MS) {
    flashing = false;
    setEye(eyeBefore);  // 回到閃爍前的狀態
    Serial.println(F("eye_flash_ok"));
  } else {
    setEye(((t / BLINK_MS) % 2 == 0) != eyeBefore);  // 先切成相反狀態，再來回切換
  }
}

void setLight(bool on) {
  lightOn = on;
  digitalWrite(RELAY_PIN, on ? RELAY_ON : RELAY_OFF);
}

void setTorque(bool on) {
  for (uint8_t i = 0; i < N_PAIRS; i++) {
    st.EnableTorque(PAIRS[i][0], on);
    st.EnableTorque(PAIRS[i][1], on);
  }
}

void error(const char *cmd, const char *reason) {
  Serial.print(F("error ")); Serial.print(cmd); Serial.print(' '); Serial.println(reason);
}

// 手臂正在動就拒絕，回傳 true 代表已回覆錯誤
bool busy(const char *cmd) {
  if (job == JOB_NONE) return false;
  Serial.print(F("error ")); Serial.print(cmd); Serial.print(F(" busy_")); Serial.println(jobName(job));
  return true;
}

void handle(char *line) {
  for (char *p = line; *p; p++) *p = tolower(*p);  // 大小寫都接受

  char cmd[16] = "", arg1[12] = "", arg2[12] = "";
  int n = sscanf(line, "%15s %11s %11s", cmd, arg1, arg2);
  if (n <= 0) return;

  if (!strcmp(cmd, "ack")) {
    Serial.println(F("ack_ok"));

  } else if (!strcmp(cmd, "eye_on") || !strcmp(cmd, "eye_off")) {
    bool on = !strcmp(cmd, "eye_on");
    if (flashing) { error(cmd, "busy_eye_flash"); return; }
    eyeOn = on; setEye(on);
    Serial.print(cmd); Serial.println(F("_ok"));

  } else if (!strcmp(cmd, "eye_flash") || !strcmp(cmd, "eye_flask")) {  // eye_flask：接受原本的拼法
    if (flashing) { error("eye_flash", "busy_eye_flash"); return; }
    eyeBefore = eyeOn;
    flashing = true;
    flashStart = millis();
    setEye(!eyeBefore);

  } else if (!strcmp(cmd, "light_on") || !strcmp(cmd, "light_off")) {
    setLight(!strcmp(cmd, "light_on"));
    Serial.print(cmd); Serial.println(F("_ok"));

  } else if (!strcmp(cmd, "raise_hand")) {
    if (busy(cmd)) return;
    if (hand == HAND_UP) { error(cmd, "already_up"); return; }
    job = JOB_RAISE; step = STEP_MOVE;
    startMove(RAISE_R, RAISE_L, true, true, SPEED_MOVE, ACC_MOVE);

  } else if (!strcmp(cmd, "down_hand")) {
    if (busy(cmd)) return;
    if (hand == HAND_DOWN) { error(cmd, "already_down"); return; }
    job = JOB_DOWN; step = STEP_MOVE;
    startMove(REST_R, REST_L, true, true, SPEED_MOVE, ACC_MOVE);

  } else if (!strcmp(cmd, "clap")) {
    if (busy(cmd)) return;
    if (hand != HAND_DOWN) { error(cmd, hand == HAND_UP ? "hand_up" : "not_at_rest"); return; }
    job = JOB_CLAP; step = STEP_RIGHT_UP;
    startMove(OPEN_R, OPEN_L, true, false, SPEED_MOVE, ACC_MOVE);  // 右手先上

  // ── 維修用指令 ──
  } else if (!strcmp(cmd, "stop")) {
    job = JOB_NONE;
    holdHere();
    hand = HAND_UNKNOWN;
    Serial.println(F("stop_ok"));

  } else if (!strcmp(cmd, "torque") && n >= 2 && (!strcmp(arg1, "on") || !strcmp(arg1, "off"))) {
    bool on = !strcmp(arg1, "on");
    if (!on) job = JOB_NONE;
    if (on) holdHere();  // 先把目標設成現在位置，上扭力時才不會跳
    setTorque(on);
    hand = HAND_UNKNOWN;
    Serial.print(F("torque_")); Serial.print(arg1); Serial.println(F("_ok"));

  } else if (!strcmp(cmd, "pos") && n >= 3) {
    int id = atoi(arg1);
    float deg = atof(arg2);
    int side = sideOf(id);
    float lo = side == 0 ? MIN_R : MIN_L, hi = side == 0 ? MAX_R : MAX_L;
    if (busy(cmd)) return;
    if (side < 0)                  { error(cmd, "bad_id"); return; }
    if (deg < lo || deg > hi)      { error(cmd, "range"); return; }
    moveTo(id, deg, SPEED_MOVE, ACC_MOVE);
    hand = HAND_UNKNOWN;
    Serial.print(F("pos_ok ")); Serial.print(id); Serial.print(' '); Serial.println(arg2);

  } else if (!strcmp(cmd, "read") && n >= 2) {
    int id = atoi(arg1);
    if (sideOf(id) < 0) { error(cmd, "bad_id"); return; }
    int pos = st.ReadPos(id);
    if (pos < 0) { error(cmd, "no_servo"); return; }
    Serial.print(F("read_ok ")); Serial.print(id);
    Serial.print(F(" pos=")); Serial.print(pos);
    Serial.print(F(" load=")); Serial.print(st.ReadLoad(id));
    Serial.print(F(" temp=")); Serial.println(st.ReadTemper(id));

  } else if (!strcmp(cmd, "status")) {
    Serial.print(F("status_ok hand="));
    Serial.print(hand == HAND_DOWN ? F("down") : hand == HAND_UP ? F("up") : F("unknown"));
    Serial.print(F(" job=")); Serial.print(jobName(job));
    Serial.print(F(" eye=")); Serial.print(eyeOn ? 1 : 0);
    Serial.print(F(" light=")); Serial.println(lightOn ? 1 : 0);

  } else {
    Serial.print(F("error unknown ")); Serial.println(line);
  }
}

void setup() {
  digitalWrite(RELAY_PIN, RELAY_OFF);   // 先寫關閉再設 OUTPUT，避免開機閃一下
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(EYE_PIN, LOW);
  pinMode(EYE_PIN, OUTPUT);

  Serial.begin(115200);                 // 和 RPi 通訊
  Serial1.begin(1000000);               // 和驅動板通訊（STS3215 預設 1 Mbps）
  st.pSerial = &Serial1;

  delay(500);
  job = JOB_BOOT; step = STEP_MOVE;     // 開機慢慢回休息，到了才算 hand=down
  startMove(REST_R, REST_L, true, true, SPEED_MOVE, ACC_MOVE);
  Serial.println(F("ready"));
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      buf[len] = '\0';
      if (len > 0) handle(buf);
      len = 0;
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
  updateJob();
  updateFlash();
}
