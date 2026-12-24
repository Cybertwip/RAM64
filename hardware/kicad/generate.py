#!/usr/bin/env python3
"""Generate self-contained KiCad 8 schematic and matching pin-level net table."""
from pathlib import Path
import uuid, csv, json
P=Path(__file__).parent
# Stable identifiers across regenerations.
import itertools
sequence = itertools.count()
uid=lambda:str(uuid.uuid5(uuid.NAMESPACE_URL, "ram64/mega/" + str(next(sequence))))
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
passive('C','C','Capacitor_THT:C_Rect_L7.2mm_W4.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2',True);passive('R','R','Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal',False)
block('Analog',[],[(i+1,f'A{i}','passive') for i in range(16)],ref='J',
      foot='Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical')
block('Return',[],[(1,'GND','passive')],ref='J',
      foot='Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical')
def wire(x,y,x2,y2):draw.append(f'(wire (pts (xy {pt(x,y)}) (xy {pt(x2,y2)})) (stroke (width 0) (type default)) (uuid {uid()}))')
def label(n,x,y):draw.append(f'(label {q(n)} (at {pt(x,y)} 0) {fx(1.0,"(justify left bottom)")} (uuid {uid()}))')
def note(s,x,y,size=1.8):draw.append(f'(text {q(s)} (at {pt(x,y)} 0) {fx(size,"(justify left)")} (uuid {uid()}))')
def add(name,ref,val,x,y,connect,foot=None):
    defaultref,df,pins,g,h,ps=definitions[name];iid=uid();fp=df if foot is None else foot
    if ps:rx,ry=x+3.81,y-1.27;vx,vy=x+3.81,y+1.27;just='(justify left)'
    else:rx,ry=x,y-h-3.81;vx,vy=x,y-h-1.27;just=''
    prop=f'(property "Reference" {q(ref)} (at {pt(rx,ry)} 0) {fx(1.27,just)}) (property "Value" {q(val)} (at {pt(vx,vy)} 0) {fx(1.27,just)}) (property "Footprint" {q(fp)} (at {pt(x,y)} 0) {fx(1.27,"(hide yes)")}) (property "Datasheet" "" (at {pt(x,y)} 0) {fx(1.27,"(hide yes)")})'
    pinids=' '.join(f'(pin {q(n)} (uuid {uid()}))' for n,*_ in pins)
    instances.append(f'(symbol (lib_id "RAM64-Mega:{name}") (at {pt(x,y)} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {iid}) {prop} {pinids} (instances (project "RAM64-Mega" (path "/{root}" (reference {q(ref)}) (unit 1)))))')
    assert set(connect)=={int(p[0]) for p in pins},(name,connect,pins)
    for n,pn,k,px,py,a,l in pins:
        net=connect[int(n)];xx=x+px;yy=y-py;nets.append([ref,val,n,pn,net or 'NC'])
        if net is None:draw.append(f'(no_connect (at {pt(xx,yy)}) (uuid {uid()}))');continue
        if net.startswith('CELL'):
            if name=='R':
                wire(xx, yy, xx, yy+15.24)
                label(net,xx,yy)
            continue
        if a==0:x2,y2=xx-10.16,yy
        elif a==180:x2,y2=xx+5.08,yy
        elif a==270:x2,y2=xx,yy-3.81
        else:x2,y2=xx,yy+3.81
        wire(xx,yy,x2,y2);label(net,x2,y2)
