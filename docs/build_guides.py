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
    text(880,23,f'0{n} / 03',13,'Mono',WHITE,'right')

def footer():
    line(32,541,880,541)
    text(32,549,tr('Mega 2560 Rev3    /    USB only    /    4–16 capacitors, 4–80 physical bits',
                   'Mega 2560 Rev3    /    Solo USB    /    4–16 capacitores, 4–80 bits físicos'),11,'Bold',SLATE)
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
    para(49,480,tr('Use 25 V, ±10% capacitors. Each pin needs its own series resistance for charging and discharging. Never put the pair in parallel. Only the far sides of the capacitors share GND. Leave 5V, 3V3, VIN and AREF disconnected.',
                   'Usa capacitores de 25 V, ±10%, sin polaridad. Cada pin necesita su propia resistencia en serie para la carga y descarga. Nunca conectes el par en paralelo. Comparte solo GND. Deja 5V, 3V3, VIN y AREF sin conectar.'),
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
        (tr('Install RAM64/3','Instala RAM64/3'),
         tr('Choose Mega 2560, Rescan and select the port. Upload replaces the sketch. For 0.47 µF, update even if the old sketch says RAM64/3. Wait for verification, then unplug USB.',
            'Elige Mega 2560, pulsa Buscar y elige el puerto. Subir sustituye el programa. Para 0,47 µF actualiza aunque ya tengas RAM64/3. Espera la verificación y desconecta el USB.')),
        (tr('Wire with USB unplugged','Cablea sin conectar el USB'),
         tr('Follow pages 1 and 2. Check every resistor and GND continuity. Check for shorts between pins. Leave all other Mega pins free. Use only uncharged capacitors.',
            'Sigue las páginas 1 y 2. Revisa cada resistencia y la continuidad de GND. Descarta cortos entre pines. Deja libres los demás pines. Usa solo capacitores descargados.')),
        (tr('Connect and test all cells','Conecta y prueba las celdas'),
         tr('Reconnect USB. Set Capacitors to the wired count. Select the port and Connect to clear RAM. Apply & clear resets the bank. Run Test cells after each change.',
            'Reconecta el USB. En Capacitores elige la cantidad instalada. Elige el puerto y pulsa Conectar. Aplicar y borrar reinicia la RAM. Pulsa Probar celdas tras cada cambio.')),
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

for spanish in (False,True):
    stem = ROOT / ('wiring-es' if spanish else 'wiring')
    pdf = Canvas(str(stem.with_suffix('.pdf')), pagesize=(W,H), invariant=1)
    pdf.setTitle(tr('RAM64 | Mega 2560 wiring','RAM64 | Cableado de la Mega 2560'))
    pdf.setAuthor('RAM64')
    overview()
    breadboard()
    commissioning()
    pdf.save()
    subprocess.run(['pdftoppm','-r','144','-png',str(stem.with_suffix('.pdf')),str(stem)],check=True)
