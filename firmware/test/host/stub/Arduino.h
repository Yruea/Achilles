// Minimal Arduino-ESP32 surface so src/main.cpp can be type-checked on the
// host (make -C firmware/test/host syntax). Not a simulator.
#pragma once
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#define ESP_ARDUINO_VERSION_MAJOR 3
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define SERIAL_8N1 0
enum { ADC_11db = 3 };
void pinMode(int, int);
void digitalWrite(int, int);
int digitalRead(int);
uint32_t millis();
void ledcAttach(int, uint32_t, uint32_t);
void ledcWrite(int, uint32_t);
void analogReadResolution(int);
void analogSetPinAttenuation(int, int);
uint32_t analogReadMilliVolts(int);
struct HardwareSerial {
    explicit HardwareSerial(int) {}
    void begin(uint32_t, int = 0, int = -1, int = -1) {}
    int available() { return 0; }
    int read() { return -1; }
    size_t write(const uint8_t*, size_t n) { return n; }
};
extern HardwareSerial Serial;
