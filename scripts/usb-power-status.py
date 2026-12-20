#!/usr/bin/python3 -I
"""Read only live USB hub/port GET_STATUS bits on Linux (usb/ch11.h)."""
import ctypes
import fcntl
from pathlib import Path


class Control(ctypes.Structure):
    _fields_ = [
        ("request_type", ctypes.c_uint8), ("request", ctypes.c_uint8),
        ("value", ctypes.c_uint16), ("index", ctypes.c_uint16),
        ("length", ctypes.c_uint16), ("timeout", ctypes.c_uint32),
        ("data", ctypes.c_void_p),
    ]


def status(fd, port):
    data = ctypes.create_string_buffer(4)
    request = Control(0xA3 if port else 0xA0, 0, 0, port, 4, 150, ctypes.addressof(data))
    # USBDEVFS_CONTROL = _IOWR('U', 0, struct usbdevfs_ctrltransfer)
    command = 0xC0005500 | (ctypes.sizeof(Control) << 16)
    if fcntl.ioctl(fd, command, request) != 4:
        raise OSError("Short hub status")
    # Ignore the latched change bits in the second word.
    return bool(data.raw[0] & (8 if port else 2))


def probe(root):
    complete = True
    seen = False
    for hub in root.glob("*/maxchild"):
        try:
            ports = int(hub.read_text())
            if not ports:
                continue
            seen = True
            bus = int((hub.parent / "busnum").read_text())
            device = int((hub.parent / "devnum").read_text())
            with open(f"/dev/bus/usb/{bus:03}/{device:03}", "r+b", buffering=0) as fd:
                for port in range(ports + 1):
                    try:
                        if status(fd, port):
                            return "active"
                    except OSError:
                        complete = False
        except (OSError, ValueError):
            complete = False
    return "clear" if seen and complete else "unknown"


if __name__ == "__main__":
    print(probe(Path("/sys/bus/usb/devices")))
