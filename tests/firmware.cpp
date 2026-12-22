#include "../hardware/firmware/RAM64/RAM64.ino"

std::string send(const std::string &s) {
    Serial.input=s+"\n";
    Serial.output.str("");
    loop();
    assert(driving==-1);
    return Serial.output.str();
}
int main() {
    setup();
    assert(DIDR0==0xff && DIDR2==0xff);
    for(int i=0;i<16;i++) assert(pins[i]==A0+i);
    assert(send("READ")=="ERR INIT\r\n");
    assert(send("INIT 61").find("ADC ")==0);
    for(auto bad:{"INIT 0","INIT 19","INIT 923","INIT -20","INIT 21 3","INIT 61x",
                  "INIT 20 17","INIT 61 -1","INIT 61 4x","INIT 61 ","INIT 61 4 4","INIT 61 256"}) {
        assert(send(bad)=="ERR STEP\r\n" && spacing==61 && cells==16 && active);
    }
    assert(send("WRITE 7 AB").find("ADC ")==0);
    assert(decode(measure(14))==11 && decode(measure(15))==10);
    for(auto bad:{"WRITE 7 00AA","WRITE 8 11","WRITE 0 0","WRITE 0 22ZZ","WRITE 0 ","WRITE 1 FF FF"}) {
        assert(send(bad).find("ERR")==0);
    }
    assert(send(std::string(55,'X')+"INIT")=="ERR LINE\r\n");
    assert(decode(measure(14))==11 && decode(measure(15))==10 && decode(measure(0))==0);
    level[2]=target(12);
    delay(30);
    assert(send("READ").find("ADC ")==0 && decode(measure(2))==12);
    level[3]=82; // midway between two codes
    assert(send("READ")=="ERR A3\r\n" && !active);
    stuck=9;
    assert(send("INIT 61")=="ERR A9\r\n" && !active);
    stuck=-1;
    assert(send("OFF")=="OK\r\n");
    for(double v:level) assert(v<4);
    stuck=4;
    level[4]=800;
    assert(send("INIT 61 4").find("ADC 61 ")==0 && cells==4);
    assert(send("WRITE 1 FF").find("ADC 61 ")==0);
    assert(send("WRITE 2 FF")=="ERR WRITE\r\n");
    assert(send("TAIL 00")=="ERR WRITE\r\n");
    delay(30);
    assert(send("READ").find("ADC 61 ")==0 && decode(measure(3))==15);
    assert(send("INIT 20 4").find("ADC 20 ")==0);
    assert(send("WRITE 0 FFFF").find("ADC 20 ")==0);
    assert(send("TAIL 0F").find("ADC 20 ")==0 && decode(measure(3))==31);
    for(auto bad:{"TAIL 10","TAIL FF","TAIL 0000","TAIL 0G","TAIL ","WRITE 2 00"}) {
        assert(send(bad)=="ERR WRITE\r\n" && decode(measure(3))==31);
    }
    assert(send("OFF")=="OK\r\n" && level[4]>700);
    stuck=-1;
    std::string line;
    while(std::getline(std::cin,line)) {
        // Exercise autonomous regeneration between requests.
        for (int n=0;n<4;n++){delay(25);loop();}
        std::cout<<send(line)<<std::flush;
    }
}
