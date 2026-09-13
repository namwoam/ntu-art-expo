#include "../../robotic_audience/arduino/robotic_audience/MotionCore.h"
#include <cassert>
#include <iostream>
#include <limits>
using namespace Audience;
void invariant(const Controller &c) {
  for(int i=0;i<c.count;i++) {auto &r=c.robot[i];assert(r.right>=5&&r.right<=85);assert(r.left>=5&&r.left<=85);assert(r.right-r.left>=1.899f);}
}
void run(Controller &c,uint32_t begin,uint32_t length) {for(uint32_t t=0;t<=length;t+=10){c.tick(begin+t);invariant(c);}}
int main() {
  Controller c;c.reset();assert(c.count==3);c.arm();c.shout(0);run(c,0,2000);
  for(int i=0;i<3;i++)assert(c.robot[i].phase==HOLD);
  for(int i=3;i<6;i++)assert(c.robot[i].phase==IDLE);
  c.reset(4);c.question(1,0);assert(c.robot[1].phase==IDLE);c.arm();
  c.question(1,0);run(c,0,1700);assert(c.robot[1].phase==HOLD);for(int i:{0,2,3})assert(c.robot[i].phase==IDLE);
  c.reset();c.arm();c.keyword(3,0);assert(c.robot[0].when==0&&c.robot[1].when==frames(7)&&c.robot[2].when==frames(13));run(c,0,2000);assert(c.robot[3].phase==IDLE);
  c.reset(4);c.arm();c.shout(0);assert(c.robot[3].when==frames(8));run(c,0,2000);c.tremble(2000);run(c,2000,6000);
  for(int i=0;i<4;i++)assert(c.robot[i].phase==TREMBLE);
  c.quiet(8000);for(int i=0;i<4;i++)assert(c.robot[i].when>=8000+frames(10)&&c.robot[i].when<=8000+frames(18));run(c,8000,2000);
  c.clap(10000);bool contact=false;for(uint32_t t=10000;t<15000;t++){c.tick(t);invariant(c);if(fabs(c.robot[0].right-CLOSE_R)<.001&&fabs(c.robot[0].left-CLOSE_L)<.001)contact=true;}assert(contact);assert(c.robot[0].phase==IDLE);
  // An interruption at any point of a clap must preserve ordering and limits.
  for(uint32_t at=0;at<3500;at+=25) {c.reset();c.arm();c.clap(0);run(c,0,at);c.shout(at);run(c,at,2200);c.quiet(at+2200);run(c,at+2200,1500);}
  // Scheduler must survive millis() wrap-around.
  c.reset(6);c.arm();uint32_t start=std::numeric_limits<uint32_t>::max()-500;c.shout(start);run(c,start,2400);for(auto &r:c.robot)assert(r.phase==HOLD);
  c.disarm();float before=c.robot[0].right;c.tick(start+4000);assert(c.robot[0].right==before);
  std::cout<<"PASS: Q&A, keyword offsets, group stagger, tremble bounds, quiet delay, physical clap contact, 140 interruption points, millis wrap, disarm\n";
}
