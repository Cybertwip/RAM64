RAM64 for Windows x64
=====================

Extract the ZIP. Open RAM64.exe and select Simulator > Run.

Select 4–16 capacitors, starting at A0. To try compressed memory, select
zRAM > Apply & clear > Edit data > Example > Write & verify.

Before connecting hardware, read docs/wiring.pdf. Per active pin use 1 kOhm
or two 470 Ohm resistors in series, then a 0.47 or 1 uF nonpolar film capacitor.
Install Arduino IDE 2 and Arduino AVR Boards for Check build and Upload.
Select the COM number shown in Device Manager > Ports. Upload replaces the
sketch on the chosen board.
Upload RAM64/3 with USB only, then unplug USB to wire the circuit. Set the
capacitor count to match the wiring before choosing Connect.

Extrae el ZIP. Abre RAM64.exe y elige ES > Simulador > Ejecutar.

Elige de 4 a 16 capacitores desde A0. Para probar la memoria comprimida, elige
zRAM > Aplicar y borrar > Editar datos > Ejemplo > Escribir y verificar.

Antes de conectar el circuito, lee docs/wiring-es.pdf. Por pin usa 1 kOhm
o dos resistencias de 470 Ohm en serie y un capacitor de película de
0,47 o 1 uF sin polaridad.
Instala Arduino IDE 2 y Arduino AVR Boards para Compilar y Subir.
Elige el puerto COM que aparece en Administrador de dispositivos > Puertos.
Subir reemplaza el programa de la placa seleccionada. Carga RAM64/3 solo con
el USB conectado y retíralo antes de cablear. Antes de pulsar Conectar, elige
la cantidad de capacitores instalados.
