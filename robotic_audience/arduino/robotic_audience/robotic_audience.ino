/* Future Alumni Lecture — three physical clappers, six positional servos.
 * Target: Arduino Mega 2560, arduino:avr:mega. Library: Servo 1.3.0.
 * Servo power: external regulated 6 V, fused branches, physical DC disconnect.
 * Read ../../design/BUILD_NOTES.md and ../README.md before fitting the arms.
 */
#include <Servo.h>
#include <EEPROM.h>
#include <avr/wdt.h>
#include "MotionCore.h"

using namespace Audience;
constexpr uint8_t STOP_NC=22,ARM_BUTTON=23,MIC_PIN=A0;
constexpr uint8_t RIGHT_PIN[6]={2,4,6,8,10,12},LEFT_PIN[6]={3,5,7,9,11,13};
constexpr uint32_t HOST_TIMEOUT_MS=2500;
constexpr uint32_t CAL_MAGIC=0x41554434;
struct Calibration {uint32_t magic;uint16_t at5[12];uint16_t at85[12];uint16_t validMask;uint16_t checksum;};
Calibration cal;
Controller controller;
Servo servos[12];
char line[80];uint8_t lineLen=0;bool lineOverflow=false;
uint32_t lastHeartbeat=0,lastTick=0,windowStarted=0,loudStarted=0,lastLoud=0;
uint16_t micMin=1023,micMax=0,shoutThreshold=300,quietThreshold=200;
bool loud=false,wasStopOpen=false;

