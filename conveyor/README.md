# 컨베어 Python UI

Moebius Mega2560 쉴드의 LF 모터를 USB 시리얼로 제어합니다.
기존 `tb6612_motor.cpp`, `tb6612_motor.h`는 수정하지 않았습니다.
핀은 PWM 12, 방향 35/34, 엔코더 A/B 18/31입니다.

## 실행

1. Arduino IDE에서 `conveyor.ino`를 Arduino Mega 2560에 다시 업로드합니다. 기존 Encoder (Paul Stoffregen) 라이브러리가 필요합니다.
2. Arduino IDE 시리얼 모니터를 닫습니다.
3. 모터 전원과 엔코더 배선을 연결한 뒤 이 폴더에서 실행합니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python conveyor_ui.py
```

Windows 가상환경 활성화: `.venv\Scripts\activate`
Ubuntu에서 tkinter 또는 venv가 없다면 `sudo apt install python3-tk python3-venv`로 설치합니다.
Linux에서 포트 접근 권한 오류가 발생하면 해당 시리얼 포트의 사용자 접근 권한을 확인합니다.

포트를 선택하고 **연결**을 누르면 약 2초간 보드 시작을 기다립니다.
슬라이더로 한 방향의 PWM을 0~255 범위에서 조절합니다. **정지** 버튼은 즉시 0을 보냅니다.
표시되는 속도는 PWM 출력이며 실제 RPM이나 벨트 이동 속도는 아닙니다.
엔코더는 누적 카운트이며 보드 리셋 시 0으로 돌아갑니다. 배선과 원본 반전 설정에 따라 값이 증가하거나 감소합니다.

연결 해제와 창 종료 시 정지 명령을 보냅니다. 보드는 속도 명령이 1초간 없으면 정지합니다.
UI는 보드 응답이 2초간 없으면 연결을 해제하며, 재연결 시 속도는 0으로 시작합니다.

## 통신

115200 baud, USB Serial, 줄바꿈 LF를 사용합니다.

- PC → 보드: `S,150\n` (PWM -255~255, UI는 0~255 사용)
- 보드 → PC: `E,12345,150\n` (엔코더 누적값, 적용 PWM)
- 명령과 엔코더 정보 모두 약 0.1초 간격으로 송수신합니다.

실제 UI 표시와 모터·엔코더 동작은 연결된 보드에서 확인해야 합니다.
