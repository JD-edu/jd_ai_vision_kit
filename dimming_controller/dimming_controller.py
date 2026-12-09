"""DPM3-4C072W serial protocol and four-channel desktop controller."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
from functools import reduce
from operator import xor


def frame(command, channel, value=0):
    if command not in "123456" or len(command) != 1:
        raise ValueError("지원하지 않는 명령")
    if channel not in range(1, 5) or not 0 <= value <= 999:
        raise ValueError("채널은 1~4, 값은 0~999여야 합니다")
    return checked(f"${command}{channel}{value:03X}")


def checked(body):
    data = body.encode("ascii")
    return data + f"{reduce(xor, data, 0):02X}".encode("ascii")


def parse_brightness(data, channel):
    if len(data) != 8 or data[:3] != f"$4{channel}".encode():
        raise ValueError(f"잘못된 밝기 응답: {data!r}")
    if checked(data[:6].decode()) != data.upper():
        raise ValueError("응답 체크섬 오류")
    value = int(data[3:6], 16)
    if not 0 <= value <= 999:
        raise ValueError("응답 밝기 범위 오류")
    return value


class SerialWorker(threading.Thread):
    """Only this thread owns the serial port; GUI updates use an event queue."""
    def __init__(self):
        super().__init__(daemon=True)
        self.jobs = queue.Queue()
        self.events = queue.Queue()
        self.port = None
        self.start()

    def run(self):
        while True:
            job, args = self.jobs.get()
            try:
                if job == "connect":
                    import serial
                    self.port = serial.Serial(args[0], 9600, bytesize=8,
                                              parity="N", stopbits=1,
                                              timeout=0.1, write_timeout=1)
                    self.events.put(("connected", None))
                elif job in ("disconnect", "quit"):
                    if self.port:
                        self.port.close()
                    self.port = None
                    self.events.put(("disconnected", None))
                    if job == "quit":
                        return
                elif job == "send":
                    packet, channel = args
                    if self.port is None:
                        raise RuntimeError("먼저 시리얼 포트를 연결하세요")
                    self.port.reset_input_buffer()
                    self.port.write(packet)  # Exactly 8 bytes; no CR/LF.
                    self.port.flush()
                    expected = 8 if channel is not None else 1
                    response = bytearray()
                    deadline = time.monotonic() + 1.0
                    while len(response) < expected and time.monotonic() < deadline:
                        response.extend(self.port.read(expected - len(response)))
                        if response[:1] == b"&":
                            raise RuntimeError("컨트롤러가 명령을 거부했습니다 (&)")
                    data = bytes(response)
                    self.events.put(("log", f"TX {packet.decode()} → RX {data!r}"))
                    if channel is not None:
                        value = parse_brightness(data, channel)
                        self.events.put(("brightness", (channel, value)))
                    elif data != b"$":
                        raise RuntimeError(f"ACK($) 응답 없음: {data!r}")
            except Exception as exc:
                self.events.put(("error", str(exc)))
            finally:
                if job == "send" and args[0][1:2] == b"3":
                    self.events.put(("write_done", int(chr(args[0][2]))))


class App:
    def __init__(self, root):
        self.root = root
        self.worker = SerialWorker()
        self.connected = False
        self.pending = {}
        self.inflight = set()
        root.title("DPM3 · 4채널 LED 디밍 컨트롤러")
        root.geometry("780x610")
        main = ttk.Frame(root, padding=18)
        main.pack(fill="both", expand=True)
        top = ttk.Frame(main)
        top.pack(fill="x")
        ttk.Label(top, text="시리얼 포트").pack(side="left")
        self.port = ttk.Combobox(top, width=24)
        self.port.pack(side="left", padx=8)
        ttk.Button(top, text="새로고침", command=self.refresh).pack(side="left")
        self.connect_button = ttk.Button(top, text="연결", command=self.connect)
        self.connect_button.pack(side="left", padx=8)
        ttk.Label(top, text="9600 · 8N1 · RS232").pack(side="left")
        modebar = ttk.Frame(main)
        modebar.pack(fill="x", pady=14)
        self.mode = ttk.Combobox(modebar, state="readonly", width=26,
                                values=["상시 점등 (H=0)", "외부 트리거 1 (H=1)", "외부 트리거 2 (H=2)"])
        self.mode.current(0)
        self.mode.pack(side="left")
        ttk.Button(modebar, text="모드 적용", command=self.set_mode).pack(side="left", padx=8)
        ttk.Button(modebar, text="전체 밝기 읽기", command=self.read_all).pack(side="left")
        self.values = []
        self.labels = []
        for ch in range(1, 5):
            row = ttk.LabelFrame(main, text=f"CH {ch}", padding=10)
            row.pack(fill="x", pady=5)
            var = tk.DoubleVar(value=0)
            self.values.append(var)
            scale = ttk.Scale(row, from_=0, to=999, variable=var,
                              command=lambda value, c=ch: self.changed(c, value))
            scale.pack(side="left", fill="x", expand=True)
            label = ttk.Label(row, text="미조회", width=9, anchor="center")
            label.pack(side="left", padx=8)
            self.labels.append(label)
            ttk.Button(row, text="ON", command=lambda c=ch: self.send(frame("1", c))).pack(side="left", padx=3)
            ttk.Button(row, text="OFF", command=lambda c=ch: self.send(frame("2", c))).pack(side="left", padx=3)
        ttk.Label(main, text="밝기 0~999 · 드래그 중 약 30ms 간격으로 전송합니다. ON/OFF는 별도 명령입니다.").pack(anchor="w", pady=8)
        self.status = ttk.Label(main, text="연결되지 않음 · 밝기 표시값은 조회 후 동기화됩니다.")
        self.status.pack(anchor="w")
        self.log = tk.Text(main, height=6, state="disabled")
        self.log.pack(fill="both", expand=True, pady=(8, 0))
        self.refresh()
        root.after(50, self.poll)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def refresh(self):
        try:
            from serial.tools import list_ports
            ports = [p.device for p in list_ports.comports()]
            self.port["values"] = ports
            if ports and not self.port.get():
                self.port.set(ports[0])
        except ImportError:
            self.status.config(text="pyserial 설치 필요: python -m pip install -r requirements.txt")

    def connect(self):
        if self.connected:
            self.cancel_pending()
            self.connected = False
            self.worker.jobs.put(("disconnect", ()))
        elif self.port.get().strip():
            self.connect_button.config(state="disabled")
            self.worker.jobs.put(("connect", (self.port.get().strip(),)))

    def send(self, packet, channel=None):
        if self.connected:
            self.worker.jobs.put(("send", (packet, channel)))
        else:
            self.status.config(text="먼저 시리얼 포트를 연결하세요.")

    def changed(self, channel, value):
        value = round(float(value))
        self.labels[channel - 1].config(text=str(value))
        # Keep the existing timer while dragging: restarting it would debounce
        # indefinitely. Each tick samples the newest slider position.
        if self.connected and channel not in self.pending:
            self.pending[channel] = self.root.after(30, lambda: self.apply(channel))

    def apply(self, channel):
        self.pending.pop(channel, None)
        if not self.connected:
            return
        if channel in self.inflight:
            # At most one queued/in-progress write per channel, even if the
            # controller responds slowly. The final position remains pending.
            self.pending[channel] = self.root.after(30, lambda: self.apply(channel))
            return
        self.inflight.add(channel)
        self.send(frame("3", channel, round(self.values[channel - 1].get())))

    def read_all(self):
        self.cancel_pending()
        for ch in range(1, 5):
            self.send(frame("4", ch), ch)

    def set_mode(self):
        self.send(checked(f"$S{self.mode.current() + 1}000"))

    def cancel_pending(self):
        for timer in self.pending.values():
            self.root.after_cancel(timer)
        self.pending.clear()

    def poll(self):
        while not self.worker.events.empty():
            event, value = self.worker.events.get_nowait()
            if event == "connected":
                self.connected = True
                self.connect_button.config(text="연결 해제", state="normal")
                self.status.config(text="포트 연결됨 · 컨트롤러 밝기 조회 중")
                self.read_all()
            elif event == "disconnected":
                self.connect_button.config(text="연결", state="normal")
                self.status.config(text="연결 해제됨")
            elif event == "write_done":
                self.inflight.discard(value)
            elif event == "brightness":
                channel, brightness = value
                self.values[channel - 1].set(brightness)
                self.labels[channel - 1].config(text=str(brightness))
                self.status.config(text=f"CH{channel} 밝기 조회 완료: {brightness}")
            elif event in ("log", "error"):
                self.log.config(state="normal")
                self.log.insert("end", f"{event}: {value}\n")
                self.log.see("end")
                self.log.config(state="disabled")
                if event == "error":
                    self.status.config(text=f"오류: {value}")
                    self.connect_button.config(state="normal")
        self.root.after(10, self.poll)

    def close(self):
        self.cancel_pending()
        self.worker.jobs.put(("quit", ()))
        self.root.destroy()


if __name__ == "__main__":
    App(tk.Tk())
    tk.mainloop()