# All coordinates on the 1.27 mm grid. Labels connect repeated nets on this single sheet.
note('RAM64   /   MEGA 2560     +     16 x RC',22.86,24.13,3.81)
note('J1 and J2 are breakout headers. Match the printed Mega pin names.',22.86,35.56)
note('J1 y J2 son conectores del circuito. Usa las etiquetas de la placa Mega.',22.86,41.91)
add('Analog','J1','Mega A0 - A15',43.18,100.33,{i+1:f'A{i}' for i in range(16)})
add('Return','J2','Mega GND',43.18,147.32,{1:'GND'})
note('Default address map (4 bits per cell)   /   Mapa inicial (4 bits por celda)',83.82,57.15,2.0)
for i in range(16):
    row,col=divmod(i,8)
    x=87.63+col*38.1
    y=82.55+row*73.66
    note(f'Byte {i//2}  /  bits {i*4+3}..{i*4}',x-3.81,y-15.24,1.6)
    add('R',f'R{i+1}','1k',x,y,{1:f'A{i}',2:f'CELL{i:02}'})
    add('C',f'C{i+1}','1uF film 50V',x,y+25.4,{1:f'CELL{i:02}',2:'GND'})
note('USB power only. Keep all 16 series resistors. No direct capacitor-to-pin wiring.',22.86,220.98,2.0)
note('Solo USB. Conserva las 16 resistencias en serie. No conectes los capacitores directamente a los pines.',22.86,229.87,2.0)
note('Prototype for a breadboard. Check footprints before making a PCB. / Prototipo para protoboard. Verifica las huellas antes de fabricar.',22.86,241.3)
note('50 V is the rating of C1-C16. Never apply 50 V. / 50 V es la tensión nominal de C1-C16. Nunca apliques 50 V.',22.86,251.46)
def library_def(name,full=True):
    ref,foot,pins,g,h,ps=definitions[name];ident='RAM64-Mega:'+name if full else name
    props=f'(property "Reference" {q(ref)} (at 0 {h+3.81} 0) {fx()}) (property "Value" {q(name)} (at 0 {h+1.27} 0) {fx()}) (property "Footprint" {q(foot)} (at 0 0 0) {fx(1.27,"(hide yes)")}) (property "Datasheet" "" (at 0 0 0) {fx(1.27,"(hide yes)")})'
    pspec=' '.join(f'(pin {k} line (at {pt(x,y)} {a}) (length {l}) (name {q(nm)} {fx(1.0)}) (number {q(n)} {fx(1.0)}))' for n,nm,k,x,y,a,l in pins)
    return f'(symbol {q(ident)} (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes) {props} (symbol {q(name+"_0_1")} {g}) (symbol {q(name+"_1_1")} {pspec}))'
header=f'(kicad_sch (version 20231120) (generator "eeschema") (uuid {root}) (paper "A3") (title_block (title "RAM64 - Mega 2560") (rev "1.1 RC16") (company "RAM64 research") (comment 1 "64 bits default / 96 bits experimental / 16 capacitors / 5 V USB"))'
(P/'RAM64-Mega.kicad_sch').write_text(header+'\n(lib_symbols\n'+'\n'.join(library_def(n) for n in definitions)+')\n'+'\n'.join(draw+instances)+f'\n(sheet_instances (path "/" (page "1")))\n)\n')
(P/'RAM64-Mega.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'+'\n'.join(library_def(n,False) for n in definitions)+'\n)\n')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "RAM64") (type "KiCad") (uri "${KIPRJMOD}/RAM64.kicad_sym") (options "") (descr "Legacy UNO")) (lib (name "RAM64-Mega") (type "KiCad") (uri "${KIPRJMOD}/RAM64-Mega.kicad_sym") (options "") (descr "Mega 2560 RC16")))\n')
with (P/'connections.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['reference','value','pin','pin_name','net']);w.writerows(nets)
with (P/'pinout.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['pin','digital','resistor','capacitor','bits','byte','row','ground_row'])
    for i in range(16):
        w.writerow([f'A{i}',f'D{54+i}',f'R{i+1}',f'C{i+1}',f'{4*i+3}..{4*i}',i//2,3*i+1,3*i+3])
        for net in [f'A{i}', f'CELL{i:02}']:
            assert sum(row[-1]==net for row in nets)==2
assert sum(row[-1]=='GND' for row in nets)==17
print('Generated',len(instances),'symbols;',len(nets),'pin connections')
