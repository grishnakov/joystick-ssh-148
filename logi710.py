#!/usr/bin/env python3
import argparse
import socket
import struct

from evdev import AbsInfo, UInput, ecodes as e

JS_EVENT_FMT = "IhBB"
JS_EVENT_SIZE = struct.calcsize(JS_EVENT_FMT)

JS_EVENT_BUTTON = 0x01
JS_EVENT_AXIS = 0x02
JS_EVENT_INIT = 0x80

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5000
ABS_MIN = -32767
ABS_MAX = 32767

AXIS_CODES = [
    e.ABS_X,      # 0
    e.ABS_Y,      # 1
    e.ABS_Z,      # 2
    e.ABS_RX,     # 3
    e.ABS_RY,     # 4
    e.ABS_RZ,     # 5
    e.ABS_HAT0X,  # 6
    e.ABS_HAT0Y,  # 7
]

BUTTON_CODES = [
    e.BTN_A,       # 0
    e.BTN_B,       # 1
    e.BTN_X,       # 2
    e.BTN_Y,       # 3
    e.BTN_TL,      # 4
    e.BTN_TR,      # 5
    e.BTN_SELECT,  # 6
    e.BTN_START,   # 7
    e.BTN_MODE,    # 8
    e.BTN_THUMBL,  # 9
    e.BTN_THUMBR,  # 10
]


def setup_virtual_joystick() -> UInput:
    abs_cap = [
        (axis_code, AbsInfo(value=0, min=ABS_MIN, max=ABS_MAX, fuzz=0, flat=0, resolution=0))
        for axis_code in AXIS_CODES
    ]

    capabilities = {
        e.EV_ABS: abs_cap,
        e.EV_KEY: BUTTON_CODES,
    }

    return UInput(capabilities, name="TCP Virtual Joystick 1to1", version=0x3)


def handle_event(ui: UInput, value: int, event_type: int, number: int) -> None:
    event_type = event_type & ~JS_EVENT_INIT

    if event_type == JS_EVENT_AXIS:
        if 0 <= number < len(AXIS_CODES):
            abs_code = AXIS_CODES[number]
            ui.write(e.EV_ABS, abs_code, value)
            ui.syn()
        return

    if event_type == JS_EVENT_BUTTON and 0 <= number < len(BUTTON_CODES):
        btn_code = BUTTON_CODES[number]
        ui.write(e.EV_KEY, btn_code, 1 if value else 0)
        ui.syn()


def run_server(host: str, port: int) -> None:
    ui = setup_virtual_joystick()
    device_path = None
    if getattr(ui, "device", None) is not None:
        device_path = getattr(ui.device, "path", None)
    if device_path is None:
        device_path = getattr(ui, "devnode", None)

    if device_path:
        print(f"Virtual joystick ready: {device_path}")
    else:
        print("Virtual joystick ready.")
    print(f"Listening for sender on {host}:{port} ...")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(1)

        while True:
            conn, addr = server.accept()
            print(f"Sender connected from {addr[0]}:{addr[1]}")
            try:
                buffer = b""
                while True:
                    chunk = conn.recv(1024)
                    if not chunk:
                        print("Sender disconnected.")
                        break
                    buffer += chunk

                    while len(buffer) >= JS_EVENT_SIZE:
                        packet = buffer[:JS_EVENT_SIZE]
                        buffer = buffer[JS_EVENT_SIZE:]
                        _, value, event_type, number = struct.unpack(JS_EVENT_FMT, packet)
                        handle_event(ui, value, event_type, number)
            finally:
                conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Receive joystick TCP stream and expose 1:1 virtual joystick"
    )
    parser.add_argument(
        "-H",
        "--host",
        default=DEFAULT_HOST,
        help=f"Host/IP to listen on (default: {DEFAULT_HOST})",
    )
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port to listen on (default: {DEFAULT_PORT})",
    )
    args = parser.parse_args()

    try:
        run_server(args.host, args.port)
    except KeyboardInterrupt:
        print("\nInterrupted by user.")


if __name__ == "__main__":
    main()
