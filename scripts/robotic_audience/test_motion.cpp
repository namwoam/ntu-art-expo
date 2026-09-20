#include "../../robotic_audience/arduino/robotic_audience/MotionCore.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
using namespace Audience;
// A raise now completes in ANTICIPATE(12) + RAISE_FRAMES frames after its stagger
// delay, so the windows below are sized from that rather than hard-coded.
static const uint32_t RAISE_DONE = frames(12 + RAISE_FRAMES);
void invariant(const Controller &c) {
  for(int i=0;i<c.count;i++) {auto &r=c.robot[i];assert(r.right>=5&&r.right<=85);assert(r.left>=5&&r.left<=85);assert(r.right-r.left>=1.899f);}
}
void run(Controller &c,uint32_t begin,uint32_t length) {for(uint32_t t=0;t<=length;t+=10){c.tick(begin+t);invariant(c);}}
// Defect 2: no segment of any commanded motion may outrun the servo. One control
// unit is 2 degrees; 0.45 s/60 deg is the budget, i.e. 66.67 control units/s.
void rateLimit(Controller &c,uint32_t begin,uint32_t length,const char *what) {
  const float BUDGET=66.67f;
  float prev[MAX_ROBOTS];for(int i=0;i<c.count;i++)prev[i]=c.robot[i].right;
  for(uint32_t t=10;t<=length;t+=10) {
    c.tick(begin+t);invariant(c);
    for(int i=0;i<c.count;i++) {
      float rate=std::fabs(c.robot[i].right-prev[i])/0.010f;
      if(rate>BUDGET+0.5f) {
        std::cerr<<"FAIL "<<what<<": robot "<<i<<" commanded "<<rate
                 <<" control units/s ("<<60.0f/(rate*2.0f)<<" s/60deg) at t="<<t<<"\n";
        assert(false);
      }
      prev[i]=c.robot[i].right;
    }
  }
}
int main() {
  Controller c;c.reset();assert(c.count==3);c.arm();c.shout(0);run(c,0,2400);
  for(int i=0;i<3;i++)assert(c.robot[i].phase==HOLD);
  for(int i=3;i<6;i++)assert(c.robot[i].phase==IDLE);
  c.reset(4);c.question(1,0);assert(c.robot[1].phase==IDLE);c.arm();
  c.question(1,0);run(c,0,RAISE_DONE+200);assert(c.robot[1].phase==HOLD);for(int i:{0,2,3})assert(c.robot[i].phase==IDLE);
  c.reset();c.arm();c.keyword(3,0);assert(c.robot[0].when==0&&c.robot[1].when==frames(7)&&c.robot[2].when==frames(13));run(c,0,2600);assert(c.robot[3].phase==IDLE);
  // The raise is the fastest thing the mechanism does; check it explicitly.
  c.reset();c.arm();c.shout(0);rateLimit(c,0,2600,"shout raise");
  for(int i=0;i<3;i++)assert(c.robot[i].phase==HOLD);
  c.reset(4);c.arm();c.shout(0);assert(c.robot[3].when==frames(8));run(c,0,2400);c.tremble(2400);run(c,2400,6000);
  for(int i=0;i<4;i++)assert(c.robot[i].phase==TREMBLE);
  c.quiet(8400);for(int i=0;i<4;i++)assert(c.robot[i].when>=8400+frames(10)&&c.robot[i].when<=8400+frames(18));run(c,8400,2000);
  c.clap(11000);bool contact=false;for(uint32_t t=11000;t<16000;t++){c.tick(t);invariant(c);if(fabs(c.robot[0].right-CLOSE_R)<.001&&fabs(c.robot[0].left-CLOSE_L)<.001)contact=true;}assert(contact);assert(c.robot[0].phase==IDLE);
  // An interruption at any point of a clap must preserve ordering and limits.
  for(uint32_t at=0;at<3500;at+=25) {c.reset();c.arm();c.clap(0);run(c,0,at);c.shout(at);run(c,at,2400);c.quiet(at+2400);run(c,at+2400,1500);}
  // One board per robot: identity selects this robot's target and stagger offset.
  for(uint8_t id=0;id<3;id++) {
    c.reset();c.count=1;c.identity=id;c.arm();c.shout(0);
    const float expect[3]={76,80,84};assert(fabs(c.robot[0].target-expect[id])<.001f);
    rateLimit(c,0,2600,"single-board raise");assert(c.robot[0].phase==HOLD);
  }
  // Scheduler must survive millis() wrap-around.
  c.reset(6);c.arm();uint32_t start=std::numeric_limits<uint32_t>::max()-500;c.shout(start);run(c,start,2600);for(auto &r:c.robot)assert(r.phase==HOLD);
  c.disarm();float before=c.robot[0].right;c.tick(start+4000);assert(c.robot[0].right==before);
  std::cout<<"PASS: Q&A, keyword offsets, group stagger, raise rate limit, tremble bounds, quiet delay, physical clap contact, 140 interruption points, per-board identity, millis wrap, disarm\n";
}
