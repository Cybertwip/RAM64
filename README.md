# RAM64 · Arduino Mega 2560

This repository contains the [Mega 2560 sketch](hardware/firmware/RAM64/RAM64.ino), schematics, pin assignments, illustrated wiring guides and hardware checks for the capacitor bank. See the [firmware notes](hardware/firmware/README.md) for the serial protocol.

Este repositorio contiene el [programa de la Mega 2560](hardware/firmware/RAM64/RAM64.ino), los esquemas, la asignación de pines, las guías ilustradas y las pruebas del banco de capacitores. Consulta el [protocolo serie](hardware/firmware/README.md).

[English wiring guide](docs/wiring.pdf) · [Guía de cableado en español](docs/wiring-es.pdf) · [Pin map / Pines](hardware/kicad/pinout.csv) · [KiCad Mega 2560](hardware/kicad/RAM64-Mega.kicad_sch)

## Desktop panel / Panel de escritorio

The simulator and serial panel now live in `~/Projects/Diamond/RAM64/mega`. Build them from the Diamond checkout. See `RAM64/HANDOVER.md` there for all software targets.

El simulador y el panel serie se encuentran en `~/Projects/Diamond/RAM64/mega`. Compílalos desde Diamond. En macOS abre `build/package/ram64/mega/RAM64.app`. Para trabajar sin la placa elige **ES → Simulador → Ejecutar**.

```sh
cd ~/Projects/Diamond
make mega
```

## Choose 4–16 capacitors

Select **Capacitors** in the simulator or Mega 2560 panel. The default is 16. Use the first pins in order, starting at A0. For example, select **4** for A0–A3 with R1–R4 and C1–C4. Leave unused branches disconnected. At the default 61-count step those four capacitors store 16 bits, enough to run **Hola mundo**.

**Apply & clear** changes the count, voltage step and zRAM setting together. It clears the bank and stops the current program. **Cancel** keeps the active bank intact. Before connecting the Mega, set the count to match the wiring. **Connect** initializes the selected cells. Upload the included **RAM64/6** sketch for cyclic reads and fine charging. **RAM64/5** supports fine charging with single-frame reads. **RAM64/4** supports the same voltage steps without bursts. At steps of 20 counts or more, the panel also supports **RAM64/3** and, with all 16 capacitors, **RAM64/2**.

**De 4 a 16 capacitores.** Elige **Capacitores** y usa los pines consecutivos desde A0. Para 4, conecta A0–A3 con R1–R4 y C1–C4. Deja libres las demás ramas. El valor inicial es 16. **Aplicar y borrar** cambia el banco y reinicia el programa. **Cancelar** conserva el contenido. Antes de **Conectar**, elige la cantidad instalada. Sube el firmware **RAM64/6** para la lectura cíclica y la carga fina. **RAM64/5** admite la carga fina sin lectura cíclica. **RAM64/4** permite los mismos pasos sin ráfagas.

## zRAM compressed memory

The Diamond panel can encode a 32-byte logical page into the available capacitor bits. The capacity of the bank depends on the voltage step and the wired cell count. The encoded data and its header must fit in those bits.

El panel de Diamond puede comprimir una página lógica de 32 bytes. La capacidad física depende del paso de voltaje y de la cantidad de celdas conectadas. Tanto los datos comprimidos como su cabecera deben caber en el banco.

## Voltage step and total RAM

The knob controls the voltage **between adjacent stored levels**. Drag up or right to increase the step, hold Shift for fine control or enter the ADC count directly. Double-click the knob to return to 61 counts. The preview updates while you turn it. **Apply & clear** resets RAM and the current program. **Cancel** keeps the existing contents. If disconnected, **Connect** uses the previewed value.

