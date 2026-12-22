// Mega 2560 only. Each Ax -- 1 kOhm (or two 470 ohm in series)
// -- 0.47 or 1 uF nonpolar film -- GND.
// The resistor is mandatory for BOTH charge and discharge. No external supply.
#include <Arduino.h>
#include <string.h>

#if !defined(__AVR_ATmega2560__) || F_CPU != 16000000UL
#error "Select Arduino Mega 2560 at 16 MHz"
#endif

const uint8_t pins[] = { A0, A1, A2, A3, A4, A5, A6, A7,
                         A8, A9, A10, A11, A12, A13, A14, A15 };
const uint8_t MIN_CELLS = 4, MAX_CELLS = sizeof(pins) / sizeof(pins[0]);
uint8_t cells = 0;
const uint8_t VERIFY_RETRIES = 2;
uint32_t lastRefresh;
int8_t fault = -1;
bool faultWriting;
uint16_t faultRaw, faultGoal;
bool active = false;

// With +/-7 counts of write error, reserve two further counts before
// either edge of the read window. All targets stay inside codes 51..973.
const uint16_t LOW_CODE = 51, SPAN = 922, MIN_STEP = 20;
uint16_t spacing = 61;
uint8_t bits = 4;
uint8_t margin = 24, tolerance = 7;

void discharge(uint8_t first) {
  for (uint8_t i = first; i < cells; ++i) {
    digitalWrite(pins[i], LOW);
    pinMode(pins[i], OUTPUT);
    delay(7);
    pinMode(pins[i], INPUT);
  }
}

bool configure(const char *arg) {
  uint16_t step = 0;
  while (*arg >= '0' && *arg <= '9') {
    step = step * 10 + (*arg++ - '0');
    if (step > SPAN) return false;
  }
  if (step < MIN_STEP) return false;
  uint8_t count = MAX_CELLS; // INIT <step> retains the full-bank default
  if (*arg) {
    if (*arg++ != ' ') return false;
    count = 0;
    for (; *arg; ++arg) {
      if (*arg < '0' || *arg > '9') return false;
      count = count * 10 + (*arg - '0');
      if (count > MAX_CELLS) return false;
    }
    if (count < MIN_CELLS) return false;
  }
  // Validate both fields before touching any pins. Retire old cells once.
  discharge(count);
  cells = count;
  spacing = step;
  bits = 0;
  for (uint16_t levels = 1 + SPAN / step; levels > 1; levels >>= 1) ++bits;
  tolerance = step >= 42 ? 7 : step / 6;
  margin = step >= 49 ? 24 : (step - 1) / 2;
  return true;
}

uint16_t target(uint8_t value) {
  return LOW_CODE + spacing * value;
}

uint8_t decode(uint16_t adc) {
  if (adc <= LOW_CODE) return 0;
  uint8_t highest = (1U << bits) - 1;
  if (adc >= target(highest)) return highest;
  return (adc - LOW_CODE + spacing / 2) / spacing;
}

uint16_t measure(uint8_t i) {
  const uint8_t pin = pins[i];
  analogRead(pin); // discard the first conversion after channel changes
  // Median of three. A single spike must not decide which level to regenerate.
  const uint16_t a = analogRead(pin);
  const uint16_t b = analogRead(pin);
  const uint16_t c = analogRead(pin);
  const uint16_t lo = a < b ? a : b;
  const uint16_t hi = a > b ? a : b;
  return c < lo ? lo : (c > hi ? hi : c);
}

bool cellFault(uint8_t i, bool writing, uint16_t raw, uint16_t goal) {
  fault = i;
  faultWriting = writing;
  faultRaw = raw;
  faultGoal = goal;
  active = false;
  return false;
}

// Only one pin drives at a time. Return to high impedance before every measurement.
// Use the observed distance to the driving rail for the next RC pulse.
bool writeCell(uint8_t i, uint8_t value, int raw) {
  const int goal = target(value);
  uint8_t pin = pins[i];
  uint32_t scaleUs = 900;
  int previousError = 0;
  for (uint8_t pulses = 0; ; ++pulses) {
    int error = goal - raw;
    if (abs(error) <= tolerance) return true;
    if (pulses == 24) return cellFault(i, true, raw, goal);
    // A fast cell can oscillate around the target with the 1 uF timing.
    // After crossing it, use a scale just below the nominal 442 us RC
    // of two 470 ohm resistors in series and 0.47 uF.
    if (pulses && (previousError > 0) != (error > 0)) scaleUs = 380;
    previousError = error;
    int headroom = error > 0 ? 1024 - raw : raw;
    uint16_t us = scaleUs * abs(error) / headroom;
    digitalWrite(pin, error > 0 ? HIGH : LOW);
    pinMode(pin, OUTPUT);
    // Allow for the AVR pinMode overhead on very short pulses.
    if (us > 4) delayMicroseconds(us - 4);
    pinMode(pin, INPUT); // also clears the pull-up on Arduino AVR
    raw = measure(i);
  }
}

bool readCell(uint8_t i, uint16_t &raw) {
  raw = measure(i);
  uint16_t goal = target(decode(raw));
  if (abs(int(raw) - int(goal)) <= margin) return true;
  return cellFault(i, false, raw, goal);
}

void refresh() {
  // Regenerate only from the charge measured now. No stored copy of the word.
  for (uint8_t i = 0; i < cells; ++i) {
    uint16_t raw;
    if (!readCell(i, raw) || !writeCell(i, decode(raw), raw)) return;
  }
  lastRefresh = millis();
}

