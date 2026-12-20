// Junction Guard 4.1 / RURAL CONNECT: controlled tabletop prototype ONLY.
// PCF8575 input P0..P9 active LOW; three independent MAX7219,
// 3.3V I2C and 5V HCT output level translation per hardware/README.md.
// No external Arduino libraries beyond Wire; verify board and wiring.
#include <Arduino.h>
#include <Wire.h>
#include <math.h>
const uint8_t PCF=0x20, DIN=23, CLK=18, CS[3]={25,26,27};
const char* SIDES[3]={"W","E","S"};
const float SPACING[3]={.15f,.15f,.15f}; // actual measured tabletop metres REQUIRED
const float REMAINING[3]={.30f,.30f,.30f}; // placeholder downstream-to-zone distance
const float OCCUPANCY=.30f; // illustrative tabletop zone + vehicle length
const uint32_t PAIR_TIMEOUT=3000, DEBOUNCE=18, LINK_TIMEOUT=2000;
uint16_t lastRaw=0, stable=0;
uint32_t changed[10]={}, firstAt[3]={}, lastBeat=0, lastCmd=0;
int first[3]={-1,-1,-1};
char direction[4]="DDD", remote[4]="333", local[4]="000", shown[4]="333";
bool latchFault=false, i2cFault=false, haveCommand=false, haveInput=false;
struct Estimate{bool valid;uint32_t at;float speed;};
Estimate est[3]={};
String linebuf="";
void writeRegister(uint8_t side,uint8_t reg,uint8_t val){
  digitalWrite(CS[side],LOW);
  shiftOut(DIN,CLK,MSBFIRST,reg);shiftOut(DIN,CLK,MSBFIRST,val);
  digitalWrite(CS[side],HIGH);
}
const uint8_t patterns[4][8]={
 {0,0,0,0,0,0,0,0}, // idle: blank, never clearance
 {0x18,0x24,0x42,0x5A,0x5A,0x42,0x18,0x00}, // caution
 {0x18,0x18,0x18,0x18,0x18,0,0x18,0}, // warning !
 {0x42,0x24,0x18,0x18,0x24,0x42,0,0} // fault X
};
void draw(uint8_t side,char level){
  int n=level-'0';
  for(uint8_t j=0;j<8;j++)writeRegister(side,j+1,patterns[n][j]);
}
bool releaseInputs(){
  Wire.beginTransmission(PCF);Wire.write(0xFF);Wire.write(0xFF);
  return Wire.endTransmission()==0;
}
bool readInputs(uint16_t &bits){
  if(Wire.requestFrom((uint8_t)PCF,(uint8_t)2)!=2)return false;
  int lo=Wire.read(),hi=Wire.read();
  if(lo<0||hi<0)return false;
  bits=(~(uint16_t(lo)|(uint16_t(hi)<<8)))&0x3FF;return true;
}
void setup(){
  Serial.begin(115200);
  pinMode(DIN,OUTPUT);pinMode(CLK,OUTPUT);
  for(int k=0;k<3;k++){pinMode(CS[k],OUTPUT);digitalWrite(CS[k],HIGH);}
  for(int k=0;k<3;k++){writeRegister(k,0x0C,0);writeRegister(k,0x09,0);writeRegister(k,0x0B,7);writeRegister(k,0x0A,2);writeRegister(k,0x0F,0);draw(k,'3');writeRegister(k,0x0C,1);}
  Wire.begin(21,22,100000);i2cFault=!releaseInputs();
}
void rising(int i,uint32_t now){
  if(i>=6)return;
  int lane=i/2, part=i%2;
  if(first[lane]<0){first[lane]=part;firstAt[lane]=now;return;}
  uint32_t dt=now-firstAt[lane];
  if(part==first[lane]||dt<35||dt>PAIR_TIMEOUT){latchFault=true;first[lane]=-1;return;}
  bool incoming=first[lane]==0;first[lane]=-1;
  float v=SPACING[lane]/(dt*.001f);
  direction[lane]=incoming?'I':'O';
  if(incoming){
    if(est[lane].valid)latchFault=true; // ambiguous multiple tracks on a single pair
    est[lane]={true,now,v};
    Serial.printf("{\"type\":\"vehicle\",\"direction\":\"IN\",\"approach\":\"%s\",\"speed\":%.4f,\"distance\":%.4f}\n",SIDES[lane],v,REMAINING[lane]);
  }
}
void localAssessment(uint32_t now){
  float entry[3]={},exitAt[3]={};
  for(int k=0;k<3;k++){
    local[k]='0';
    if(first[k]>=0 && now-firstAt[k]>PAIR_TIMEOUT){first[k]=-1;latchFault=true;}
    if(first[k]>=0)local[k]='1';
    if(est[k].valid){
      float age=(now-est[k].at)*.001f;
      entry[k]=REMAINING[k]/est[k].speed-age;
      exitAt[k]=(REMAINING[k]+OCCUPANCY)/est[k].speed-age;
      // Estimates expire, not evidence of clearance. Continue caution briefly.
      if(exitAt[k]<-1.0f){est[k].valid=false;}
      else local[k]='1';
    }
  }
  for(int k=0;k<3;k++)for(int j=k+1;j<3;j++)
    if(est[k].valid&&est[j].valid && fmaxf(0,fmaxf(entry[k]-.5f,entry[j]-.5f))<=fminf(exitAt[k]+.5f,exitAt[j]+.5f)){local[k]='2';local[j]='2';}
  bool boundary=(stable&0x3C0)!=0;
  if(boundary)for(int k=0;k<3;k++)local[k]='2';
}
void loop(){
  uint32_t now=millis();
  uint16_t raw=0;
  if(!readInputs(raw)){i2cFault=true;latchFault=true;}
  else{
    i2cFault=false;
    if(!haveInput){lastRaw=raw;stable=raw;haveInput=true; if(raw)latchFault=true;}
    for(int i=0;i<10;i++){
      uint16_t bit=1<<i;
      if((lastRaw&bit)!=(raw&bit))changed[i]=now;
      if((stable&bit)!=(raw&bit)&&now-changed[i]>=DEBOUNCE){
        stable=(stable&~bit)|(raw&bit);if(raw&bit)rising(i,now);
      }
    }
    lastRaw=raw;
  }
  while(Serial.available()){
    char c=Serial.read();
    if(c=='\n'){
      linebuf.trim();
      if(linebuf.length()==7&&linebuf.startsWith("CMD ")&&linebuf[4]>='0'&&linebuf[4]<='3'&&linebuf[5]>='0'&&linebuf[5]<='3'&&linebuf[6]>='0'&&linebuf[6]<='3'){
        for(int i=0;i<3;i++)remote[i]=linebuf[4+i];lastCmd=now;haveCommand=true;
      }
      linebuf="";
    }else if(linebuf.length()<32)linebuf+=c;else linebuf="";
  }
  localAssessment(now);
  bool fault=latchFault||i2cFault||!haveInput;
  bool linkFault=!haveCommand||now-lastCmd>LINK_TIMEOUT;
  for(int k=0;k<3;k++){
    char cmd=local[k]>remote[k]?local[k]:remote[k];
    // WARN overrides FAULT icon when a hazard is detected; serial fault flag remains visible.
    if(local[k]=='2'||(!linkFault&&remote[k]=='2'))cmd='2';
    else if(fault||linkFault)cmd='3';
    if(shown[k]!=cmd){shown[k]=cmd;draw(k,cmd);}
  }
  if(now-lastBeat>=500){
    lastBeat=now;
    Serial.printf("{\"type\":\"heartbeat\",\"protocol\":2,\"occupied\":%s,\"fault\":%s,\"sensors\":%u,\"displays\":\"%s\",\"directions\":\"%s\"}\n",(stable&0x3C0)?"true":"false",fault?"true":"false",(unsigned)stable,shown,direction);
  }
  delay(2);
}
