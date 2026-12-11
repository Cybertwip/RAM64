#!/usr/bin/env python3
"""Generate self-contained KiCad 8 schematic and matching pin-level net table."""
from pathlib import Path
import uuid, csv, json
P=Path(__file__).parent
uid=lambda:str(uuid.uuid4())
def q(s):return json.dumps(str(s),ensure_ascii=False)
def fx(size=1.27,extra=''):return f'(effects (font (size {size} {size})) {extra})'
def pt(x,y):return f'{x:.4f} {y:.4f}'
root=uid(); definitions={}; instances=[]; draw=[]; nets=[]
# Pin record: number, name, electrical type, x, y (symbol axes), rotation, length.
def block(name,left,right,ref='U',width=10.16,foot=''):
    h=max(len(left),len(right))*2.54/2+2.54
    pins=[]
    for side,items in [(-1,left),(1,right)]:
        for i,(n,label,kind) in enumerate(items):pins.append((str(n),label,kind,side*(width+5.08),(len(items)-1)*1.27-i*2.54,0 if side<0 else 180,5.08))
    graphics=f'(rectangle (start {-width} {h}) (end {width} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))'
    definitions[name]=(ref,foot,pins,graphics,h,False)
def passive(name,ref,foot,cap):
    pins=[('1','~','passive',0,5.08,270,3.81 if cap else 2.54),('2','~','passive',0,-5.08,90,3.81 if cap else 2.54)]
    if cap:g=' '.join(f'(polyline (pts (xy -2.54 {y}) (xy 2.54 {y})) (stroke (width 0.4) (type default)) (fill (type none)))' for y in (1.27,-1.27))
    else:g='(rectangle (start -1.27 2.54) (end 1.27 -2.54) (stroke (width 0.254) (type default)) (fill (type none)))'
    definitions[name]=(ref,foot,pins,g,3,True)
