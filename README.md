# RAM64 — memoria de carga multinivel (prototipo 0.1)

Simulador Python 3.10+ (sin paquetes pip), CPU de 8 bits con 64 bits de RAM, CLI, FIFO binaria, esquema KiCad 8 editable y firmware Arduino UNO de referencia. **No se ha fabricado ni medido la tarjeta.** El banco físico de referencia es de 16 celdas; 8 y 7 son configuraciones de simulación que requieren conversores y caracterización adicionales.

## Ejecutar en macOS, Linux o Windows

```sh
python3 ram64.py gui
python3 ram64.py demo
python3 ram64.py cli < examples/demo.ram
printf 'Hola RAM64\n' | python3 ram64.py pipe
python3 ram64.py pipe < entrada.bin > salida.bin
cmp entrada.bin salida.bin
python3 -m unittest discover -s tests -v
```

En macOS, si falta Tk, instale Python de python.org con Tk o el paquete python-tk de la misma versión de Python de Homebrew. En Linux puede requerir `python3-tk`. El modo CLI y pipe no requieren interfaz gráfica. `--realtime` sincroniza aproximadamente el CLI/demo a tiempo de pared. El GUI actualiza la simulación con reloj monotónico y permite pausarla y acelerar (la ejecución de una operación eléctrica se modela como un evento atómico; no es un simulador de tiempo real duro). El pipe usa bloques de hasta 8 bytes y no aplica espera de reloj de pared.

## Configuraciones

```sh
python3 ram64.py gui --bits 8 --adc-bits 12 --dac-bits 12
python3 ram64.py demo --bits 10 --adc-bits 16 --dac-bits 16 --noise-mv 0.1 --leakage-na 0.2 --refresh-s 0.15
python3 ram64.py gui --refresh-s 0 --leakage-na 100
```

El primer perfil usa 16 capacitores de almacenamiento, 16 niveles (0.25 a 4.75 V, paso 300 mV), y 4 bits por celda. 8 celdas almacenan 8 bits/celda (256 niveles, 17.65 mV); 7 celdas almacenan 10 bits/celda (1024 niveles, 4.40 mV), 6 posiciones sin utilizar. No existe mínimo práctico absoluto sin fijar ruido, retención y convertidores; el máximo configurable de este prototipo es 10 bits/celda. La tensión nominal de 18 V es un límite del capacitor, no la tensión de trabajo. Se proponen capacitores de película 1 µF / 25 V (o 18 V si existen y sus características son apropiadas); alimentar únicamente a 5 V. No es RAM estática ni no volátil.

Modelo: V(D)=Vmin + D*(Vmax−Vmin)/(2^b−1). Umbral entre niveles adyacentes a mitad de camino. El ADC tiene 2^N códigos; el DAC aproxima el voltaje en incrementos VDD/2^N. La fuga se modela como I constante más aislamiento paralelo R: dV/dt=−V/(RC)−I/C. La escritura usa una aproximación exponencial RC. La lectura incluye reparto de carga con el bus, inyección aleatoria de carga, offset, ruido gaussiano y cuantización. El refresco lee y vuelve a escribir, no restaura un valor digital original. El parámetro `refresh_s` es el tiempo de reposo entre barridos (se suma la duración del barrido). Las barras del GUI son una sonda ideal, sin perturbar la carga; READ, CPU, POP y DEQ sí leen mediante el ADC simulado. Los datos únicamente se almacenan en los voltajes; contadores, mapa, registros de CPU y punteros de pila/FIFO son metadatos digitales del controlador. No se modelan todas las no idealidades: temperatura, tolerancia de C, INL/DNL, deriva de VDD, diafonía, distribución de fugas, absorción dieléctrica y carga real de ADC requieren mediciones. Los perfiles optimistas no prueban viabilidad física.

### CLI / instrucciones

- `WORD 0x0123456789ABCDEF`, `WORD`: escritura/lectura de palabra 64 bits.
- `WRITE <bit_inicial> <ancho> <valor>` / `READ <bit_inicial> <ancho>`: 0..63, LSB primero. `BIT 7 1` / `GET 7` para un bit. Preserva los demás bits por lectura/modificación/escritura.
- `MAP 0 15 2`: mueve el bit lógico 0 a celda de índice 15 (C16) y slot 2. Si está ocupado, intercambia los bits conservando sus datos por lecturas y escrituras reales. El mapa inicial es `celda=bit//b`, `slot=bit%b`.
- `PUSH 0xA5` / `POP`: pila LIFO por defecto de 8 bits por operación; opcional `PUSH 5 3` y `POP 3`. `ENQ 65` / `DEQ`: FIFO circular de bytes. No mezclar pila y FIFO sin vaciar. Las escrituras directas comparten el mismo espacio y pueden sobrescribir datos de pila o programa.
- `WAIT 2`, `REFRESH`, `DUMP`, `ASSERT 0 64 0x...`.
- `CPU`: programa de ejemplo de 8 bytes (`10 07 20 05 30 07 FF 00`). Op 10 LDI, 20 ADDI, 30 STORE, 40 LOAD, 50 XORI; FF HALT. Cada instrucción se obtiene desde la RAM analógica (incluyendo el operando); la última posición (byte 7) contiene 12 al terminar. En GUI se puede ejecutar paso por paso. Los registros A, PC y el estado HALT pertenecen a la CPU externa. Programa y datos comparten los 64 bits, no se agrega RAM oculta.