void reportFault() {
  if (fault < 0) Serial.println(F("ERR INIT"));
  else {
    Serial.print(F("ERR A"));
    Serial.print(int(fault));
    Serial.print(faultWriting ? F(" WRITE ") : F(" READ "));
    Serial.print(faultRaw);
    Serial.print(' ');
    Serial.println(faultGoal);
  }
}

// Only the cells just written have known targets. After a correction, rescan
// the whole bank so the response never includes pre-correction measurements.
void sample(uint8_t first, uint8_t end, const uint8_t *written) {
  uint16_t adc[MAX_CELLS];
  for (uint8_t pass = 0; ; ++pass) {
    bool corrected = false;
    for (uint8_t i = 0; i < cells; ++i) {
      if (i < first || i >= end) {
        if (!readCell(i, adc[i])) return reportFault();
        continue;
      }
      adc[i] = measure(i);
      const uint16_t goal = target(written[i]);
      // Leave at least two counts of headroom inside the read window.
      if (abs(int(adc[i]) - int(goal)) <= margin - 2) continue;
      if (pass == VERIFY_RETRIES) {
        cellFault(i, true, adc[i], goal);
        return reportFault();
      }
      if (!writeCell(i, written[i], adc[i])) return reportFault();
      corrected = true;
    }
    if (!corrected) break;
  }
  Serial.print(F("ADC "));
  Serial.print(spacing);
  for (uint8_t i = 0; i < cells; ++i) {
    Serial.print(' ');
    Serial.print(adc[i]);
  }
  Serial.println();
}

int8_t nibble(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

void command(const char *line) {
  if (!strcmp(line, "HELLO")) {
    Serial.println(F("RAM64/3 MEGA2560 RC16"));
  } else if (!strcmp(line, "OFF")) {
    active = false;
    discharge(0);
    cells = 0;
    Serial.println(F("OK"));
  } else if (!strncmp(line, "INIT ", 5)) {
    if (!configure(line + 5)) {
      Serial.println(F("ERR STEP"));
      return;
    }
    fault = -1;
    const uint8_t zeros[MAX_CELLS] = {};
    for (uint8_t i = 0; i < cells; ++i) {
      if (!writeCell(i, 0, measure(i))) return reportFault();
    }
    active = true;
    lastRefresh = millis();
    sample(0, cells, zeros);
  } else if (!active) {
    reportFault();
  } else if (!strcmp(line, "READ")) {
    sample(0, 0, nullptr);
  } else if (!strncmp(line, "TAIL ", 5) ||
             (!strncmp(line, "WRITE ", 6) && line[6] >= '0' && line[6] <= '9' && line[7] == ' ')) {
    // Validate the whole byte range before any output. A byte boundary can
    // split a cell. Preserve its other bits from a fresh ADC conversion.
    const bool tail = line[0] == 'T';
    const uint8_t total = cells * bits;
    uint8_t address = tail ? total / 8 : line[6] - '0';
    const char *data = line + (tail ? 5 : 8);
    size_t n = strlen(data);
    bool valid = tail ? n == 2 && total % 8 != 0
                      : n > 0 && n <= 16 && !(n & 1) && address + n/2 <= total/8;
    for (size_t k = 0; k < n; ++k) valid &= nibble(data[k]) >= 0;
    if (valid && tail) {
      valid = (nibble(data[0]) * 16 + nibble(data[1])) < (1 << (total % 8));
    }
    if (!valid) {
      Serial.println(F("ERR WRITE"));
      return;
    }
    uint8_t first = 8 * address;
    uint8_t end = tail ? total : first + n * 4;
    const uint8_t firstCell = first / bits, endCell = (end + bits - 1) / bits;
    uint8_t written[MAX_CELLS];
    for (uint8_t i = firstCell; i < endCell; ++i) {
      uint8_t value = 0;
      if (i * bits < first || (i + 1) * bits > end) {
        uint16_t raw;
        if (!readCell(i, raw)) return reportFault();
        value = decode(raw);
      }
      for (uint8_t k = 0; k < bits; ++k) {
        uint8_t pos = i * bits + k;
        if (pos < first || pos >= end) continue;
        uint8_t j = pos - first;
        uint8_t digit = nibble(data[(j / 4) ^ 1]);
        value = (value & ~(1U << k)) | (((digit >> (j % 4)) & 1U) << k);
      }
      written[i] = value;
    }
    for (uint8_t i = firstCell; i < endCell; ++i) {
      if (!writeCell(i, written[i], measure(i))) return reportFault();
    }
    sample(firstCell, endCell, written);
  } else {
    Serial.println(F("ERR COMMAND"));
  }
}

void setup() {
  for (uint8_t pin : pins) pinMode(pin, INPUT);
  DIDR0 = 0xff; // disable digital input buffers for intermediate analog voltages
  DIDR2 = 0xff;
  analogReference(DEFAULT);
  Serial.begin(115200);
}

void loop() {
  // Five-bit cells have the narrowest windows (as little as +/-9 counts).
  const uint8_t gapMs = bits == 5 ? 5 : 20;
  if (active && millis() - lastRefresh >= gapMs) refresh();
  static char line[32];
  static uint8_t len = 0;
  static bool invalid = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      if (len && line[len - 1] == '\r') --len;
      line[len] = 0;
      if (invalid) Serial.println(F("ERR LINE"));
      else command(line);
      invalid = false;
      len = 0;
      break;
    }
    if (len >= sizeof(line) - 1 || c == 0) invalid = true;
    else line[len++] = c;
  }
}
