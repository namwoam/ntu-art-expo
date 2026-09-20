/* Future Alumni Lecture - one robot per board, two Feetech STS3215 bus servos.
 * Target: ATmega32U4 (arduino:avr:leonardo or :micro). Library: FTServo 2.0.0.
 * Servo power: external 12 V, fused branch, physical DC disconnect. The bus is
 * 1 Mbps half-duplex TTL on Serial1 (D1 TX through 1k, D0 RX tapped directly).
 * Read ../../fabrication/README.md and sheet4_electrical.svg before wiring.
 *
 * SAFETY NOTE THAT DIFFERS FROM THE OLD PWM BUILD:
 * a bus servo holds its last position in its own hardware. Resetting or
 * unplugging this board does NOT limp the arms - only opening the 12 V
 * disconnect does. Torque is therefore disabled explicitly in setup() before
 * anything else, and on every disarm path.
 */
#include <SCServo.h>
#include <EEPROM.h>
#include "MotionCore.h"

using namespace Audience;
constexpr uint8_t STOP_NC=2,ARM_BUTTON=3,MIC_PIN=A0;
constexpr uint8_t SERVO_ID[2]={1,2};          // 1 = right arm, 2 = left arm
constexpr uint32_t HOST_TIMEOUT_MS=2500;
constexpr uint32_t CAL_MAGIC=0x41554435;      // bumped: steps, not microseconds
constexpr int16_t STEP_MIN=0,STEP_MAX=4095;   // STS3215 is 4096 steps / 360 deg

struct Calibration {uint32_t magic;int16_t at5[2];int16_t at85[2];uint8_t validMask;uint8_t identity;uint16_t checksum;};
Calibration cal;
Controller controller;
SMS_STS bus;
char line[80];uint8_t lineLen=0;bool lineOverflow=false;
uint32_t lastHeartbeat=0,lastTick=0,windowStarted=0,loudStarted=0,lastLoud=0;
uint16_t micMin=1023,micMax=0,shoutThreshold=300,quietThreshold=200;
float lastSent[2]={REST_R,REST_L};
bool loud=false,wasStopOpen=false,torqueOn=false;

