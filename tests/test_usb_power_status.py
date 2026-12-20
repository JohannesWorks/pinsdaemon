import ctypes
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

helper = runpy.run_path(str(Path(__file__).parents[1] / "scripts/usb-power-status.py"))


class UsbStatusTests(unittest.TestCase):
    def read(self, port, result):
        def ioctl(fd, command, request):
            self.assertEqual(request.request_type, 0xA3 if port else 0xA0)
            self.assertEqual(request.index, port)
            self.assertEqual(request.request, 0)
            ctypes.memmove(request.data, result, len(result))
            return len(result)

        with patch("fcntl.ioctl", side_effect=ioctl):
            return helper["status"](123, port)

    def test_detects_port_and_hub_overcurrent(self):
        self.assertTrue(self.read(2, bytes([8, 0, 0, 0])))
        self.assertTrue(self.read(0, bytes([2, 0, 0, 0])))

    def test_ignores_change_flags_and_other_bits(self):
        self.assertFalse(self.read(1, bytes([3, 0, 8, 0])))
        self.assertFalse(self.read(0, bytes([1, 0, 2, 0])))

    def test_short_read_does_not_report_clear(self):
        with self.assertRaises(OSError):
            self.read(2, bytes([0]))
