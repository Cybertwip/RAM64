# RAM64/3 · Arduino Mega 2560 · 16 MHz

[English wiring and checkout](../../docs/wiring.pdf) · [Cableado y prueba en español](../../docs/wiring-es.pdf) · [A0–A15](../kicad/pinout.csv)

Upload [RAM64.ino](RAM64/RAM64.ino) to a bare Mega 2560 over USB. Use **Mega 2560 → Upload** in the app or open the sketch in Arduino IDE. Unplug USB before wiring. Use 4–16 consecutive pins from A0. Each active pin needs its own 1 kΩ series resistor and 1 µF nonpolar film capacitor to GND. No direct capacitor-to-pin connection. Select the wired count before connecting.

Carga [RAM64.ino](RAM64/RAM64.ino) en la Mega 2560 sin componentes conectados, por USB. Usa **Mega 2560 → Subir** o abre el programa en Arduino IDE. Retira el USB antes de cablear. Usa de 4 a 16 pines consecutivos desde A0. Cada pin activo necesita su propia resistencia de 1 kΩ en serie con un capacitor de película de 1 µF sin polaridad hacia GND. No conectes el capacitor directamente al pin.

## Serial protocol

Use 115200 baud, 8N1, ASCII, LF or CRLF, one command at a time. Close the panel before opening a serial monitor. Opening the port can reset the Mega. On reset all cell pins start as inputs with refresh disabled. The panel verifies the exact identity before requesting initialization. Upgrade older sketches with **Upload**. The examples below use the default 61-count spacing.

| Request | Reply and operation |
| --- | --- |
| `HELLO` | `RAM64/3 MEGA2560 RC16`. Identifies the sketch without driving any pins. RC16 is the maximum bank size. |
| `INIT 61 4` | Sets the voltage step (20–922 ADC counts) and count (4–16 cells). Zeros A0–A3, enables refresh and returns an ADC frame. When shrinking the bank, the sketch discharges the retired pins once. |
| `INIT 61` | Omitting the count selects all 16 cells. Equivalent to `INIT 61 16`. The next two examples use this setting. |
| `WRITE 0 486F6C61206D756E` | Writes eight bytes from address 0. The first byte 48 gives A0 = 8 and A1 = 4. Returns an ADC frame. |
| `WRITE 7 AB` | Writes just the last byte. Use uppercase hex pairs for up to 8 bytes at a time. Addresses start at 0 and must fit the configured capacity. |
| `TAIL 0F` | For a bank with four remaining bits, e.g. `INIT 20 4`, sets those bits to 1. The high padding bits must be zero. Returns an ADC frame. |
| `READ` | Returns `ADC`, the active step and one fresh decimal reading for each active pin in order from A0. |
| `OFF` | Stops refresh, discharges each active cell sequentially through its resistor, releases the pins and returns `OK`. |

Targets start at code 51, advance by the selected step and never exceed 973. The default 61-count step uses codes 51 through 966. The panel checks the step and exact reading count in each frame. Multiply [bits per cell](../../README.md#voltage-step-and-total-ram) by the selected count. `WRITE` addresses complete bytes. `TAIL` addresses any remaining bits. Both preserve neighboring bits by reading shared cells first. Invalid step or count returns `ERR STEP` without changing the active configuration. An invalid byte or tail write returns `ERR WRITE`.

The desktop panel compresses and decompresses [zRAM](../../README.md#zram-compressed-memory) using these physical transfers. The sketch always refreshes actual measured levels. The panel also accepts `RAM64/2 MEGA2560 RC16` for 16-cell banks and refuses smaller banks on that firmware before initialization.

The firmware applies bounded HIGH or LOW pulses through one series resistor at a time. It switches to high impedance, discards the first conversion and checks the next. It allows 24 attempts to settle within `min(7, floor(step/6))` counts. Refresh starts after a 20 ms gap when the command loop is available. It regenerates the nearest level from the current voltage. A measurement more than `min(24, floor((step-1)/2))` counts from the nearest center or a failed write disables refresh and latches `ERR A<n>` until initialization. `ERR INIT` means the bank is inactive. Malformed lines and invalid writes return errors.

Con `INIT 61 4` la placa fija el paso en 61 cuentas, pone a cero A0–A3 y activa el refresco. Se admiten pasos de 20 a 922 cuentas y de 4 a 16 celdas. Sin cantidad, `INIT 61` usa las 16. `READ` devuelve el paso y una lectura por pin activo desde A0. `TAIL` escribe los bits restantes después de los bytes completos. El panel comprime y descomprime zRAM. `ERR A<n>` indica una celda inestable y detiene el refresco. Desconecta el USB, revisa esa rama y repite la prueba. `OFF` descarga las celdas activas y deja los pines como entradas. Un error de un nivel completo puede pasar inadvertido. La memoria es experimental y volátil.
