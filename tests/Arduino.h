#pragma once
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>
#define __AVR_ATmega2560__ 1
#define F_CPU 16000000UL
#define F(x) x
enum { A0=54,A1,A2,A3,A4,A5,A6,A7,A8,A9,A10,A11,A12,A13,A14,A15 };
enum { LOW=0,HIGH=1,INPUT=0,OUTPUT=1,DEFAULT=1 };
uint8_t DIDR0, DIDR2;

struct Port {
    std::string input;
    std::ostringstream output;
    void begin(int rate) { assert(rate==115200); }
    int available() { return !input.empty(); }
    char read() { char c=input.front(); input.erase(0,1); return c; }
    template<typename T> void print(T x) { output<<x; }
    template<typename T> void println(T x) { print(x); println(); }
    void println() { output<<"\r\n"; }
} Serial;

// Circuit approximation in ADC counts. The host sketch has no access to
// code/data except serial commands, pin drive and ADC measurements.
double level[16];
double tauUs[16];
unsigned pinModeUs=4;
uint32_t now;
int driving=-1, rail=0, stuck=-1;
void delayMicroseconds(unsigned us) {
    now+=us;
    for(int i=0;i<16;i++) {
        if(driving==i) {
            level[i]=rail+(level[i]-rail)*std::exp(-double(us)/tauUs[i]);
        } else {
            level[i]=std::max(0.0,level[i]-us*0.00006);
        }
    }
}
void delay(unsigned ms){delayMicroseconds(ms*1000);}
uint32_t millis(){return now/1000;}
void pinMode(int pin,int mode){
    assert(pin>=A0&&pin<=A15);
    if(mode==OUTPUT){
        assert(driving==-1);
        driving=pin-A0;
    } else {
        assert(driving==-1||driving==pin-A0);
        if (driving!=-1) delayMicroseconds(pinModeUs);
        driving=-1;
    }
}
void digitalWrite(int pin,int value){
    assert(driving==-1&&pin>=A0&&pin<=A15);
    rail=value?1024:0;
}
void analogReference(int mode){assert(mode==DEFAULT);}
int (*adcFilter)(int pin, int raw)=nullptr;
int analogRead(int pin){
    assert(driving==-1&&pin>=A0&&pin<=A15);
    delayMicroseconds(105);
    int raw=pin-A0==stuck?0:std::min(1023,int(level[pin-A0]));
    return adcFilter?adcFilter(pin,raw):raw;
}
