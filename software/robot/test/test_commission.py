import json
import unittest
import time
import socket
from threading import Thread
from tempfile import TemporaryDirectory
from unittest.mock import patch

import commission as c


class Hat:
    def __init__(self, **feedback):
        self.feedback = dict(T=20010, typ=210, id=1, spd=0, tep=25, err=0) | feedback
        self.commands = []
        self.lines = []

    def write(self, data):
        q = json.loads(data)
        self.commands.append(q)
        if q["T"] == 10031:
            self.lines.append(json.dumps(self.feedback).encode())
        if q["T"] == 11002:
            self.lines.append(b"DDSM210")
        if q.get("cmd") == 0:
            self.lines.append(b"Heartbeat Stop")
        return len(data)

    def reset_input_buffer(self):
        self.lines.clear()

    def read_until(self, *_):
        if self.lines[0] == b"Heartbeat Stop":
            time.sleep(0.30)
        return self.lines.pop(0)


class CommissionTests(unittest.TestCase):
    def test_prepare_never_requests_rotation(self):
        hat = Hat()
        c.prepare(hat, 1)
        self.assertIn(dict(T=11001, time=300), hat.commands)
        self.assertFalse(any(q.get("cmd") for q in hat.commands))

    def test_cancelled_before_start(self):
        hat = Hat()
        c.pulse(hat, 1, lambda timeout: True)
        self.assertFalse(any(q.get("cmd") for q in hat.commands))

    def test_no_bad_feedback_permitted(self):
        for bad in [dict(id=2), dict(spd=1), dict(err=1), dict(typ=115), dict(tep=61)]:
            hat = Hat(**bad)
            with self.assertRaises(RuntimeError):
                c.pulse(hat, 1, lambda _: False)
            self.assertFalse(any(q.get("cmd") for q in hat.commands))

    def test_zero_on_interruption(self):
        hat = Hat()

        def abort(wait):
            if wait:
                raise KeyboardInterrupt
            return False

        with self.assertRaises(KeyboardInterrupt):
            c.pulse(hat, 1, abort)
        self.assertEqual([q["cmd"] for q in hat.commands if "cmd" in q], [30, 0])

    def test_no_watchdog_reply(self):
        hat = Hat()
        with patch.object(
            c, "receive", side_effect=[None, hat.feedback, TimeoutError()]
        ):
            with self.assertRaises(TimeoutError):
                c.prepare(hat, 1)
        self.assertFalse(any(q.get("cmd") for q in hat.commands))

    def test_one_shot_over_private_socket(self):
        hat = Hat()
        with TemporaryDirectory() as folder, socket.socket(socket.AF_UNIX) as listener:
            path = folder + "/test.sock"
            listener.bind(path)
            listener.listen(1)
            thread = Thread(target=c.supervise, args=(listener, hat, 1), daemon=True)
            thread.start()

            def rpc(data):
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(2)
                    s.connect(path)
                    s.sendall(json.dumps(data).encode() + b"\n")
                    return json.loads(s.recv(1024))

            permit = rpc(dict(op="status"))
            self.assertFalse(hat.commands)
            with patch("builtins.print"):
                reply = rpc(dict(op="pulse", **permit))
            self.assertIn("reported zero", reply["text"])
            thread.join(1)
            self.assertFalse(thread.is_alive())
            self.assertEqual([q["cmd"] for q in hat.commands if "cmd" in q], [30, 0])