uint16_t checksum(const Calibration &c) {
  uint16_t s=0x5231;const uint8_t *p=reinterpret_cast<const uint8_t*>(&c);
  for(size_t i=0;i<sizeof(c)-sizeof(c.checksum);i++)s=uint16_t((s<<5)|(s>>11))^p[i];
  return s;
}
void factoryCalibration() {
  memset(&cal,0,sizeof(cal));cal.magic=CAL_MAGIC;
  for(uint8_t i=0;i<12;i++) {cal.at5[i]=i%2?2093:907;cal.at85[i]=i%2?907:2093;}
  cal.checksum=checksum(cal); // Nominal values are not marked calibrated.
}
bool calibrationReady() {uint16_t needed=(1u<<(controller.count*2))-1;return (cal.validMask&needed)==needed;}
uint16_t pulse(uint8_t channel,float command) {
  float f=(clamp(command,5,85)-5)/80;
  return uint16_t(lroundf(cal.at5[channel]+f*(int(cal.at85[channel])-int(cal.at5[channel]))));
}
void detachAll(const __FlashStringHelper *reason) {
  controller.disarm();
  for(uint8_t i=0;i<12;i++) {servos[i].detach();pinMode(i%2?LEFT_PIN[i/2]:RIGHT_PIN[i/2],OUTPUT);digitalWrite(i%2?LEFT_PIN[i/2]:RIGHT_PIN[i/2],LOW);}
  Serial.print(F("DISARMED "));Serial.println(reason);loud=false;
}
void armOutputs(uint32_t now) {
  if(controller.armed) {Serial.println(F("ALREADY_ARMED"));return;}
  if(digitalRead(STOP_NC)!=LOW) {Serial.println(F("ERR STOP_OPEN"));return;}
  if(digitalRead(ARM_BUTTON)!=LOW) {Serial.println(F("ERR HOLD_ARM_BUTTON"));return;}
  if(!calibrationReady()) {Serial.println(F("ERR CALIBRATE_ALL_CHANNELS"));return;}
  controller.reset(controller.count);
  for(uint8_t i=0;i<controller.count*2;i++) {
    servos[i].writeMicroseconds(pulse(i,i%2?REST_L:REST_R));
    servos[i].attach(i%2?LEFT_PIN[i/2]:RIGHT_PIN[i/2],500,2500);
  }
  controller.arm();lastHeartbeat=now;Serial.println(F("ARMED"));
}
bool integerToken(const char *p,long &v) {
  if(!p||!*p)return false;char *end=nullptr;v=strtol(p,&end,10);return *end=='\0';
}
void command(char *buf,uint32_t now) {
  char *save=nullptr;char *cmd=strtok_r(buf," \t",&save);if(!cmd)return;
  if(!strcmp(cmd,"PING")) {lastHeartbeat=now;Serial.println(F("PONG"));return;}
  if(!strcmp(cmd,"DISARM")) {detachAll(F("USER"));return;}
  if(!strcmp(cmd,"STATUS")) {
    Serial.print(F("ROBOTS "));Serial.print(controller.count);Serial.print(F(" ARMED "));Serial.print(controller.armed);
    Serial.print(F(" CAL_MASK "));Serial.println(cal.validMask,HEX);return;
  }
  if(!strcmp(cmd,"ARM")) {armOutputs(now);return;}
  if(!strcmp(cmd,"CAL")) {
    if(controller.armed) {Serial.println(F("ERR DISARM_FIRST"));return;}
    long ch,a,b;
    if(!integerToken(strtok_r(nullptr," \t",&save),ch)||!integerToken(strtok_r(nullptr," \t",&save),a)||!integerToken(strtok_r(nullptr," \t",&save),b)||strtok_r(nullptr," \t",&save)||ch<0||ch>=12||a<500||a>2500||b<500||b>2500||labs(a-b)<500||labs(a-b)>1600) {Serial.println(F("ERR CAL channel pulse_at_5 pulse_at_85"));return;}
    cal.at5[ch]=a;cal.at85[ch]=b;cal.validMask|=1u<<ch;cal.checksum=checksum(cal);EEPROM.put(0,cal);Serial.println(F("CAL_SAVED"));return;
  }
  if(!strcmp(cmd,"LAYOUT")) {
    long n;if(controller.armed||!integerToken(strtok_r(nullptr," \t",&save),n)||(n!=3&&n!=4&&n!=6)||strtok_r(nullptr," \t",&save)) {Serial.println(F("ERR LAYOUT_3_4_OR_6_WHILE_DISARMED"));return;}
    controller.reset(n);Serial.println(F("LAYOUT_SET"));return;
  }
  if(!strcmp(cmd,"THRESHOLD")) {
    long hi,lo;if(!integerToken(strtok_r(nullptr," \t",&save),hi)||!integerToken(strtok_r(nullptr," \t",&save),lo)||hi<20||hi>1000||lo<5||lo>=hi||strtok_r(nullptr," \t",&save)) {Serial.println(F("ERR THRESHOLD high low"));return;}
    shoutThreshold=hi;quietThreshold=lo;Serial.println(F("THRESHOLD_SET"));return;
  }
  if(!controller.armed) {Serial.println(F("ERR NOT_ARMED"));return;}
  if(!strcmp(cmd,"Q")) {
    long n;if(!integerToken(strtok_r(nullptr," \t",&save),n)||n<0||n>=controller.count||strtok_r(nullptr," \t",&save)) {Serial.println(F("ERR Q_INDEX"));return;}
    controller.question(n,now);
  } else if(!strcmp(cmd,"KEY")) {
    long n;if(!integerToken(strtok_r(nullptr," \t",&save),n)||(n!=2&&n!=3)||strtok_r(nullptr," \t",&save)) {Serial.println(F("ERR KEY_2_OR_3"));return;}
    controller.keyword(n,now);
  } else if(!strcmp(cmd,"SHOUT"))controller.shout(now);
  else if(!strcmp(cmd,"TREMBLE"))controller.tremble(now);
  else if(!strcmp(cmd,"QUIET"))controller.quiet(now);
  else if(!strcmp(cmd,"CLAP"))controller.clap(now);
  else {Serial.println(F("ERR UNKNOWN_COMMAND"));return;}
  lastHeartbeat=now;Serial.println(F("OK"));
}
void setup() {
  wdt_disable();Serial.begin(115200);pinMode(STOP_NC,INPUT_PULLUP);pinMode(ARM_BUTTON,INPUT_PULLUP);
  controller.reset(3);EEPROM.get(0,cal);
  if(cal.magic!=CAL_MAGIC||cal.checksum!=checksum(cal))factoryCalibration();
  detachAll(F("BOOT"));windowStarted=millis();wdt_enable(WDTO_1S);
  Serial.println(F("AUDIENCE_3 READY; calibration + held ARM button + ARM command required"));
}
void loop() {
  wdt_reset();uint32_t now=millis();
  bool stopOpen=digitalRead(STOP_NC)!=LOW;
  if(stopOpen&&!wasStopOpen)detachAll(F("STOP_OR_BROKEN_LOOP"));wasStopOpen=stopOpen;
  if(controller.armed&&uint32_t(now-lastHeartbeat)>HOST_TIMEOUT_MS)detachAll(F("HOST_TIMEOUT"));
  while(Serial.available()) {
    char ch=Serial.read();
    if(ch=='\r')continue;
    if(ch=='\n') {
      if(lineOverflow)Serial.println(F("ERR LINE_TOO_LONG"));
      else {line[lineLen]='\0';command(line,now);}
      lineLen=0;lineOverflow=false;
    } else if(lineLen<sizeof(line)-1&&!lineOverflow)line[lineLen++]=ch;
    else lineOverflow=true;
  }
  uint16_t a=analogRead(MIC_PIN);if(a<micMin)micMin=a;if(a>micMax)micMax=a;
  if(now-windowStarted>=20) {
    uint16_t amplitude=micMax-micMin;micMin=1023;micMax=0;windowStarted=now;
    if(controller.armed) {
      if(amplitude>=shoutThreshold) {
        lastLoud=now;if(!loud) {loud=true;loudStarted=now;controller.shout(now);}
        else if(now-loudStarted>=800)controller.tremble(now);
      } else if(loud&&amplitude<quietThreshold&&now-lastLoud>=180) {loud=false;controller.quiet(now);}
    }
  }
  if(controller.armed&&now-lastTick>=20) {
    lastTick=now;controller.tick(now);
    for(uint8_t i=0;i<controller.count;i++) {servos[2*i].writeMicroseconds(pulse(2*i,controller.robot[i].right));servos[2*i+1].writeMicroseconds(pulse(2*i+1,controller.robot[i].left));}
  }
}
