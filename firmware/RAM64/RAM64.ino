#include <Wire.h>
#include <stdlib.h>
#include <string.h>
const uint8_t DAC_ADDR=0x60, MUX_EN=6, WR_EN=7;
const uint8_t A[4]={2,3,4,5};
const float ADC_LOW=51.2f, ADC_HIGH=972.8f;
const uint32_t REFRESH_GAP_MS=500;
uint32_t lastRefresh=0;
char line[64]; uint8_t len=0;
void safeOff(){digitalWrite(MUX_EN,LOW);digitalWrite(WR_EN,LOW);}
void address(uint8_t i){safeOff();for(uint8_t k=0;k<4;k++)digitalWrite(A[k],(i>>k)&1);}
void failDAC(){safeOff();Serial.println(F("ERROR: DAC I2C; halted"));while(true)delay(1000);}
void dacWrite(uint8_t v){
  // MCP4726 write volatile DAC and configuration, VDD ref, gain 1, normal mode.
  uint16_t code=(uint16_t)(4096.0f*(0.25f+0.30f*v)/5.0f+0.5f);
  Wire.beginTransmission(DAC_ADDR);Wire.write((uint8_t)0x40);Wire.write((uint8_t)(code>>4));Wire.write((uint8_t)((code&15)<<4));if(Wire.endTransmission()!=0)failDAC();
  delayMicroseconds(20);
}
void writeCell(uint8_t i,uint8_t v){address(i);dacWrite(v);digitalWrite(WR_EN,HIGH);digitalWrite(MUX_EN,HIGH);delay(10);safeOff();}
uint8_t readCell(uint8_t i){address(i);digitalWrite(MUX_EN,HIGH);delayMicroseconds(400);analogRead(A0);long total=0;for(int k=0;k<4;k++)total+=analogRead(A0);safeOff();float d=(total/4.0f-ADC_LOW)*15.0f/(ADC_HIGH-ADC_LOW);int v=(int)(d+0.5f);return constrain(v,0,15);}
void refresh(){for(uint8_t i=0;i<16;i++){uint8_t d=readCell(i);writeCell(i,d);}lastRefresh=millis();}
void initRAM(){for(uint8_t i=0;i<16;i++)writeCell(i,0);lastRefresh=millis();}
void setup(){
  digitalWrite(MUX_EN,LOW);digitalWrite(WR_EN,LOW);pinMode(MUX_EN,OUTPUT);pinMode(WR_EN,OUTPUT);for(uint8_t k=0;k<4;k++){digitalWrite(A[k],LOW);pinMode(A[k],OUTPUT);}safeOff();Serial.begin(115200);Wire.begin();analogReference(DEFAULT);initRAM();Serial.println(F("RAM64 ready"));
}
void cmd(char* s){
  char* op=strtok(s," ");if(!op)return;char* x=strtok(NULL," ");char* y=strtok(NULL," ");char* end;long i=-1,v=-1;
  if(x){i=strtol(x,&end,0);if(*end){Serial.println(F("ERROR number"));return;}}
  if(y){v=strtol(y,&end,0);if(*end){Serial.println(F("ERROR number"));return;}}
  if(!strcmp(op,"w")&&i>=0&&i<16&&v>=0&&v<16){writeCell(i,v);Serial.println(F("OK"));}
  else if(!strcmp(op,"r")&&i>=0&&i<16)Serial.println(readCell(i));
  else if(!strcmp(op,"b")&&i>=0&&i<64&&v>=0&&v<2){uint8_t d=readCell(i/4);d=(d&~(1<<(i%4)))|(v<<(i%4));writeCell(i/4,d);Serial.println(F("OK"));}
  else if(!strcmp(op,"g")&&i>=0&&i<64)Serial.println((readCell(i/4)>>(i%4))&1);
  else if(!strcmp(op,"dump")){for(int k=15;k>=0;k--)Serial.print(readCell(k),HEX);Serial.println();}
  else if(!strcmp(op,"refresh")){refresh();Serial.println(F("OK"));}
  else if(!strcmp(op,"init")){initRAM();Serial.println(F("OK"));}
  else Serial.println(F("ERROR command/range"));
}
void loop(){
  if(millis()-lastRefresh>=REFRESH_GAP_MS)refresh();
  while(Serial.available()){char c=Serial.read();if(c=='\r')continue;if(c=='\n'){line[len]=0;cmd(line);len=0;break;}if(len<sizeof(line)-1)line[len++]=c;else{len=0;Serial.println(F("ERROR line too long"));}}
}
