# RAM64 LAB v0.2 — ejecución de código máquina real

Laboratorio de RAM capacitiva multinivel con backend Rust sin crates externos, interfaz gráfica local en navegador y simulador de un subconjunto real de las ISA ARM64/AArch64 y x86-64. No es una CPU virtual de opcodes inventados. Se conserva la tarjeta KiCad de 16 capacitores de almacenamiento de la v0.1 (hardware/), sin cambios de circuito ni nueva validación ERC.

## Abrir en macOS

Requiere Rust estable (rustc >= 1.74) y Cargo. Desde la carpeta que contiene Cargo.toml:

```sh
cargo run --release
```

Abre http://127.0.0.1:8765 si no se abre automáticamente. El servidor escucha exclusivamente en loopback. Ctrl+C lo detiene. Funciona sin npm, Python ni dependencias Cargo; la GUI está embebida en el ejecutable.

Si no tienes Rust instalado, puedes usar rustup desde https://rustup.rs/ o `brew install rust`. Para probar localmente:

```sh
cargo test
cargo run --release -- test
```

## Seleccionar un programa

1. Selecciona arquitectura ARM64 (Apple Silicon) o x86-64 (Intel), o usa un objeto `.o` que detecta automáticamente la arquitectura.
2. Selecciona el modo de memoria. Usa **Cargar ejemplo** o **Cargar archivo**.
3. Pulsa Ejecutar o Paso / fase. Puedes editar ruido, fuga, resolución, niveles, posición física de cada bit y frecuencia de refresco.
4. Observa los ocho bytes de RAM, voltajes por capacitor, PC, registros, operaciones ADC/DAC y trazas. El valor visual de RAM es una sonda ideal (sin efectos); los accesos CPU usan ADC con ruido y cuantización. El botón Bit=0/1 altera efectivamente la RAM, incluso el código residente. La CPU se detiene si un opcode no está implementado o si se sale de RAM.

### Tres modos, no equivalentes

| Modo | RAM física | Origen de instrucciones |
| --- | --- | --- |
| Residente | 8 bytes unificados (incluyen el programa) | Se carga una vez, después se lee exclusivamente por ADC desde la RAM. El archivo se conserva sólo para reset y metadatos. |
| Streaming | 8 bytes compartidos | ROM externa contiene el archivo. Cada fase STAGE copia hasta 8 bytes (4 en ARM64); la fase EXEC reconstruye la instrucción desde los voltajes. Próxima ventana sobrescribe la RAM, incluyendo datos previos. |
| ROM + RAM64 | 8 bytes de datos persistentes | Código externo de sólo lectura; LOAD/STORE acceden realmente a los capacitores. |

Los registros del procesador, el contador de programa, el mapa de bits, la ROM externa y el estado eléctrico son independientes; no se contabilizan como RAM de datos. La RAM no guarda una copia digital permanente de los datos. Un programa de 8 bytes puede cargar/ejecutar código, pero no necesariamente tiene espacio libre para datos. Un programa mayor requiere ROM/streaming. La ROM se limita a 64 KiB. No se ejecutan binarios en el procesador del host. La simulación es educativa, no ABI ni SO completos: RET se interpreta como fin de programa, sin pila de retorno, registros inician en cero, no hay flags, syscalls, bibliotecas dinámicas, stack normal, SIMD ni llamadas. Instrucciones x86 >8 bytes se rechazan. No se debe usar una aplicación macOS, ELF ejecutable ni PE de Windows directamente.

## Compila TU programa de Rust

En `programs/return42.rs` hay un programa Rust real, autónomo, sin sistema operativo:

```sh
rustc --crate-type lib --emit=obj -C opt-level=3 -C panic=abort programs/return42.rs -o mi_programa.o
file mi_programa.o
```

Elige `mi_programa.o` en la GUI, modo Residente. El compilador suele generar MOV + RET (ARM64 8 bytes, x86-64 6 bytes); la longitud concreta depende de la versión y flags. Si es mayor selecciona Streaming. La ISA de la función compilada tiene que pertenecer al subconjunto implementado.

El archivo `programs/data.rs` es una prueba adicional experimental de LOAD/STORE a un puntero. En el simulador el argumento apunta al byte 0 (registros inicializados a cero). **Nunca ejecutes esa función con un puntero nulo en un sistema operativo real.** Puede producir instrucciones distintas según el compilador; usa el ejemplo preensamblado `*_data.o` para una secuencia conocida.

