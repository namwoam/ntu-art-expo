#pragma once
#include <stdint.h>
#include <math.h>

// Brief §15: logical control 5..85 -> physical elevation -80..+80 deg.
// Right palm stays above the left along their shared clap arc.
namespace Audience {
constexpr uint8_t MAX_ROBOTS=6;
constexpr float REST_R=12.0f, REST_L=6.0f, OPEN_R=54.0f, OPEN_L=36.0f;
constexpr float CLOSE_R=45.95f, CLOSE_L=44.05f;
constexpr uint32_t frames(uint16_t n) { return (uint32_t(n)*1000u+15u)/30u; }
// RAISE timing. Total length and the fraction of travel reached at each
// breakpoint. Sized so the fastest segment stays well inside what an STS3215
// tracks under load (0.222 s/60 deg unloaded, ~0.34 loaded).
constexpr uint16_t RAISE_FRAMES=46;
constexpr float RAISE_F1=10.0f, RAISE_F2=37.0f, RAISE_F3=42.0f;
constexpr float RAISE_P1=0.10f, RAISE_P2=0.88f, RAISE_OVERSHOOT=1.5f;
inline float clamp(float v,float lo,float hi) { return v<lo?lo:(v>hi?hi:v); }
inline float lerp(float a,float b,float t) { return a+(b-a)*clamp(t,0,1); }
inline bool due(uint32_t now,uint32_t when) { return int32_t(now-when)>=0; }
inline float elevation(float control) { return 2.0f*control-90.0f; }
enum Phase:uint8_t { IDLE,WAIT_RAISE,ANTICIPATE,RAISE,HOLD,TREMBLE,WAIT_DROP,DROP,CLAP_PREP,CLAP,PARK };
struct Robot {
  Phase phase=IDLE;
  uint32_t began=0,when=0;
  float right=REST_R,left=REST_L,fromR=REST_R,fromL=REST_L,target=80;
  bool trembleAfterRaise=false;
};
class Controller {
 public:
  Robot robot[MAX_ROBOTS];
  uint8_t count=3,roundRobin=0,identity=0;
  bool armed=false;
  void reset(uint8_t n=3) {
    count=(n==3||n==4||n==6)?n:3;roundRobin=0;armed=false;
    for(uint8_t i=0;i<MAX_ROBOTS;i++) robot[i]=Robot{};
  }
  void disarm() { armed=false; }
  void arm() { armed=true; }
  void begin(Robot &r,Phase p,uint32_t now) {
    r.phase=p;r.began=now;r.fromR=r.right;r.fromL=r.left;
  }
  void raise(uint8_t i,uint32_t now,uint8_t delayFrames=0) {
    if(!armed||i>=count)return;
    Robot &r=robot[i];r.when=now+frames(delayFrames);r.phase=WAIT_RAISE;r.trembleAfterRaise=false;
    const float targets[6]={76,80,84,80,76,84};r.target=targets[(identity+i)%6];
  }
  void drop(uint8_t i,uint32_t now,uint8_t delayFrames=0) {
    if(!armed||i>=count)return;
    robot[i].when=now+frames(delayFrames);robot[i].phase=WAIT_DROP;
    robot[i].trembleAfterRaise=false;
  }
  void question(uint8_t i,uint32_t now) {
    if(!armed||i>=count)return;
    for(uint8_t k=0;k<count;k++)if(k!=i)drop(k,now);
    raise(i,now);
  }
  void keyword(uint8_t n,uint32_t now) {
    if(!armed)return;n=n==2?2:3;
    const uint8_t offsets[3]={0,7,13};
    for(uint8_t i=0;i<count;i++)drop(i,now);
    for(uint8_t k=0;k<n;k++)raise((roundRobin+k)%count,now,offsets[k]);
    roundRobin=(roundRobin+n)%count;
  }
  void shout(uint32_t now) {
    const uint8_t offsets[6]={0,3,5,8,11,13};
    for(uint8_t i=0;i<count;i++)raise(i,now,offsets[(identity+i)%6]);
  }
  void tremble(uint32_t now) {
    if(!armed)return;
    for(uint8_t i=0;i<count;i++) {
      Robot &r=robot[i];r.trembleAfterRaise=true;
      if(r.phase==HOLD)begin(r,TREMBLE,now);
      else if(r.phase==IDLE||r.phase==CLAP||r.phase==PARK) {raise(i,now,i);r.trembleAfterRaise=true;}
    }
  }
  void quiet(uint32_t now) {
    const uint8_t offsets[6]={10,13,16,18,12,15};
    for(uint8_t i=0;i<count;i++)drop(i,now,offsets[(identity+i)%6]);
  }
  void clap(uint32_t now) {
    if(!armed)return;
    // Offset the initial transition, not the physical relationship of the palms.
    for(uint8_t i=0;i<count;i++) {begin(robot[i],CLAP_PREP,now);robot[i].when=now+frames(i*2);}
  }
  float jitter(uint32_t t,uint8_t i,float amplitude) const {
    return amplitude*(.62f*sinf(t*.017f+i*1.73f)+.38f*sinf(t*.029f+i*.93f));
  }
  void tick(uint32_t now) {
    if(!armed)return;
    for(uint8_t i=0;i<count;i++) {
      Robot &r=robot[i];uint32_t t=now-r.began;
      switch(r.phase) {
      case IDLE:
        r.right=REST_R+.35f*sinf((now%2000u)*.00314159f+i);r.left=REST_L;break;
      case WAIT_RAISE:
        if(due(now,r.when))begin(r,ANTICIPATE,now);break;
      case ANTICIPATE:
        r.left=lerp(r.fromL,REST_L,float(t)/frames(12));
        r.right=lerp(r.fromR,clamp(r.fromR-2.5f,5,85),float(t)/frames(9));
        if(t>=frames(12))begin(r,RAISE,now);break;
      case RAISE: {
        // Breakpoints are fractions of travel, not absolute control units, so a
        // short raise does not become a fast one. The old 24-frame profile put
        // 86% of the travel into 37% of the time, commanding 0.154 s/60 deg in
        // its middle segment; no affordable servo tracks that. See
        // fabrication/sheet2_arm_mechanism.svg.
        float f=float(t)*30/1000;
        float span=r.target-r.fromR;
        float a=r.fromR+span*RAISE_P1,b=r.fromR+span*RAISE_P2;
        float over=clamp(r.target+RAISE_OVERSHOOT,5,85);
        if(f<=RAISE_F1)r.right=lerp(r.fromR,a,f/RAISE_F1);
        else if(f<=RAISE_F2)r.right=lerp(a,b,(f-RAISE_F1)/(RAISE_F2-RAISE_F1));
        else if(f<=RAISE_F3)r.right=lerp(b,over,(f-RAISE_F2)/(RAISE_F3-RAISE_F2));
        else r.right=lerp(over,r.target,(f-RAISE_F3)/(RAISE_FRAMES-RAISE_F3));
        r.left=REST_L;
        if(t>=frames(RAISE_FRAMES))begin(r,r.trembleAfterRaise?TREMBLE:HOLD,now);
        break; }
      case HOLD:
        r.right=r.target+jitter(t,i,.6f);r.left=REST_L;break;
      case TREMBLE:
        r.right=r.target+jitter(t,i,2.0f);r.left=REST_L;break;
      case WAIT_DROP:
        if(due(now,r.when))begin(r,DROP,now);break;
      case DROP: {
        float p=float(t)/frames(14);
        r.right=lerp(r.fromR,REST_R,p);r.left=lerp(r.fromL,REST_L,p);
        if(t>=frames(14))begin(r,IDLE,now);break; }
      case CLAP_PREP:
        if(due(now,r.when)) {
          float p=float(now-r.when)/frames(18);
          r.right=lerp(r.fromR,OPEN_R,p);r.left=lerp(r.fromL,OPEN_L,p);
          if(now-r.when>=frames(18))begin(r,CLAP,now);
        } break;
      case CLAP: {
        uint32_t cycle=t%frames(34);
        float p=cycle<frames(8)?float(cycle)/frames(8):1-float(cycle-frames(8))/frames(10);
        p=clamp(p,0,1);r.right=lerp(OPEN_R,CLOSE_R,p);r.left=lerp(OPEN_L,CLOSE_L,p);
        if(t>=frames(68))begin(r,PARK,now);break; }
      case PARK:
        r.right=lerp(r.fromR,REST_R,float(t)/frames(26));r.left=lerp(r.fromL,REST_L,float(t)/frames(26));
        if(t>=frames(26))begin(r,IDLE,now);break;
      }
      r.left=clamp(r.left,5,85);r.right=clamp(r.right,5,85);
      // Contact envelope invariant, including interruptions mid-clap.
      if(r.right-r.left<1.9f)r.left=clamp(r.right-1.9f,5,85);
    }
  }
};
}
