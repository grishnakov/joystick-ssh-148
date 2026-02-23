#!/usr/bin/env python3
import socket
import struct
import argparse

JS_EVENT_FMT = "IhBB"
JS_EVENT_SIZE = struct.calcsize(JS_EVENT_FMT)
DEFAULT_DEVICE = "/dev/input/js0"
DEFAULT_PORT = 5000


def main():
    parser = argparse.ArgumentParser(
        description="Send joystick data to a remote receiver"
    )
    parser.add_argument(
        "ip",
        help="IP address of the receiver machine",
    )
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port (default: {DEFAULT_PORT})",
    )
    parser.add_argument(
        "-d",
        "--device",
        default=DEFAULT_DEVICE,
        help=f"Joystick device path (default: {DEFAULT_DEVICE})",
    )

    args = parser.parse_args()

    print(f"Connecting to receiver at {args.ip}:{args.port}...")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((args.ip, args.port))
    print(f"Connected! Reading from {args.device} ... (Ctrl+C to stop)")

    try:
        with open(args.device, "rb") as js:
            while True:
                data = js.read(JS_EVENT_SIZE)
                if not data:
                    continue
                sock.sendall(data)
    except KeyboardInterrupt:
        print("\nInterrupted by user, closing...")
    finally:
        sock.close()
        print("Socket closed.")


if __name__ == "__main__":
    main()