Los objetos Mach-O 64 y ELF64 relocatables extraen `__TEXT,__text` / `.text.ram64_program` o `.text`, si no tienen relocaciones sobre esa sección. Entrada = byte 0 de la sección. Para otros formatos extrae tú mismo un `.bin` raw que contenga una sola rutina autónoma. La detección de arquitectura de raw usa el selector. No se incluyen headers ni se confunde el tamaño del objeto con el del código.

## Ejemplos de código máquina auténticos

Se incluyen fuente ensamblador, objeto Mach-O y bytes raw de cada programa, generados por Clang y llvm-objcopy y desensamblados con llvm-objdump (ver programs/disassembly.txt).

| Programa | ARM64 | x86-64 | Modo | Resultado esperado |
| --- | ---: | ---: | --- | --- |
| return42 | 8 B | 6 B | Residente | X0/RAX=42 |
| arithmetic | 12 B | 9 B | Streaming | X0/RAX=12 |
| data | 24 B | 17 B | ROM + RAM64 | X0/RAX=12; X2/RDX=12; RAM=0x000000000000000C |

Subconjunto ARM64: MOVZ/MOVK, MOV reg (alias ORR sin desplazamiento), ADD/SUB inmediatos y registro sin desplazamiento, LDR/STR unsigned offset de 32/64 bits, B, CBZ/CBNZ, NOP, RET X30. x86-64: MOV inmediatos de 32 bits y C7 sign-extended, MOV reg/mem con ModRM básico (sin SIB/RIP-relative), ADD/SUB/XOR en registros, JMP rel8/rel32, NOP y RET. Flags no simulados. No se pretende compatibilidad general con el código que emite cualquier compilador. El simulador rechaza instrucciones desconocidas.

## Pipe de datos (Rust)

```sh
cargo build --release
printf 'Hola RAM64\n' | target/release/ram64-lab pipe
cat entrada.bin | target/release/ram64-lab pipe > salida.bin
cmp entrada.bin salida.bin
```

El pipe pasa bloques de hasta ocho bytes por el mismo banco analógico sin guardar una copia digital persistente de la RAM. El modo pipe es CLI separado de la GUI. Su stdout es binario.

## Modelo y límites físicos

Por defecto: 16 capacitores de 1 µF, 4 bits/celda, niveles 0.25–4.75 V, ADC 10/DAC 12 bits. Capacidad lógica 64 bits. Configurable hasta 7 capacitores / 10 bits por celda (70 posiciones, 64 mapeadas); este perfil idealizado usa ADC/DAC 16 bits, 0.1 mV de ruido, 0.2 nA de fuga y 150 ms entre barridos, no está demostrado físicamente. El KiCad sigue siendo el prototipo de 16 celdas; siete celdas con 10 bits/celda requieren cambiar hardware de conversión. El modelo incluye fuga RC de 10 GΩ, fuga constante, ruido normal, asentamiento de 10 ms, lectura de 0.4 ms, carga del bus 50 pF, inyección de 1 pC, refresco a partir del ADC. Tiempo del modelo = tiempo de inactividad/polling más duración simulada de operaciones; no es una medición de velocidad física. El refresco se procesa al recibir peticiones, incluso si la CPU está pausada; cerrar la pestaña detiene el avance visible y al regresar se recupera el tiempo transcurrido (hasta límite de refrescos). El control de velocidad regula fases GUI, no reloj de hardware. Si hay errores de lectura, el refresco conserva el valor erróneo; no existe ECC ni restauración automática desde un shadow digital.

## Estado de validación

- Se generaron realmente los seis programas ARM64/x86-64 con Clang y se comprobó su desensamblado.
- Se verificó la sintaxis JavaScript de la GUI con `node --check`.
- `validation/check_samples.py` ejecuta independientemente los seis binarios con el modelo capacitivo Python previo; resultados en `validation/reference_results.txt`. Es una prueba de concepto de las instrucciones y del modelo, **no** de la implementación Rust.
- No había `rustc` ni `cargo` en el entorno de entrega y no fue posible instalar el toolchain. El backend Rust y la integración HTTP/GUI quedan pendientes de compilar y ejecutar en tu Mac. Se incluyen pruebas Rust para verificar los seis casos, el límite físico, el remapeo y la carga de objetos.
- Hardware conservado de v0.1: no se ha realizado un nuevo ERC ni prueba física. No hay PCB ruteada.
