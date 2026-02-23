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


def setup_virtual_joystick() -> UInput:
    abs_axes = [
        e.ABS_X,   # source axis 0
        e.ABS_Y,   # source axis 1
    ]
    abs_cap = [
        (axis_code, AbsInfo(value=0, min=ABS_MIN, max=ABS_MAX, fuzz=0, flat=0, resolution=0))
        for axis_code in abs_axes
    ]

    # Expose only the mapped functional buttons:
    # - BTN_0: source button 0
    # - BTN_1..BTN_2: source axis 2 (-/+ extremes)
    # - BTN_3..BTN_4: source axis 3 (-/+ extremes)
    # - BTN_5: source axis 4 (two-state)
    # - BTN_6..BTN_7: source axis 5 (tri-state as two buttons)
    # - BTN_8..BTN_9: source axis 6 (tri-state as two buttons)
    # - BTN_MODE: source axis 7 (two-state)
    btn_cap = [
        e.BTN_0,
        e.BTN_1,
        e.BTN_2,
        e.BTN_3,
        e.BTN_4,
        e.BTN_5,
        e.BTN_6,
        e.BTN_7,
        e.BTN_8,
        e.BTN_9,
        e.BTN_MODE,
    ]

    capabilities = {
        e.EV_ABS: abs_cap,
        e.EV_KEY: btn_cap,
    }

    return UInput(capabilities, name="TCP Virtual Joystick", version=0x3)


def write_button_pair_from_value(
    ui: UInput,
    neg_btn_code: int,
    pos_btn_code: int,
    value: int,
    strict_extremes: bool,
) -> None:
    if strict_extremes:
        neg_on = 1 if value <= ABS_MIN else 0
        pos_on = 1 if value >= ABS_MAX else 0
    else:
        neg_on = 1 if value < 0 else 0
        pos_on = 1 if value > 0 else 0
    ui.write(e.EV_KEY, neg_btn_code, neg_on)
    ui.write(e.EV_KEY, pos_btn_code, pos_on)


def handle_event(ui: UInput, value: int, event_type: int, number: int) -> None:
    event_type = event_type & ~JS_EVENT_INIT

    if event_type == JS_EVENT_AXIS:
        if 0 <= number <= 1:
            abs_code = [e.ABS_X, e.ABS_Y][number]
            ui.write(e.EV_ABS, abs_code, value)
            ui.syn()
            return

        # Axis 2/3 are converted to two buttons each and only react at min/max.
        if number == 2:
            write_button_pair_from_value(ui, e.BTN_1, e.BTN_2, value, strict_extremes=True)
            ui.syn()
            return
        if number == 3:
            write_button_pair_from_value(ui, e.BTN_3, e.BTN_4, value, strict_extremes=True)
            ui.syn()
            return

        # Axis 4 and 7 are two-state buttons.
        if number == 4:
            ui.write(e.EV_KEY, e.BTN_5, 1 if value > 0 else 0)
            ui.syn()
            return
        if number == 7:
            ui.write(e.EV_KEY, e.BTN_MODE, 1 if value > 0 else 0)
            ui.syn()
            return

        # Axis 5/6 are tri-state and become two buttons each:
        # negative -> "neg button" on, positive -> "pos button" on, zero -> both off.
        if number == 5:
            write_button_pair_from_value(ui, e.BTN_6, e.BTN_7, value, strict_extremes=False)
            ui.syn()
            return
        if number == 6:
            write_button_pair_from_value(ui, e.BTN_8, e.BTN_9, value, strict_extremes=False)
            ui.syn()
            return

    if event_type == JS_EVENT_BUTTON and number == 0:
        ui.write(e.EV_KEY, e.BTN_0, 1 if value else 0)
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
        description="Receive joystick TCP stream and expose mapped virtual joystick"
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