uint16_t checksum(const Calibration &c) {
  uint16_t s=0x5231;const uint8_t *p=reinterpret_cast<const uint8_t*>(&c);
  for(size_t i=0;i<sizeof(c)-sizeof(c.checksum);i++)s=uint16_t((s<<5)|(s>>11))^p[i];
  return s;
}
void factoryCalibration() {
  memset(&cal,0,sizeof(cal));cal.magic=CAL_MAGIC;
  // Illustrative mid-travel endpoints, deliberately not marked valid. 1820 steps
  // spans the 160 deg of shoulder travel that control 5..85 represents.
  cal.at5[0]=1138;cal.at85[0]=2958;cal.at5[1]=2958;cal.at85[1]=1138;
  cal.identity=0;cal.checksum=checksum(cal);
}
bool calibrationReady() {return (cal.validMask&0x03)==0x03;}
int16_t stepFor(uint8_t channel,float command) {
  float f=(clamp(command,5,85)-5)/80;
  long v=lroundf(cal.at5[channel]+f*(long(cal.at85[channel])-long(cal.at5[channel])));
  return int16_t(v<STEP_MIN?STEP_MIN:(v>STEP_MAX?STEP_MAX:v));
}
void torqueOff() {
  for(uint8_t i=0;i<2;i++)bus.EnableTorque(SERVO_ID[i],0);
  torqueOn=false;
}
void detachAll(const __FlashStringHelper *reason) {
  controller.disarm();torqueOff();
  Serial.print(F("DISARMED "));Serial.println(reason);loud=false;
}
void armOutputs(uint32_t now) {
  if(controller.armed) {Serial.println(F("ALREADY_ARMED"));return;}
  if(digitalRead(STOP_NC)!=LOW) {Serial.println(F("ERR STOP_OPEN"));return;}
  if(digitalRead(ARM_BUTTON)!=LOW) {Serial.println(F("ERR HOLD_ARM_BUTTON"));return;}
  if(!calibrationReady()) {Serial.println(F("ERR CALIBRATE_BOTH_CHANNELS"));return;}
  controller.reset(3);controller.count=1;controller.identity=cal.identity;
  // Move to rest before enabling torque, so the arm does not snap on arming.
  for(uint8_t i=0;i<2;i++) {
    bus.EnableTorque(SERVO_ID[i],1);
    bus.WritePosEx(SERVO_ID[i],stepFor(i,i?REST_L:REST_R),600,30);
    lastSent[i]=i?REST_L:REST_R;
  }
  torqueOn=true;controller.arm();lastHeartbeat=now;Serial.println(F("ARMED"));
}
void sendPose() {
  // Re-issued every tick; speed is derived from this tick's step delta so the
  // servo tracks the motion profile instead of running its own ramp.
  const float want[2]={controller.robot[0].right,controller.robot[0].left};
  for(uint8_t i=0;i<2;i++) {
    int16_t from=stepFor(i,lastSent[i]),to=stepFor(i,want[i]);
    uint16_t delta=uint16_t(abs(int(to)-int(from)));
    uint16_t speed=uint16_t(constrain(long(delta)*42L,300L,3000L));
    bus.WritePosEx(SERVO_ID[i],to,speed,40);
    lastSent[i]=want[i];
  }
}
bool integerToken(const char *p,long &v) {
  if(!p||!*p)return false;char *end=nullptr;v=strtol(p,&end,10);return *end=='\0';
}
void command(char *buf,uint32_t now) {
  char *save=nullptr;char *cmd=strtok_r(buf," \t",&save);if(!cmd)return;
  if(!strcmp(cmd,"PING")) {lastHeartbeat=now;Serial.println(F("PONG"));return;}
  if(!strcmp(cmd,"DISARM")) {detachAll(F("USER"));return;}
  if(!strcmp(cmd,"STATUS")) {
    Serial.print(F("ROBOT "));Serial.print(cal.identity);
    Serial.print(F(" ARMED "));Serial.print(controller.armed);
    Serial.print(F(" TORQUE "));Serial.print(torqueOn);
    Serial.print(F(" CAL_MASK "));Serial.println(cal.validMask,HEX);return;
  }
  if(!strcmp(cmd,"TEMP")) {
    for(uint8_t i=0;i<2;i++) {
      int t=bus.ReadTemper(SERVO_ID[i]),v=bus.ReadVoltage(SERVO_ID[i]);
      Serial.print(F("ID "));Serial.print(SERVO_ID[i]);
      Serial.print(F(" TEMP "));Serial.print(t);
      Serial.print(F(" DECIVOLT "));Serial.println(v);
    }
    return;
  }
  if(!strcmp(cmd,"ARM")) {armOutputs(now);return;}
  if(!strcmp(cmd,"ID")) {
    if(controller.armed) {Serial.println(F("ERR DISARM_FIRST"));return;}
    long v;if(!integerToken(strtok_r(nullptr," \t",&save),v)||v<0||v>2) {Serial.println(F("ERR ID_0_2"));return;}
    cal.identity=uint8_t(v);cal.checksum=checksum(cal);EEPROM.put(0,cal);
    controller.identity=cal.identity;Serial.print(F("ROBOT "));Serial.println(cal.identity);return;
  }
  if(!strcmp(cmd,"CAL")) {
    if(controller.armed) {Serial.println(F("ERR DISARM_FIRST"));return;}
    long ch,a,b;
    if(!integerToken(strtok_r(nullptr," \t",&save),ch)||
       !integerToken(strtok_r(nullptr," \t",&save),a)||
       !integerToken(strtok_r(nullptr," \t",&save),b)) {Serial.println(F("ERR CAL_ARGS"));return;}
    if(ch<0||ch>1) {Serial.println(F("ERR CAL_CHANNEL"));return;}
    if(a<STEP_MIN||a>STEP_MAX||b<STEP_MIN||b>STEP_MAX) {Serial.println(F("ERR CAL_RANGE"));return;}
    if(labs(a-b)<600) {Serial.println(F("ERR CAL_SPAN"));return;}
    cal.at5[ch]=int16_t(a);cal.at85[ch]=int16_t(b);cal.validMask|=(1u<<ch);
    cal.checksum=checksum(cal);EEPROM.put(0,cal);Serial.println(F("CAL_STORED"));return;
  }
  if(!controller.armed) {Serial.println(F("ERR NOT_ARMED"));return;}
  if(!strcmp(cmd,"Q")) {controller.question(0,now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"KEY")) {long n;integerToken(strtok_r(nullptr," \t",&save),n);controller.keyword(uint8_t(n),now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"SHOUT")) {controller.shout(now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"TREMBLE")) {controller.tremble(now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"QUIET")) {controller.quiet(now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"CLAP")) {controller.clap(now);Serial.println(F("OK"));return;}
  if(!strcmp(cmd,"THRESHOLD")) {
    long hi,lo;
    if(!integerToken(strtok_r(nullptr," \t",&save),hi)||
       !integerToken(strtok_r(nullptr," \t",&save),lo)||hi<=lo||hi>1023||lo<0) {Serial.println(F("ERR THRESHOLD"));return;}
    shoutThreshold=uint16_t(hi);quietThreshold=uint16_t(lo);Serial.println(F("OK"));return;
  }
  Serial.println(F("ERR UNKNOWN"));
}
void readSerial(uint32_t now) {
  while(Serial.available()) {
    char c=char(Serial.read());
    if(c=='\r')continue;
    if(c=='\n') {
      if(lineOverflow) {Serial.println(F("ERR LINE_TOO_LONG"));}
      else {line[lineLen]='\0';command(line,now);}
      lineLen=0;lineOverflow=false;continue;
    }
    if(lineLen<sizeof(line)-1)line[lineLen++]=c;else lineOverflow=true;
  }
}
void setup() {
  pinMode(STOP_NC,INPUT_PULLUP);pinMode(ARM_BUTTON,INPUT_PULLUP);
  Serial.begin(115200);
  Serial1.begin(1000000);bus.pSerial=&Serial1;
  delay(50);
  torqueOff();                 // before anything else: the servos may still be holding
  EEPROM.get(0,cal);
  if(cal.magic!=CAL_MAGIC||cal.checksum!=checksum(cal))factoryCalibration();
  controller.reset(3);controller.count=1;controller.identity=cal.identity;
  wasStopOpen=digitalRead(STOP_NC)!=LOW;
  // No hardware watchdog on this target. A WDT reset on a Caterina-bootloader
  // 32U4 can trap the board in the bootloader, and because bus servos hold
  // torque in their own hardware that would leave the arms locked with nothing
  // driving them. The heartbeat timeout and the STOP loop are the safety path.
}
void loop() {
  uint32_t now=millis();
  readSerial(now);

  bool stopOpen=digitalRead(STOP_NC)!=LOW;
  if(stopOpen&&!wasStopOpen)detachAll(F("STOP"));
  wasStopOpen=stopOpen;

  if(controller.armed&&now-lastHeartbeat>HOST_TIMEOUT_MS)detachAll(F("HEARTBEAT"));

  uint16_t v=uint16_t(analogRead(MIC_PIN));
  if(v<micMin)micMin=v;
  if(v>micMax)micMax=v;
  if(now-windowStarted>=50) {
    uint16_t pp=uint16_t(micMax-micMin);
    if(!loud&&pp>=shoutThreshold) {loud=true;loudStarted=now;}
    else if(loud&&pp<=quietThreshold&&now-loudStarted>200)loud=false;
    if(loud)lastLoud=now;
    micMin=1023;micMax=0;windowStarted=now;
  }

  if(now-lastTick>=33) {
    lastTick=now;
    controller.tick(now);
    if(controller.armed&&torqueOn)sendPose();
  }
}
