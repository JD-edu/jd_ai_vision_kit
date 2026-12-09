"""Conveyor USB serial control (Mega2560, 115200 baud)."""
import time
import tkinter as tk
from tkinter import ttk

import serial
from serial.tools import list_ports


class ConveyorUI:
    def __init__(self, root):
        self.root = root
        self.link = None
        self.buffer = bytearray()
        self.ready = self.received = self.sent = 0
        root.title("컨베어 제어")
        root.geometry("540x360")
        root.protocol("WM_DELETE_WINDOW", self.close)
        panel = ttk.Frame(root, padding=20)
        panel.pack(fill="both", expand=True)
        row = ttk.Frame(panel)
        row.pack(fill="x")
        self.port = ttk.Combobox(row, width=22)
        self.port.pack(side="left")
        ttk.Button(row, text="포트 새로고침", command=self.refresh).pack(side="left", padx=5)
        self.connect = ttk.Button(row, text="연결", command=self.toggle)
        self.connect.pack(side="left")
        self.status = tk.StringVar(value="포트를 선택하고 연결하세요.")
        ttk.Label(panel, textvariable=self.status).pack(anchor="w", pady=15)
        ttk.Label(panel, text="속도 PWM (0~255)").pack(anchor="w")
        self.slider = tk.Scale(panel, from_=0, to=255, orient="horizontal", state="disabled")
        self.slider.pack(fill="x")
        self.stop_button = ttk.Button(panel, text="정지", command=self.stop, state="disabled")
        self.stop_button.pack(fill="x", pady=10)
        self.encoder = tk.StringVar(value="엔코더 누적값: —")
        self.pwm = tk.StringVar(value="보드 PWM: —")
        ttk.Label(panel, textvariable=self.encoder, font=("", 18)).pack(anchor="w", pady=10)
        ttk.Label(panel, textvariable=self.pwm).pack(anchor="w")
        self.refresh()
        root.after(20, self.poll)

    def refresh(self):
        ports = [p.device for p in list_ports.comports()]
        self.port["values"] = ports
        if ports and not self.port.get():
            self.port.set(ports[0])

    def toggle(self):
        if self.link:
            self.disconnect()
            return
        try:
            self.link = serial.Serial(self.port.get(), 115200, timeout=0, write_timeout=0.1)
        except (serial.SerialException, OSError, ValueError) as exc:
            self.status.set(f"연결 실패: {exc}")
            return
        self.buffer.clear()
        self.slider.set(0)
        # Opening a Mega2560 serial port commonly resets the board.
        self.ready = time.monotonic() + 2
        self.received = self.ready
        self.sent = 0
        self.connect.configure(text="연결 해제")
        self.port.configure(state="disabled")
        self.status.set("보드 시작 대기 중…")

    def send(self, pwm):
        data = f"S,{pwm}\n".encode("ascii")
        if self.link.write(data) != len(data):
            raise serial.SerialException("명령 전송 실패")

    def stop(self):
        self.slider.set(0)
        if self.link:
            try:
                self.send(0)
            except (serial.SerialException, OSError) as exc:
                self.disconnect(f"통신 오류: {exc}")

    def disconnect(self, message="연결 해제됨"):
        if self.link:
            try:
                self.send(0)
            except (serial.SerialException, OSError):
                pass
            try:
                self.link.close()
            except (serial.SerialException, OSError):
                pass
        self.link = None
        self.slider.set(0)
        self.slider.configure(state="disabled")
        self.stop_button.configure(state="disabled")
        self.connect.configure(text="연결")
        self.port.configure(state="normal")
        self.encoder.set("엔코더 누적값: —")
        self.pwm.set("보드 PWM: —")
        self.status.set(message)

    def poll(self):
        try:
            if self.link:
                now = time.monotonic()
                self.buffer.extend(self.link.read(4096))
                while b"\n" in self.buffer:
                    line, _, rest = self.buffer.partition(b"\n")
                    self.buffer = bytearray(rest)
                    fields = line.strip().split(b",")
                    if len(fields) == 3 and fields[0] == b"E":
                        try:
                            count, pwm = int(fields[1]), int(fields[2])
                        except ValueError:
                            continue
                        self.encoder.set(f"엔코더 누적값: {count:,}")
                        self.pwm.set(f"보드 PWM: {pwm}")
                        self.received = now
                if len(self.buffer) > 4096:
                    self.buffer.clear()
                if now >= self.ready:
                    if now - self.received > 2:
                        self.disconnect("보드 응답 없음: 연결과 펌웨어를 확인하세요.")
                    else:
                        self.slider.configure(state="normal")
                        self.stop_button.configure(state="normal")
                        self.status.set("연결됨 · 엔코더 수신 중")
                        if now - self.sent >= 0.1:
                            self.send(self.slider.get())
                            self.sent = now
        except (serial.SerialException, OSError) as exc:
            self.disconnect(f"통신 오류: {exc}")
        finally:
            self.root.after(20, self.poll)

    def close(self):
        self.disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    ConveyorUI(root)
    root.mainloop()