The [10-bit ADC](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf#page=280) measures about 4.88 mV per count at nominal 5 V. RAM64 reserves headroom at both rails, using counts 51 through 973. For a step of `s` counts, `1 + floor(922 / s)` centers fit. Each cell stores the largest whole number of bits that fits those centers. Only the corresponding power of two of levels is used. The experimental minimum of 14 counts is the widest spacing that fits 64 levels in this range. It leaves a read margin of ±6 counts and requires writes to settle within ±2 counts before verification.

Multiply the selected count by the bits per capacitor. Direct access uses whole bytes. The display marks any remaining bits with a lowercase **b**. Test cells and zRAM use those bits too. With fewer than eight physical bits, direct mode can test the bank but cannot run a byte-based program.

| ADC counts per step | Levels used | Bits per capacitor | Physical RAM with 16 capacitors |
| --- | --- | --- | --- |
| 14 (experimental) | 64 | 6 | 96 bits / 12 bytes |
| 15–29 | 32 | 5 | 80 bits / 10 bytes |
| 30–61 | 16 | 4 | 64 bits / 8 bytes |
| 62–131 | 8 | 3 | 48 bits / 6 bytes |
| 132–307 | 4 | 2 | 32 bits / 4 bytes |
| 308–922 | 2 | 1 | 16 bits / 2 bytes |

Test the cells after every change. Smaller steps leave less room for noise and drift. At a 20-count step, an ADC reading of 361 falls exactly between levels 351 and 371. The Mega stops when the level is ambiguous. **Try 29 counts for five bits per cell.** This widens the read margin from ±9 to ±14 counts and keeps 20 bits on four capacitors. If the bank still fails, retest at 61 counts for four bits per cell. The pin table shows the default 4-bit mapping. Hover over the live meters for the active bit positions.

**Paso de voltaje y RAM total.** Gira el mando o escribe de 14 a 922 cuentas del ADC para cambiar la separación entre niveles. Cada cuenta equivale a unos 4,88 mV con una referencia de 5 V. Multiplica los bits por celda por la cantidad de capacitores. Con 16 capacitores, 61 cuentas dan 64 bits y 29 cuentas dan 80 bits con menor margen ante el ruido. Haz doble clic para volver a 61. El acceso directo usa bytes completos. **Probar celdas** y zRAM también usan los bits restantes. Prueba el banco tras cada cambio. Si falla, aumenta el paso.

### 750 kHz fine charging

**Keep the same wires.** D54–D69 are the [digital names of A0–A15](https://docs.arduino.cc/resources/pinouts/A000067-full-pinout.pdf). Upload RAM64/6 with only USB connected. Unplug USB before reconnecting the branch resistors and discharged capacitors. During initialization and writes the firmware can add a short burst of charge as a cell approaches its target. The counter under the bank shows the number of pull-up pulses issued since initialization. The simulator models the same bursts during writes. Use **Test cells** to exercise all levels. This overwrites RAM. See the [timing diagram](docs/wiring-5.png).

The [16 MHz Mega](https://docs.arduino.cc/hardware/mega-2560) enables and releases one [internal pull-up](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf#page=68) three times in 64 clocks. The 21, 22 and 21 clock periods average 750 kHz in a burst. A continuous 50% high/low square wave through a resistor would drive the capacitor toward half the supply. The released phase lets it retain charge. Strong pulses through the existing series resistor still handle larger changes and discharge.

For a cell at 2.5 V, a 1 µF capacitor, a 1 kΩ series resistor and an assumed 35 kΩ pull-up, the ideal RC model predicts about **46 µV per pulse** on average. This is an estimate. Actual charge depends on voltage, leakage, capacitance and the [20–50 kΩ pull-up range](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf#page=355). RAM64 measures the result of a burst with the 10-bit ADC. The pulse count never contributes to stored bits.

**Carga fina a 750 kHz.** Usa los mismos cables. D54–D69 son los nombres digitales de A0–A15. Instala RAM64/6 solo con el USB conectado. Retira el USB antes de volver a conectar las resistencias en serie y los capacitores descargados. Al inicializar y escribir, la Mega puede activar y soltar la resistencia interna tres veces en 64 ciclos. En la fase de alta impedancia el capacitor conserva la carga. El contador muestra los pulsos desde la inicialización. **Probar celdas** sobrescribe la RAM. Con 2,5 V en la celda, 1 µF, 1 kΩ y una resistencia interna supuesta de 35 kΩ, el modelo estima 46 µV por pulso. El ADC sigue midiendo a 10 bits. [Diagrama de pulsos](docs/wiring-es-5.png).

### Cyclic ADC reads and addressed blocks

The simulator and **RAM64/6** read each pair of pins in turn, alternating eight times and taking eight samples per visit. An odd final pin is sampled alone. Each block carries the scan number, voltage step and starting pin. The app accepts a complete, ordered scan before decoding bytes. Hover over any meter for its block, physical bit positions and fractional ADC reading. The pulse counter tracks charging separately. [See a five-pin scan](docs/wiring-6.png).

The 64 samples per pin are averaged and rounded to eighths of a native ADC count, about **610 µV per displayed increment** at a nominal 5 V. [Microchip AVR121](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ApplicationNotes/ApplicationNotes/doc8003.pdf) explains when oversampling improves effective resolution. The signal must stay stable and the noise must cause variations between codes. Identical samples add no detail. Reference error, drift and correlated interference remain. Scans take longer than a single reading and preserve the existing voltage margins and capacity. A sample outside the original level's window aborts the scan. A whole-level change before a scan starts can still go undetected.

**Lectura cíclica por bloques.** El simulador y RAM64/6 alternan entre dos pines ocho veces y toman ocho muestras por visita. El último pin puede ir solo. Cada bloque indica el número de lectura, el paso y el pin inicial. El panel exige la secuencia completa y permite consultar el bloque y los bits al pasar el cursor sobre cada celda. El promedio de 64 muestras se redondea a octavos de cuenta, unos **610 µV por incremento** a 5 V. Hace falta una señal estable con suficiente variación entre códigos. Repetir el mismo valor no aporta detalle. Se mantienen los márgenes y la capacidad del banco. [Ejemplo con cinco pines](docs/wiring-es-6.png).

### Max RAM on the Mega 2560

**Max RAM** previews 14 ADC counts (68.36 mV at 5 V) while keeping the selected pin count and zRAM setting. The simulator and RAM64/4 or later support steps below 20. These narrow spacings are experimental. Try **61 → 29 → 14** in that order. At each change, **Apply & clear** and **Test cells** both overwrite memory. If a test fails, go back to the last passing step and test again. With 16 cells, Max RAM gives 12 directly addressable bytes, up from 10 at 29 counts. Four cells give 3 bytes. [Compare the voltage levels](docs/wiring-4.png).

**RAM máxima** usa 14 cuentas (68,36 mV a 5 V) y conserva la cantidad de pines y la opción zRAM. Los pasos menores de 20 son experimentales y requieren RAM64/4 o posterior en la Mega. Prueba **61 → 29 → 14** en ese orden. **Aplicar y borrar** y **Probar celdas** sobrescriben la memoria. Si falla, vuelve al último paso estable y repite la prueba. Con 16 capacitores hay hasta 12 bytes y con 4 hay 3 bytes. [Compara los niveles de voltaje](docs/wiring-es-4.png).

**50 V capacitors and the 1 GB target.** The [voltage rating](https://www.tdk-electronics.tdk.com/download/530754/76160cdb800cf40be24ef767fe5082bb/pdf-generaltechnicalinformation.pdf#page=22) only indicates what the capacitor can withstand under specified conditions. Keep USB as the sole supply. Never apply 50 V to the Mega or connect a charged capacitor. Each of the [16 analog inputs](https://docs.arduino.cc/hardware/mega-2560) needs its own isolated branch. One [2N2222A](https://www.st.com/resource/en/datasheet/2n2222a.pdf) cannot select 16 independent cells or turn the ADC into a precision microvolt reader. Leave it out. Even a hypothetical reader resolving 1 µV across 5 V gives 5,000,001 levels, enough for 22 whole bits per capacitor or 44 bytes with this encoding. To store 1 GB of arbitrary data, use dedicated memory with its own controller or RAM on the host computer.

**Capacitores de 50 V y la meta de 1 GB.** Los 50 V son la tensión nominal del capacitor. Alimenta la Mega solo por USB. Nunca apliques 50 V ni conectes un capacitor cargado. Mantén cada rama independiente. Un 2N2222 no permite seleccionar las 16 celdas ni medir pasos de 1 µV. Déjalo fuera del circuito. Incluso con pasos ideales de 1 µV entre 0 y 5 V solo cabrían 22 bits por celda, 44 bytes en total con esta codificación. Para guardar 1 GB de datos arbitrarios se necesita memoria con su propio controlador o la RAM del equipo.

## Build and connect the bank

Each selected pin needs its own **1 kΩ resistor or two 470 Ω resistors in series** (±5%) and one **0.47 µF or 1 µF nonpolar film capacitor** (±10%, rated 25 V or 50 V). Connect the other lead of each capacitor to the same Mega GND. The drawings show the full 1 kΩ / 1 µF bank with 50 V rated capacitors, from A0 with R1 and C1 to A15 with R16 and C16. Keep all signal paths separate. Leave 5V, 3V3, VIN and AREF disconnected.

**Using two 470 Ω resistors and 0.47 µF** gives a nominal 940 Ω and a 0.44 ms time constant. Upload RAM64/6 before testing the narrow steps. It uses shorter correction pulses for fast cells, filters isolated ADC spikes and verifies each write after driving the whole group. Start at 61 ADC counts and run **Test cells** before trying closer levels. At 5 V the initial current through 940 Ω is about 5.3 mA. The [Mega pinout](https://docs.arduino.cc/resources/pinouts/A000067-full-pinout.pdf) specifies 20 mA per I/O. Never put the pair in parallel or share a pair between pins. The [ATmega2560 pull-up](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/ATmega640-1280-1281-2560-2561-Datasheet-DS40002211A.pdf#page=69) cannot limit discharge through an output driven LOW.

For example, wire **A2 → 470 Ω → 470 Ω → C3 → GND**. On the illustrated breadboard, put A2 in a8, the first resistor between e8 and a7, the second between e7 and f7, C3 between h7 and h9 and the GND jumper at j9. If A2 still fails, unplug all power and swap the A1 and A2 signal jumpers at the Mega. A failure that moves to A1 points to the original C3 branch. A persistent A2 error points to the pin or connector.

1. **Upload with just the Mega attached.** Install Arduino IDE 2 and Arduino AVR Boards, or Arduino CLI with the `arduino:avr` core. Close any serial monitor. Use a USB data cable, select **Mega 2560 → Rescan** and choose the correct port. **Check build** only compiles. **Upload** replaces the existing sketch after confirmation and verifies flash and firmware identity.
2. **Unplug USB and remove all other power.** Wire the cells using the drawings below. Use discharged capacitors. On a 63-row breadboard, bridge any break in the negative rail and check continuity to GND. Check every series resistor and look for bridged rows. The [first-run checklist](docs/wiring-3.png) includes troubleshooting.
3. **Reconnect USB.** Set **Capacitors** to the wired count and choose **Connect** to identify RAM64 and initialize the bank to zero. Run **Test cells** before using the bank. It overwrites the bank, checks each selected pin at every configured level after a delay and reports a failure by pin. Disconnect and remove USB before changing any wiring.
4. Choose **Hola mundo → Run**. Hover over a meter for the raw ADC count, resistor, capacitor and bit positions. **Pause** stops the CPU while the board continues refreshing. **Disconnect** requests a discharge and ends refresh. Wait for disconnection before unplugging USB.

![Mega 2560 and 16 independent RC cells](docs/wiring-1.png)
![Breadboard placement, analog pins, resistor and capacitor numbers and bit order](docs/wiring-2.png)

## Montaje y prueba

**Por cada pin usa 1 kΩ o dos resistencias de 470 Ω en serie** (±5%) y un capacitor de película de **0,47 µF o 1 µF** (±10%, sin polaridad, de 25 V o 50 V). Conecta, por ejemplo, A2 → 470 Ω → 470 Ω → C3 → GND. Comparte únicamente el retorno a GND. Evita conectar las resistencias en paralelo. Deja 5V, 3V3, VIN y AREF libres. Con 0,47 µF usa RAM64/6 antes de probar los pasos más pequeños. Empieza con 61 cuentas ADC y pulsa **Probar celdas**.

1. Instala Arduino IDE 2 con Arduino AVR Boards o Arduino CLI con el paquete `arduino:avr`. Conecta solo la Mega con un cable USB de datos y cierra el monitor serie. Elige **ES → Mega 2560 → Buscar** y selecciona el puerto. **Compilar** verifica el código. **Subir** reemplaza el programa de la placa al confirmar.
2. Retira el USB y cualquier otra alimentación antes de cablear. Usa capacitores descargados. Sigue la [vista de las 16 celdas](docs/wiring-es-1.png) y la [tabla de pines y filas](docs/wiring-es-2.png). Comprueba la continuidad del riel de GND, las resistencias y el aislamiento entre filas.
3. Conecta el USB, elige la cantidad de **Capacitores** y pulsa **Conectar** para poner la RAM a cero. **Probar celdas** sobrescribe la RAM y comprueba todos los niveles de cada pin activo. Si falla, desconecta el USB y revisa el pin indicado con la [guía de prueba](docs/wiring-es-3.png).
4. Elige **Hola mundo → Ejecutar**. Mueve el cursor sobre cada medidor para ver el ADC, los componentes y los bits. **Pausa** detiene la CPU y mantiene el refresco. Pulsa **Desconectar** y espera antes de retirar el USB.

**Prototype limits.** The simulator models RC pulses, input sampling, leakage, noise and refresh. Physical results depend on leakage, capacitor tolerance, wiring and supply noise. A full-level drift can decode as another valid value. A passing test covers only the measured interval. This design still needs a bench test. The [Mega schematic](hardware/kicad/RAM64-Mega.kicad_sch) replaces the earlier UNO design for this app. The historical `RAM64.kicad_sch` is incompatible.

## Hardware verification / Verificación del hardware

Run these checks from `~/Projects/RAM64`. These commands do not upload to the board. Ejecuta las pruebas desde `~/Projects/RAM64`. Ninguna escribe en la placa.

- Run `python3 hardware/kicad/generate.py` to rebuild the Mega schematic and CSV files. Run `python3 docs/build_guides.py` with ReportLab and Poppler's `pdftoppm` to regenerate the PDFs and the embedded diagrams. Refresh the embedded files in Diamond after changes.
- Run `python3 validation/check_wiring.py` with KiCad CLI and Poppler to compare the actual schematic netlist, exported connections, firmware pins and both illustrated pin tables.
- Run `python3 validation/check_burst.py path/to/RAM64.ino.elf --objdump path/to/avr-objdump` to verify the burst timing in the compiled Mega sketch.

To refresh the panel after changing the sketch or guides, run the following from Diamond. Para actualizar el panel después de cambiar el programa o las guías, ejecuta estos comandos en Diamond.

```sh
cd ~/Projects/Diamond
python3 RAM64/mega/sync_hardware.py ~/Projects/RAM64
make test-mega
make mega
```
