import unittest
from dimming_controller import checked, frame, parse_brightness, SerialWorker, App


class ProtocolTests(unittest.TestCase):
    def test_drag_streams_latest_value_without_queue_buildup(self):
        class Root:
            def __init__(self):
                self.callbacks = []

            def after(self, delay, callback):
                self.callbacks.append(callback)
                return len(self.callbacks)

        class Value:
            value = 10

            def get(self):
                return self.value

            def config(self, **kwargs):
                pass

        app = App.__new__(App)
        app.root = Root()
        app.connected = True
        app.pending = {}
        app.inflight = set()
        value = Value()
        app.values = [value]
        app.labels = [value]
        sent = []
        app.send = lambda packet: sent.append(packet)
        app.changed(1, "10")
        value.value = 200
        app.changed(1, "200")
        self.assertEqual(len(app.root.callbacks), 1)
        app.root.callbacks.pop(0)()
        self.assertEqual(sent, [frame("3", 1, 200)])
        value.value = 500
        app.changed(1, "500")
        app.root.callbacks.pop(0)()
        self.assertEqual(len(sent), 1)
        value.value = 999
        app.changed(1, "999")
        app.inflight.discard(1)  # Simulate write_done after ACK.
        app.root.callbacks.pop(0)()
        self.assertEqual(sent[-1], frame("3", 1, 999))

    def test_manual_examples(self):
        self.assertEqual(frame("3", 1, 100), b"$3106414")
        self.assertEqual(frame("2", 2, 41), b"$220291F")
        self.assertEqual(frame("1", 3, 100), b"$1306414")
        self.assertEqual(frame("4", 2, 100), b"$4206410")
        for mode, expected in enumerate((b"$S100076", b"$S200075", b"$S300074"), 1):
            self.assertEqual(checked(f"$S{mode}000"), expected)

    def test_read_validation(self):
        self.assertEqual(parse_brightness(frame("4", 1, 999), 1), 999)
        for packet in (b"$4100000", frame("4", 2), checked("$413E8"), b"$"):
            with self.assertRaises(ValueError):
                parse_brightness(packet, 1)

    def test_limits(self):
        for channel, value in ((0, 0), (5, 0), (1, -1), (1, 1000)):
            with self.assertRaises(ValueError):
                frame("3", channel, value)

    def test_worker_fragmented_read_and_rejection(self):
        class FakePort:
            def reset_input_buffer(self):
                pass

            def write(self, data):
                self.reply = bytearray(frame("4", 2, 321) if data[1:2] == b"4" else b"&")

            def flush(self):
                pass

            def read(self, size):
                result = bytes(self.reply[:1])
                del self.reply[:1]
                return result

            def close(self):
                pass

        worker = SerialWorker()
        worker.port = FakePort()
        worker.jobs.put(("send", (frame("4", 2), 2)))
        self.assertEqual(worker.events.get(timeout=2)[0], "log")
        self.assertEqual(worker.events.get(timeout=2), ("brightness", (2, 321)))
        worker.jobs.put(("send", (frame("2", 2), None)))
        self.assertEqual(worker.events.get(timeout=2)[0], "error")
        worker.jobs.put(("quit", ()))
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
