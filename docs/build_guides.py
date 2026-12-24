"""Build both wiring guides with ReportLab. Run from any directory."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parent
W, H = 912, 576
L, R = 32, 880
NAVY, INK, SLATE = "#11283B", "#192F40", "#496073"
TEAL, MINT, CLOUD, TINT = "#006D65", "#6DE1C3", "#F0F5F8", "#E2F6F1"
RUST, WARM, WHITE, RULE = "#9B361B", "#FFF0E6", "#FFFFFF", "#D5E2E7"
for name, filename, fallback in [('Body','Arial','Helvetica'),('Bold','Arial Bold','Helvetica-Bold'),('Mono','Andale Mono','Courier')]:
    path = Path('/System/Library/Fonts/Supplemental') / (filename+'.ttf')
    if path.is_file():
        pdfmetrics.registerFont(TTFont(name, str(path)))
    else:
        pdfmetrics.registerFont(pdfmetrics.Font(name,fallback, 'WinAnsiEncoding'))

def tr(en, es):
    return es if spanish else en

def box(x, y, w, h, fill, radius=0):
    pdf.setFillColor(HexColor(fill))
    pdf.roundRect(x, H-y-h, w,h,radius,stroke=0,fill=1)

def line(x1,y1,x2,y2,color=RULE,weight=1):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.line(x1,H-y1,x2,H-y2)

def text(x,y,s,size=11,font='Body',color=INK,align='left',limit=None):
    w = pdfmetrics.stringWidth(s,font,size)
    if limit is not None:
        assert w <= limit + .2, (page,s, round(w,1),limit)
    x -= {'left':0,'center':w/2,'right':w}[align]
    assert x >= 0 and x+w <= W and y <= H, (page,s,x,y)
    pdf.setFont(font,size)
    pdf.setFillColor(HexColor(color))
    pdf.drawString(x,H-y-size,s)

def para(x,y,s,w=536,size=11.3,lead=15.5,color=INK,font='Body',bottom=547):
    parts = []
    for word in s.split():
        if pdfmetrics.stringWidth(' '.join(parts+[word]),font,size) > w:
            text(x,y,' '.join(parts),size,font,color,limit=w)
            y += lead
            parts = []
        parts.append(word)
    text(x,y,' '.join(parts),size,font,color,limit=w)
    assert y+size <= bottom, (page, spanish, 'overflow',y+size,bottom,s)
    return y+lead

import csv
import subprocess

with (ROOT.parent / 'hardware/kicad/pinout.csv').open() as source:
    pins = list(csv.DictReader(source))
assert len(pins)==16
BLUE, PALE, OCHRE = "#2468A2", "#E4EFF9", "#EDB04E"
PINOUT = "https://docs.arduino.cc/resources/pinouts/A000067-full-pinout.pdf"
CHIP = "https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf"

def dot(x,y,r,c):
    pdf.setFillColor(HexColor(c))
    pdf.circle(x,H-y,r,stroke=0,fill=1)

def heading(n, title):
    global page
    page=n
    box(0,0,W,64,NAVY)
    text(32,18,'RAM64',22,'Bold',MINT)
    line(129,16,129,48,SLATE)
    text(152,18,title,21,'Bold',WHITE,limit=616)
    text(880,23,f'0{n} / 06',13,'Mono',WHITE,'right')

def footer():
    line(32,541,880,541)
    text(32,549,tr('Mega 2560 Rev3    /    USB only    /    4–16 capacitors    /    RAM64/6',
                   'Mega 2560 Rev3    /    Solo USB    /    4–16 capacitores    /    RAM64/6'),11,'Bold',SLATE)
    for x, label_, url in [(560,tr('Arduino pinout','Pines de Arduino'),PINOUT),(725,'ATmega2560  /  §26, 31',CHIP)]:
        text(x,549,label_,11,'Bold',BLUE)
        pdf.linkURL(url,(x,10,x+147,29),relative=0)
    pdf.showPage()

def resistor(x,y,vertical):
    pdf.saveState()
    pdf.translate(x,H-y)
    if vertical: pdf.rotate(-90)
    pdf.setFillColor(HexColor('#E8BB7E'))
    pdf.roundRect(-20,-7,40,14,5,stroke=0,fill=1)
    for offset,color in [(-13,'#814220'),(-5,NAVY),(3,'#C5372B'),(12,'#A8740F')]:
        pdf.setFillColor(HexColor(color))
        pdf.rect(offset-2,-7,4,14,stroke=0,fill=1)
    pdf.restoreState()

def overview():
    heading(1,tr('Wire 4–16 cells in order from A0','Conecta de 4 a 16 celdas en orden desde A0'))
    text(32,80,tr('Upload first (page 3). Unplug USB before wiring. Remove all shields and power sources.',
                  'Carga primero el firmware (pág. 3). Desconecta el USB, las placas adicionales y toda fuente antes de cablear.'),
         14,'Bold',RUST,limit=848)
    box(32,116,848,122,'#116467',11)
    box(22,134,77,41,'#B3C4CE',3)
    box(21,142,9,25,SLATE,2)
    text(62,147,'USB',12,'Bold',NAVY,'center')
    text(122,133,'MEGA 2560',18,'Bold',WHITE)
    text(858,135,tr('Full bank shown. For 4 cells, use A0–A3 only. Leave unused pins free.',
                    'Banco completo. Para 4 celdas usa solo A0–A3. Deja libres los pines sin usar.'),
         12,'Body',WHITE,'right',limit=570)
    box(45,194,81,32,NAVY,4)
    text(85,176,'GND',12,'Bold',WHITE,'center')
    dot(85,210,6,MINT)
    line(85,210,85,238,MINT,3)
    line(85,238,85,419,NAVY,3)
    line(85,419,848,419,NAVY,3)
    text(34,393,'GND',12,'Bold',NAVY)
    text(32,278,'1 kΩ',14,'Bold',INK)
    text(32,356,'1 µF',14,'Bold',INK)
    for i,pin in enumerate(pins):
        x=157+i*45+(16 if i>=8 else 0)
        col=TEAL if i<8 else BLUE
        if i in (0,8):
            box(x-20,194,355,32,NAVY,4)
        text(x,175,pin['pin'],13,'Bold',WHITE,'center')
        dot(x,210,6,MINT if i<8 else '#99CCFF')
        line(x,212,x,355,col,2.5)
        resistor(x,290,True)
        text(x+10,261,pin['resistor'],10.5,'Bold',col)
        for y in [355,363]:
            line(x-13,y,x+13,y,col,3.5)
        text(x+8,374,pin['capacitor'],10.5,'Bold',col)
        line(x,363,x,419,NAVY,2)
        dot(x,419,4.2,NAVY)
    box(32,443,848,79,CLOUD,9)
    text(49,455,tr('Per cell use 1 kΩ or two 470 Ω resistors in series (±5%) and a 0.47 µF or 1 µF nonpolar film capacitor.',
                   'Por celda usa 1 kΩ o dos resistencias de 470 Ω en serie (±5%) y un capacitor de película de 0,47 µF o 1 µF.'),
         14,'Bold',NAVY,limit=812)
    para(49,480,tr('Use ±10% capacitors rated for 25 V or 50 V. Never apply 50 V. Keep the series resistance on every pin. Never put the pair in parallel. Only the ground ends share GND. Leave 5V, 3V3, VIN and AREF disconnected.',
                   'Usa capacitores sin polaridad, ±10%, de 25 V o 50 V. Nunca apliques 50 V. Conserva la resistencia en serie de cada pin. Nunca conectes el par en paralelo. Comparte solo GND. Deja 5V, 3V3, VIN y AREF libres.'),
         814,12.5,16,bottom=518)
    footer()

def breadboard():
    heading(2,tr('Breadboard and pin map','Protoboard y mapa de pines'))
    text(32,81,tr('63-row board. A and D refer to the same pins. Byte and bit columns show the default 4 bits per cell.',
                  'Placa de 63 filas. A y D son el mismo pin. Las columnas Byte y Bits corresponden a 4 bits por celda.'),
         14,'Bold',NAVY,limit=848)
    box(32,119,390,161,CLOUD,10)
    box(193,128,33,145,'#CFDDE5',4)
    xx=[87,111,135,159,183,237,261,285,309,333,386]
    for x,s in zip(xx,'abcdefghij-'):
        text(x,129,s,14,'Bold',BLUE if s=='-' else SLATE,'center')
    line(386,153,386,251,BLUE,3)
    for n in range(3):
        y=164+n*39
        text(46,y-9,str(n+1),13,'Bold',SLATE)
        for left in (87,237):
            box(left-10,y-10,116,20,WHITE,6)
        for x in xx: dot(x,y,4,SLATE)
    line(65,164,87,164,TEAL,4)
    text(70,144,'A0',11,'Bold',TEAL,'center')
    line(183,164,237,164,INK,3)
    resistor(210,164,False)
    text(209,178,'R1',11,'Bold',NAVY,'center')
    line(285,164,285,242,INK,3)
    box(268,179,34,48,OCHRE,4)
    text(285,196,'C1',12,'Bold',NAVY,'center')
    line(333,242,386,242,NAVY,4)
    text(356,254,'GND',11,'Bold',NAVY,'center')
    for j,(title_,body) in enumerate([
        ('1     A0   /   a1      ·      R1   /   e1 – f1',
         tr('For 1 kΩ, use the drawing. For two 470 Ω resistors, move A0 to a2. Put the first resistor between e2 and a1 and the second between e1 and f1.',
            'Para 1 kΩ sigue el dibujo. Con dos resistencias de 470 Ω, mueve A0 a a2. Coloca la primera entre e2 y a1 y la segunda entre e1 y f1.')),
        ('2     C1   /   h1 – h3      ·      j3 – GND',
         tr('Put C1 in h1 and h3. Jumper j3 to the minus rail. Connect that rail to Mega GND. Bridge any split in the rail.',
            'Inserta C1 en h1 y h3. Une j3 al riel negativo y el riel a GND de la Mega. Puentea cualquier corte del riel.')),
        (tr('3     Repeat up to the last selected pin','3     Repite hasta el último pin elegido'),
         tr('Start each group at row S. The next row is S + 1 for the 470 Ω pair. Use row G for the other h and the j jumper. Leave the + rail empty.',
            'Empieza cada grupo en la fila S. Para el par de 470 Ω usa también la fila siguiente. Usa G para la otra h y el puente de j. Deja el riel + vacío.'))
    ]):
        y=294+j*80
        text(32,y,title_,14,'Bold',TEAL,limit=389)
        para(32,y+21,body,386,12.4,15.8,bottom=y+72)
    cols=[470,528,589,647,696,739,792,851]
    box(446,119,434,28,NAVY,5)
    for x,label_ in zip(cols,['Pin','D','R','C','S','G','Byte','Bits']):
        text(x,126,label_,12,'Bold',WHITE,'center')
    for i,p in enumerate(pins):
        y=149+i*23.6
        box(446,y,434,23.6,(TINT if i<8 else PALE) if i%2==0 else CLOUD)
        values=[p[k] for k in ['pin','digital','resistor','capacitor','row','ground_row','byte','bits']]
        for j,(x,val) in enumerate(zip(cols,values)):
            text(x,y+4,val,12,'Bold' if j in (0,4,5) else 'Mono',TEAL if i<8 else BLUE,'center')
    footer()

def commissioning():
    heading(3,tr('Upload, test and run','Carga, prueba y ejecución'))
    steps=[
        (tr('Start with a bare Mega','Empieza con la Mega sin cables'),
         tr('Install Arduino IDE 2 with Arduino AVR Boards, or Arduino CLI and the arduino:avr core. Plug the Mega into USB with a data cable. Close other serial monitors.',
            'Instala Arduino IDE 2 con Arduino AVR Boards, o Arduino CLI con el paquete arduino:avr. Conecta la Mega por USB con un cable de datos. Cierra los monitores serie.')),
        (tr('Install RAM64/6','Instala RAM64/6'),
         tr('Choose Mega 2560, Rescan and select the port. Upload replaces the sketch. Use RAM64/6 for cyclic reads. Wait for verification, then unplug USB.',
            'Elige Mega 2560, pulsa Buscar y elige el puerto. Subir sustituye el programa. Usa RAM64/6 para lecturas cíclicas. Espera la verificación y desconecta el USB.')),
        (tr('Wire with USB unplugged','Cablea sin conectar el USB'),
         tr('Follow pages 1 and 2. Check every resistor and GND continuity. Check for shorts between pins. Leave all other Mega pins free. Use only uncharged capacitors.',
            'Sigue las páginas 1 y 2. Revisa cada resistencia y la continuidad de GND. Descarta cortos entre pines. Deja libres los demás pines. Usa solo capacitores descargados.')),
        (tr('Connect and test all cells','Conecta y prueba las celdas'),
         tr('Reconnect USB. Set Capacitors to the wired count. Start at 61 ADC counts. Select the port and Connect to clear RAM. Test cells overwrites the bank. Repeat after each change.',
            'Reconecta el USB. Elige la cantidad de capacitores y 61 cuentas ADC. Selecciona el puerto y pulsa Conectar. Probar celdas sobrescribe la RAM. Repite tras cada cambio.')),
        (tr('Run Hola mundo','Ejecuta Hola mundo'),
         tr('Once the test passes, press Run. Expect “Hola mundo” in Output. The voltage scale assumes 5 V. Use Disconnect before unplugging USB.',
            'Si la prueba pasa, pulsa Ejecutar. Verás “Hola mundo” en Salida. Los voltajes suponen 5 V. Pulsa Desconectar antes de retirar el USB.')),
        (tr('If the test fails','Si falla la prueba'),
         tr('Disconnect and unplug USB. Match the reported pin to its row on page 2. Check for loose leads, wrong values, a split ground rail or leakage. Reconnect and repeat the test.',
            'Desconecta el panel y retira el USB. Busca el pin indicado en la página 2. Revisa contactos, valores, cortes en el riel de tierra y fugas. Reconecta y repite la prueba.'))
    ]
    for i,(title_,copy) in enumerate(steps):
        x=32+432*(i//3)
        y=84+134*(i%3)
        box(x,y,416,122,CLOUD if i!=5 else WARM,9)
        dot(x+26,y+25,13,TEAL if i!=5 else RUST)
        text(x+26,y+16,str(i+1),14,'Bold',WHITE,'center')
        text(x+49,y+15,title_,15,'Bold',NAVY,limit=353)
        para(x+15,y+46,copy,386,12.8,16.4,bottom=y+117)
    para(32,492,tr('At 61 ADC counts, 4 cells hold 16 bits and 16 cells hold 64 bits. Double-click the knob to restore 61. With zRAM, the compressed data must fit in those bits. Repeat the hardware test each session.',
                   'Con 61 cuentas ADC, 4 celdas guardan 16 bits y 16 celdas guardan 64 bits. Haz doble clic para volver a 61. Con zRAM, los datos comprimidos deben caber en esos bits. Repite la prueba física en cada sesión.'),
         848,13,17,SLATE,'Bold',534)
    footer()

def capacity():
    heading(4,tr('How much fits on A0–A15?', '¿Cuánto cabe en A0–A15?'))
    text(32,80,tr('Each line marks a voltage the controller can write. Closer levels leave less room for drift.',
                  'Cada línea marca un voltaje de escritura. Cuanto más cerca estén los niveles, menor será el margen.'),
         14,'Bold',SLATE,limit=848)
    for i,(step,levels,ink,bg) in enumerate([(61,16,TEAL,TINT),(29,32,BLUE,PALE),(14,64,RUST,WARM)]):
        y=115+66*i
        box(32,y,848,60,bg,8)
        text(49,y+9,f'{step} ADC',17,'Bold',ink)
        mv=f'{step*5000/1024:.2f}'
        text(49,y+32,(mv.replace('.',',') if spanish else mv)+' mV',12,'Mono',INK)
        # All three rows use the same scale, 0 to 1023 counts.
        line(155,y+30,634,y+30,SLATE)
        for j in range(levels):
            x=155+479*(51+j*step)/1023
            line(x,y+14,x,y+46,ink,2.4)
        text(650,y+10,f'{levels} '+tr('levels','niveles'),14,'Bold',ink)
        text(650,y+32,f'{4+i} bits / '+tr('cell','celda'),12,'Body')
        text(861,y+8,f'{8+2*i} B',19,'Bold',ink,'right')
        text(861,y+33,f'{64+16*i} bits',12,'Mono',INK,'right')
    box(32,323,416,198,CLOUD,9)
    text(49,337,tr('Max RAM   /   experimental','RAM máxima   /   experimental'),16,'Bold',TEAL)
    para(49,367,tr('Keep the wired count. After testing at 61, try 29, then Max RAM (14). At each step choose Apply & clear and Test cells. Both erase the bank. If a test fails, return to the last passing step and retest.',
                   'Conserva la cantidad instalada. Tras probar con 61, usa 29 y luego RAM máxima (14). En cada paso pulsa Aplicar y borrar y Probar celdas. Ambos borran la RAM. Si falla, repite la prueba con el último paso que funcionó.'),
         382,12.5,16,bottom=446)
    para(49,451,tr('At 14 counts, each capacitor holds 6 bits. Four hold 3 bytes. Sixteen hold 12 bytes. A pass only covers the test interval.',
                   'Con 14 cuentas hay 6 bits por capacitor. Cuatro guardan 3 bytes y dieciséis, 12 bytes. La prueba solo cubre el intervalo medido.'),
         382,12.5,16,TEAL,'Bold',512)
    box(464,323,416,198,WARM,9)
    text(481,337,tr('50 V rating   /   5 V circuit','Capacitores de 50 V   /   circuito de 5 V'),16,'Bold',RUST)
    para(481,367,tr('The rating describes the capacitor’s voltage limit. Use USB power only. Never connect 50 V or a charged capacitor to the Mega. With a 5 V reference, one ADC count is about 4,883 µV.',
                    'La tensión nominal indica el límite del capacitor. Usa solo el USB. Nunca conectes 50 V ni un capacitor cargado a la Mega. Con una referencia de 5 V, cada cuenta ADC equivale a unos 4883 µV.'),
         382,12.5,16,bottom=446)
    para(481,451,tr('Keep all signal leads separate. A single 2N2222 cannot select 16 cells or resolve 1 µV steps. A 1 GB bank needs separate memory hardware.',
                    'Mantén las señales separadas. Un solo 2N2222 no puede seleccionar 16 celdas ni distinguir pasos de 1 µV. Para 1 GB se necesita memoria adicional.'),
         382,12.5,16,RUST,'Bold',512)
    footer()

def pulses():
    heading(5,tr('Fine charging on digital pins D54–D69', 'Carga fina con los pines digitales D54–D69'))
    text(32,81,tr('A0 and D54 share a single header. Use the same wiring on pages 1–2. Leave other digital pins free.',
                  'A0 y D54 son el mismo pin. Sigue el cableado de las páginas 1 y 2. Deja libres los demás pines digitales.'),
         14,'Bold',SLATE,limit=848)
    box(32,114,848,87,CLOUD,9)
    box(49,130,200,55,TEAL,6)
    text(149,136,'D54  /  A0',17,'Bold',WHITE,'center')
    text(149,159,tr('Pull-up + ADC','Pull-up y ADC'),12,'Body',WHITE,'center')
    line(249,158,460,158,INK,2)
    resistor(352,158,False)
    text(352,128,'R1   1 kΩ',12,'Bold',INK,'center')
    for x in (460,470):
        line(x,140,x,176,TEAL,4)
    text(465,179,'C1   1 µF',12,'Bold',INK,'center')
    line(470,158,550,158,INK,2)
    box(550,141,67,34,NAVY,5)
    text(583,149,'GND',13,'Bold',WHITE,'center')
    para(640,132,tr('Keep R1 for charging and discharging. Power the Mega only through USB.',
                    'Conserva R1 para la carga y descarga. Alimenta la Mega solo por USB.'),
         222,12.5,16,bottom=192)
    box(32,215,848,160,NAVY,9)
    text(49,229,tr('Pull-up control   /   750 kHz average within each burst',
                   'Control del pull-up   /   750 kHz de media en cada ráfaga'),15,'Bold',MINT)
    text(860,230,tr('3 pulses in 4 µs','3 pulsos en 4 µs'),13,'Mono',WHITE,'right')
    text(145,266,tr('Charge','Carga'),12,'Bold',WHITE,'right')
    text(145,311,tr('High Z','Alta Z'),12,'Bold',WHITE,'right')
    x=170
    for high,low in [(11,10),(11,11),(10,11)]:
        middle=x+10.5*high
        end=middle+10.5*low
        line(x,319,x,274,MINT,2.5)
        line(x,274,middle,274,MINT,2.5)
        line(middle,274,middle,319,MINT,2.5)
        line(middle,319,end,319,MINT,2.5)
        text((x+middle)/2,286,str(high),12,'Mono',MINT,'center')
        text((middle+end)/2,286,str(low),12,'Mono',WHITE,'center')
        text((x+end)/2,339,str(high+low)+tr(' clocks',' ciclos'),12,'Mono',WHITE,'center')
        x=end
    for x,title_,body,bg,color in [
        (32,tr('A short burst near the target','Una ráfaga cerca del objetivo'),
         tr('During a write the Mega can briefly enable the internal pull-up, release the pin and repeat. The capacitor holds charge between pulses. The controller then reads the ADC. The panel counts pulses since initialization.',
            'Al escribir, la Mega puede activar la resistencia interna, soltar el pin y repetir. El capacitor conserva carga entre pulsos. Después se lee el ADC. El panel cuenta los pulsos desde la inicialización.'),TINT,TEAL),
        (464,tr('Estimated voltage change per pulse','Aumento estimado por pulso'),
         tr('At 2.5 V with a 35 kΩ pull-up and the cell above, one pulse adds about 46 µV on average. This varies with voltage and parts. One ADC count is about 4,883 µV at 5 V. The maximum remains 12 bytes.',
            'A 2,5 V con un pull-up de 35 kΩ y la celda del dibujo, un pulso añade unos 46 µV en promedio. Depende del voltaje y de los componentes. Con 5 V, una cuenta ADC equivale a unos 4883 µV. El máximo sigue en 12 bytes.'),PALE,BLUE)
    ]:
        box(x,390,416,133,bg,9)
        text(x+16,404,title_,15,'Bold',color,limit=384)
        para(x+16,430,body,384,12.5,16,bottom=517)
    footer()

def scan():
    heading(6,tr('Read the bank in blocks', 'Lectura del banco por bloques'))
    text(32,80,tr('Five cells at 14 ADC counts. The scan number and first pin identify each block.',
                  'Cinco celdas con paso de 14 cuentas ADC. El número de lectura y el primer pin identifican cada bloque.'),
         14,'Bold',SLATE,limit=848)
    for j, (pins_,message,bits) in enumerate([
        ('A0   A1','BLOCK 42 14 A0 411 520','0–11'),
        ('A2   A3','BLOCK 42 14 A2 632 744','12–23'),
        ('A4','BLOCK 42 14 A4 856','24–29')]):
        x=32+286*j
        box(x,115,276,94, TINT if j%2==0 else PALE,8)
        text(x+14,127,pins_,16,'Bold',NAVY)
        text(x+262,130,'bits '+bits,12,'Bold',SLATE,'right')
        text(x+14,163,message,14,'Mono',TEAL if j%2==0 else BLUE,limit=248)
    box(32,219,848,113,NAVY,8)
    text(49,230,tr('A0 and A1 alternate eight times', 'A0 y A1 se alternan ocho veces'),14,'Bold',WHITE)
    text(861,230,tr('8 readings per visit', '8 muestras por visita'),13,'Bold',MINT,'right')
    for j in range(16):
        x=50+j*51
        box(x,260,45,30,MINT if j%2==0 else PALE,4)
        text(x+22,266,'A'+str(j%2),13,'Bold',NAVY,'center')
    text(49,301,tr('64 samples per pin   /   Refresh after each block   /   END 42 P36 completes this scan',
                   '64 muestras por pin   /   Refresco tras cada bloque   /   END 42 P36 completa la lectura'),13,'Bold',WHITE,limit=808)
    for x,title_,body,detail in [
        (32,tr('Find a reading', 'Localiza una lectura'),
         tr('Hover over A0. In scan 42, the first value is 411 eighths of a count. Divide by 8 to get 51.375 ADC counts. P36 means 36 charging pulses since initialization.',
            'Pasa el cursor por A0. En la lectura 42, el primer valor es 411 octavos de cuenta. Divide entre 8 para obtener 51,375 cuentas ADC. P36 indica 36 pulsos de carga desde el inicio.'),
         tr('The panel checks the sequence and displays only complete scans.',
            'El panel verifica la secuencia y solo muestra lecturas completas.')),
        (464,tr('What the fraction means','Qué significa la fracción'),
         tr('At 5 V, one eighth of a count is about 610 µV. Averaging can reveal smaller changes if the signal stays stable and noise varies the ADC readings. Identical readings add no detail.',
            'Con 5 V, un octavo de cuenta equivale a unos 610 µV. El promedio puede revelar cambios pequeños si la señal es estable y el ruido varía las lecturas. Las muestras idénticas no añaden detalle.'),
         tr('This is an estimate. The scan stops if a sample leaves its level’s read window.',
            'Es una estimación. La lectura se detiene si una muestra sale del margen de su nivel.'))
    ]:
        box(x,346,416,177,CLOUD,9)
        text(x+16,359,title_,15,'Bold',TEAL,limit=384)
        para(x+16,385,body,384,12.5,16,bottom=465)
        para(x+16,476,detail,384,12.5,16,NAVY,'Bold',516)
    footer()

for spanish in (False,True):
    stem = ROOT / ('wiring-es' if spanish else 'wiring')
    pdf = Canvas(str(stem.with_suffix('.pdf')), pagesize=(W,H), invariant=1)
    pdf.setTitle(tr('RAM64 | Mega 2560 wiring','RAM64 | Cableado de la Mega 2560'))
    pdf.setAuthor('RAM64')
    overview()
    breadboard()
    commissioning()
    capacity()
    pulses()
    scan()
    pdf.save()
    subprocess.run(['pdftoppm','-r','144','-png',str(stem.with_suffix('.pdf')),str(stem)],check=True)
