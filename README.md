# RAM64 · Hola mundo (v0.3)

Una interfaz local mínima: cargar programa, ejecutar, 16 medidores de voltaje y salida de texto. El programa de demostración ya viene seleccionado. No hay dependencias de Cargo.

## Ejecutar en macOS (Apple Silicon o Intel)

```sh
cargo run --release
```

Abre http://127.0.0.1:8765 si el navegador no se abre automáticamente. Pulsa **Ejecutar** para ver `Hola mundo` y **Repetir** para volver a empezar. Al seleccionar otro archivo compatible, se ejecuta automáticamente. Los medidores muestran el voltaje del modelo Rust; no son animaciones pregrabadas. La actualización es cada ~180 ms mientras la interfaz está abierta y deliberadamente lenta para la demostración.

## Qué se ejecuta

- Apple Silicon: `programs/arm64_hola_mundo.o` (48 bytes de código máquina).
- Intel: `programs/x86_64_hola_mundo.o` (35 bytes de código máquina).
- Ambos objetos Mach-O se incluyen ya ensamblados. También están sus archivos `.bin` (código puro), `.s` y el archivo fuente Rust `hola_mundo.rs`.

La capacidad física sigue siendo 64 bits (ocho bytes, 16 capacitores de cuatro bits). Los programas son más grandes y por eso se conservan en una ROM externa. Cada ventana de código se escribe primero en los capacitores; la CPU decodifica los bytes reconstruidos por el ADC simulado. El código no se ejecuta directamente en macOS. La salida usa dos bloques, `Hola mun` y `do\n`: el programa coloca sus datos en registros, invoca el servicio virtual de consola, y el servicio escribe el bloque en los capacitores. En el siguiente ciclo lo lee mediante ADC y lo agrega a la consola. La salida no se obtiene de una cadena fija en la GUI. El búfer de salida y los registros CPU son externos a la RAM; no son memoria de trabajo direccionable por el programa.

La RAM no aumenta para almacenar los archivos y no contiene simultáneamente instrucciones y datos: usa ventanas sucesivas. La GUI muestra únicamente las celdas físicas y su decodificación.

## Compilar otro programa compatible

```sh
rustc --edition=2021 --crate-type=lib --emit=obj -C panic=abort \
  programs/hola_mundo.rs -o mi_programa.o
```

Selecciona `mi_programa.o` desde la GUI. El ejemplo usa ensamblador integrado de Rust para asegurar el subconjunto de instrucciones implementado. Para regenerar los objetos con Clang:

```sh
sh programs/build_examples.sh
```

El cargador acepta Mach-O/ELF64 relocatable sin dependencias ni relocaciones de código, o `.bin` de una arquitectura compatible. La ISA se detecta en objetos; en `.bin` se usa la del equipo, salvo prefijo `arm64` o `x86_64`. No es un emulador de sistema completo ni ejecuta aplicaciones macOS/Linux arbitrarias. La CPU tiene un subconjunto ARM64/x86-64. La llamada virtual de consola **no** es una syscall del sistema anfitrión. ABI: W0/EAX=32 bits bajos del bloque, W2/EDX=32 bits altos, W1/ECX=número de bytes (1–8). ARM64 usa `svc #0x64`; x86-64 usa `syscall`. `ret` termina la ejecución. No ejecutar esos objetos como código nativo.

## Pruebas

```sh
cargo test
cargo run --release -- test
python3 validation/check_hello.py
```

`validation/hello_results.txt` documenta la ejecución independiente de ambos binarios con el modelo capacitivo de referencia Python. Los cuatro casos pasaron: dos ejecuciones normales y dos con modificación deliberada del primer byte físico, que cambia la salida a `Xola mundo`. Los CSV contienen los voltajes de cada celda en cada paso. Se verificaron los objetos con Clang/llvm-objdump y la sintaxis JavaScript. **No se compiló ni se ejecutó el backend Rust en el entorno de generación porque rustc/cargo no estaban instalados.** Los tests de Cargo se incluyen para validar en tu equipo.

Los esquemáticos KiCad y el firmware Arduino previos están en `hardware/`, sin cambios. El circuito físico y el firmware requieren su propia validación.
