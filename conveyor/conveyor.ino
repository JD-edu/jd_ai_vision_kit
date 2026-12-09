#include "tb6612_motor.h"

// Moebius Mega2560 shield: original LF motor channel.
// Encoder A, Encoder B, encoder reversed, PWM, direction 1, direction 2
SPDMotor motor(18, 31, true, 12, 35, 34);

char command[16];
byte length = 0;
bool overflow = false;
unsigned long lastCommand = 0, lastReport = 0;

void setup() {
  motor.speed(0);
  Serial.begin(115200);
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      command[length] = '\0';
      if (!overflow && length > 2 && command[0] == 'S' && command[1] == ',') {
        char *end;
        long pwm = strtol(command + 2, &end, 10);
        if (end != command + 2 && *end == '\0' && pwm >= -255 && pwm <= 255) {
          motor.speed((int)pwm);
          lastCommand = millis();
        }
      }
      length = 0;
      overflow = false;
    } else if (c != '\r') {
      if (length < sizeof(command) - 1) command[length++] = c;
      else overflow = true;
    }
  }
  unsigned long now = millis();
  // Stop if commands stop arriving (USB unplugged, UI closed, etc.).
  if (now - lastCommand >= 1000) motor.speed(0);
  if (now - lastReport >= 100) {
    lastReport = now;
    Serial.print("E,");
    Serial.print(motor.getEncoderPosition());
    Serial.print(',');
    Serial.println(motor.getSpeed());
  }
}