passive('C','C','Capacitor_THT:C_Rect_L7.2mm_W4.5mm_P5.00mm',True);passive('R','R','Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal',False)
block('Arduino_IO',[(i+1,n,'passive') for i,n in enumerate(['5V','GND','D2','D3','D4','D5','D6','D7','A0','A4/SDA','A5/SCL'])],[],ref='J',width=12.7,foot='Connector_PinHeader_2.54mm:PinHeader_1x11_P2.54mm_Vertical')
block('MCP4726',[(3,'VDD','power_in'),(2,'VSS','power_in'),(6,'VREF','input'),(4,'SDA','bidirectional'),(5,'SCL','input')],[(1,'VOUT','output')],foot='Package_TO_SOT_SMD:SOT-23-6')
block('TMUX1101',[(5,'VDD','power_in'),(3,'GND','power_in'),(4,'SEL','input'),(2,'S','passive')],[(1,'D','passive')],foot='Package_TO_SOT_SMD:SOT-23-5')
left=[(1,'VDD','power_in'),(12,'GND','power_in'),(27,'VSS','power_in'),(17,'A0','input'),(16,'A1','input'),(15,'A2','input'),(14,'A3','input'),(18,'EN','input'),(28,'D','passive'),(2,'NC','no_connect'),(3,'NC','no_connect'),(13,'NC','no_connect')]
right=[(18+i if i<=8 else 20-i,f'S{i}','passive') for i in range(1,17)]
block('ADG706',left,right,width=12.7,foot='Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm')
block('MCP6002',[(8,'VDD','power_in'),(4,'VSS','power_in'),(3,'INA+','input'),(2,'INA-','input'),(5,'INB+','input'),(6,'INB-','input')],[(1,'OUTA','output'),(7,'OUTB','output')],foot='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
# Supply flag outputs for externally supplied power; not physical components.
block('SupplyFlag',[],[(1,'PWR','power_out')],ref='#FLG',width=5.08)
def wire(x,y,x2,y2):draw.append(f'(wire (pts (xy {pt(x,y)}) (xy {pt(x2,y2)})) (stroke (width 0) (type default)) (uuid {uid()}))')
def label(n,x,y):draw.append(f'(label {q(n)} (at {pt(x,y)} 0) {fx(1.0,"(justify left bottom)")} (uuid {uid()}))')
def note(s,x,y,size=1.8):draw.append(f'(text {q(s)} (at {pt(x,y)} 0) {fx(size,"(justify left)")} (uuid {uid()}))')
def add(name,ref,val,x,y,connect,foot=None):
    defaultref,df,pins,g,h,ps=definitions[name];iid=uid();fp=df if foot is None else foot
    if ps:rx,ry=x+3.81,y-1.27;vx,vy=x+3.81,y+1.27;just='(justify left)'
    else:rx,ry=x,y-h-3.81;vx,vy=x,y-h-1.27;just=''
    prop=f'(property "Reference" {q(ref)} (at {pt(rx,ry)} 0) {fx(1.27,just)}) (property "Value" {q(val)} (at {pt(vx,vy)} 0) {fx(1.27,just)}) (property "Footprint" {q(fp)} (at {pt(x,y)} 0) {fx(1.27,"(hide yes)")}) (property "Datasheet" "" (at {pt(x,y)} 0) {fx(1.27,"(hide yes)")})'
    # Passive components have physical footprints; supply flags are virtual.
    flag=name=='SupplyFlag';pinids=' '.join(f'(pin {q(n)} (uuid {uid()}))' for n,*_ in pins)
    instances.append(f'(symbol (lib_id "RAM64:{name}") (at {pt(x,y)} 0) (unit 1) (in_bom {"no" if flag else "yes"}) (on_board {"no" if flag else "yes"}) (dnp no) (uuid {iid}) {prop} {pinids} (instances (project "RAM64" (path "/{root}" (reference {q(ref)}) (unit 1)))))')
    assert set(connect)=={int(p[0]) for p in pins},(name,connect,pins)
    for n,pn,k,px,py,a,l in pins:
        net=connect[int(n)];xx=x+px;yy=y-py;nets.append([ref,val,n,pn,net or 'NC'])
        if net is None:draw.append(f'(no_connect (at {pt(xx,yy)}) (uuid {uid()}))');continue
        if a==0:x2,y2=xx-10.16,yy
        elif a==180:x2,y2=xx+5.08,yy
        elif a==270:x2,y2=xx,yy-3.81
        else:x2,y2=xx,yy+3.81
        wire(xx,yy,x2,y2);label(net,x2,y2)
# All coordinates on the 1.27 mm grid. Labels connect repeated nets on this single sheet.
note('01 / CONTROL Y GENERACION ANALOGICA',12.7,19.05,2.2)
add('Arduino_IO','J1','Arduino UNO - arnes 11 pines',55.88,55.88,dict(enumerate(['+5V','GND','ADDR0','ADDR1','ADDR2','ADDR3','MUX_EN','WR_EN','ADC_BUF','SDA','SCL'],1)))
add('MCP4726','U1','MCP4726 (12 bit)',134.62,43.18,{3:'+5V',2:'GND',6:'+5V',4:'SDA',5:'SCL',1:'DAC_OUT'})
add('R','R1','1k',172.72,43.18,{1:'DAC_DRIVE',2:'DAC_LIMIT'})
add('TMUX1101','U2','TMUX1101',233.68,43.18,{5:'+5V',3:'GND',4:'WR_EN',2:'DAC_LIMIT',1:'ANA_BUS'})
add('MCP6002','U4','MCP6002 dual follower',320.04,43.18,{8:'+5V',4:'GND',3:'ANA_BUS',2:'ADC_BUF',1:'ADC_BUF',5:'DAC_OUT',6:'DAC_DRIVE',7:'DAC_DRIVE'})
note('02 / SELECCION DE CELDAS',12.7,95.25,2.2)
con={1:'+5V',12:'GND',27:'GND',17:'ADDR0',16:'ADDR1',15:'ADDR2',14:'ADDR3',18:'MUX_EN',28:'ANA_BUS',2:None,3:None,13:None}
con.update({n:f'CELL{i:02}' for i,(n,_,_) in enumerate(right)})
add('ADG706','U3','ADG706 16:1',76.2,134.62,con)
note('03 / BANCO DE 64 BITS (C1-C16, 4 bits/celda)',139.7,95.25,2.2)
for i in range(16):
    row,col=divmod(i,8);add('C',f'C{i+1}','1uF film 25V',144.78+col*31.75,115.57+row*33.02,{1:f'CELL{i:02}',2:'GND'})
note('04 / POLARIZACION Y ALIMENTACION',12.7,190.5,2.2)
for i,(a,b,v) in enumerate([('MUX_EN','GND','100k'),('WR_EN','GND','100k'),('+5V','SDA','4.7k'),('+5V','SCL','4.7k')],2):add('R',f'R{i}',v,25.4+(i-2)*35.56,215.9,{1:a,2:b})
for i in range(5):add('C',f'C{i+17}','100nF' if i<4 else '10uF',177.8+i*30.48,215.9,{1:'+5V',2:'GND'},foot='Capacitor_SMD:C_0805_2012Metric' if i<4 else 'Capacitor_SMD:C_1206_3216Metric')
add('SupplyFlag','#FLG01','PWR_FLAG',347.98,198.12,{1:'+5V'});add('SupplyFlag','#FLG02','PWR_FLAG',347.98,222.25,{1:'GND'})
note('C17-U1 / C18-U2 / C19-U3 / C20-U4: colocar cerca de VDD; C21 desacoplo general.',12.7,240.03,1.27)
note('Secuencia: EN=0, fijar ADDR, escribir DAC, WR=1, EN=1, esperar 10ms, EN=0, WR=0.',12.7,245.11,1.27)
note('Lectura: WR=0, EN=0, fijar ADDR, EN=1, esperar 0.4ms, leer ADC_BUF, EN=0.',12.7,250.19,1.27)
note('5 V unicamente. Celdas 0.25...4.75 V. No conectar 18 V al Arduino o a los switches.',12.7,255.27,1.27)
note('Prototipo: caracterizar fugas, calibrar ADC/DAC, verificar ERC y footprints antes de fabricar.',12.7,260.35,1.27)
def library_def(name,full=True):
    ref,foot,pins,g,h,ps=definitions[name];ident='RAM64:'+name if full else name
    props=f'(property "Reference" {q(ref)} (at 0 {h+3.81} 0) {fx()}) (property "Value" {q(name)} (at 0 {h+1.27} 0) {fx()}) (property "Footprint" {q(foot)} (at 0 0 0) {fx(1.27,"(hide yes)")}) (property "Datasheet" "" (at 0 0 0) {fx(1.27,"(hide yes)")})'
    pspec=' '.join(f'(pin {k} line (at {pt(x,y)} {a}) (length {l}) (name {q(nm)} {fx(1.0)}) (number {q(n)} {fx(1.0)}))' for n,nm,k,x,y,a,l in pins)
    return f'(symbol {q(ident)} (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom {"no" if name=="SupplyFlag" else "yes"}) (on_board {"no" if name=="SupplyFlag" else "yes"}) {props} (symbol {q(name+"_0_1")} {g}) (symbol {q(name+"_1_1")} {pspec}))'
header=f'(kicad_sch (version 20231120) (generator "eeschema") (uuid {root}) (paper "A3") (title_block (title "RAM64 - Charge-domain memory") (rev "0.1 prototype") (company "RAM64 research") (comment 1 "64 bits / 16 storage capacitors / 5 V"))'
(P/'RAM64.kicad_sch').write_text(header+'\n(lib_symbols\n'+'\n'.join(library_def(n) for n in definitions)+')\n'+'\n'.join(draw+instances)+f'\n(sheet_instances (path "/" (page "1")))\n)\n')
(P/'RAM64.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+'\n'.join(library_def(n,False) for n in definitions)+'\n)\n')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "RAM64") (type "KiCad") (uri "${KIPRJMOD}/RAM64.kicad_sym") (options "") (descr "RAM64 prototype symbols")))\n')
with (P/'connections.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['reference','value','pin','pin_name','net']);w.writerows(nets)
assert len([n for n in nets if n[0]=='U3'])==28
assert all(sum(row[-1]==f'CELL{i:02}' for row in nets)==2 for i in range(16))
print('Generated',len(instances),'symbols;',len(nets),'pin connections')