## Resultados reproducibles

`examples/demo_result.txt`, `examples/cli_result.txt` y `examples/benchmark.csv` contienen resultados reales de Python. El benchmark realiza 100 palabras pseudoaleatorias independientes, con 2 s de retención y refresco habilitado; 6400 bits leídos por perfil. Las pruebas unitarias cubren mapa, slots libres, lectura/escritura, CPU, FIFO binaria, pila, refresco y pérdida sin refresco. No son mediciones eléctricas. Para regenerar el benchmark, ejecute `python3 benchmark.py`.

## KiCad / hardware

Abra `kicad/RAM64.kicad_sch` en el editor de esquemas de KiCad 8 o posterior. El archivo incluye símbolos embebidos, y `RAM64.kicad_sym` + `sym-lib-table` permiten editarlos; `connections.csv` es la tabla pin-a-pin independiente. `generate.py` regenera el esquema (UUID nuevos). Es un esquemático de referencia editable, no PCB ni Gerbers. La sintaxis estructural y la conectividad se han revisado por script; no hay KiCad CLI instalado en el entorno de generación y falta la verificación de apertura/ERC en KiCad real. Revisar también huellas con los encapsulados exactos adquiridos (en especial C1–C16), calibrar, y prototipar una sola celda antes de poblar el banco completo.

| Referencia | Componente | Función |
|---|---|---|
| U1 | MCP4726 SOT-23-6 | DAC de 12 bits con referencia VDD |
| U2 | TMUX1101 SOT-23-5 | Interruptor de escritura activo alto |
| U3 | ADG706 TSSOP-28 | MUX 16:1 de baja fuga, EN activo alto |
| U4 | MCP6002 SOIC-8 | Seguidor A para ADC, seguidor B para manejar carga del DAC y desacoplarla |
| C1–C16 | 1 µF película ≥18 V | 16 celdas independientes |
| C17–C20 | 100 nF | Desacoplo junto a cada IC |
| C21 | 10 µF | Desacoplo general |
| R1 | 1 kΩ | Limitar corriente de carga/descarga (hasta ~4.5 mA inicialmente) |
| R2–R3 | 100 kΩ | Pull-down EN y WR durante arranque |
| R4–R5 | 4.7 kΩ | Pull-up I2C |
| J1 | Arnés 11 pines | Arduino UNO externo (no shield) |

Se contabilizan 16 capacitores de memoria y 5 de alimentación (21 en el esquema, sin contar los del UNO). El MCP6002 contiene los dos seguidores, por eso sustituye al MCP6001 individual de un diagrama conceptual. La escritura RC de 10 ms a 1 kΩ/1 µF es nominal, ajustar según carga y medición. EN se mantiene bajo cuando se cambia dirección; WR=0 durante lectura; activar WR y EN durante escritura y desactivar primero EN. Alimentación común regulada de 5 V; ADC usa AVCC, DAC VDD; las referencias son ratiométricas idealmente. No usar un rectificador de silicio como selector directo de niveles: su caída y fuga dependen de corriente y temperatura. Para el banco, preferir película de alta resistencia de aislamiento. Mantener las pistas cortas, limpias, sin residuos, con guardas si procede. No medir nodos con instrumento de 1 MΩ: alteraría la retención; usar el buffer de lectura. Antes de fabricación validar tiempos, fuga máxima y offset en temperatura, INL/DNL, estabilidad de seguidores, capacidad de suministro, footprints y ERC. La resolución nominal de un ADC no equivale a ENOB. Un refresco defectuoso propaga errores; agregar CRC/ECC implicaría reducir capacidad útil o añadir almacenamiento.

### Referencias de componentes
- ADG706: https://www.analog.com/en/products/adg706.html
- TMUX1101: https://www.ti.com/product/TMUX1101
- MCP4726: https://ww1.microchip.com/downloads/en/DeviceDoc/22272C.pdf
- MCP6002: https://www.microchip.com/en-us/product/MCP6002
- Arduino UNO: https://docs.arduino.cc/hardware/uno-rev3/
