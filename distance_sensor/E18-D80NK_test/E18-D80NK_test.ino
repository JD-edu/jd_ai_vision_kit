const int SENSOR_PIN = 7;
const int LED_PIN = 13; // 아두이노 우노 내장 LED

void setup() {
  Serial.begin(115200);

  // NPN 오픈 컬렉터 출력이므로 내부 풀업 활성화 필수
  pinMode(SENSOR_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);

  Serial.println("E18-D80NK Sensor Test Started");
}

void loop() {
  // 센서 상태 읽기 (감지 시 LOW, 미감지 시 HIGH)
  int sensorState = digitalRead(SENSOR_PIN);

  if (sensorState != LOW) {
    // 물체가 감지되었을 때
    digitalWrite(LED_PIN, HIGH);
    Serial.println("Obstacle Detected! (LOW)");
  } else {
    // 물체가 없을 때
    digitalWrite(LED_PIN, LOW);
    Serial.println("Clear (HIGH)");
  }

  delay(100); // 100ms 간격으로 확인
}