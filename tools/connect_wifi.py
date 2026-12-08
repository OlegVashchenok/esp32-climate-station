import argparse
from getpass import GetPassWarning, getpass
from pathlib import Path
import subprocess
import warnings


def main():
    parser = argparse.ArgumentParser(description="Test ESP32 Wi-Fi over USB.")
    parser.add_argument("port", help="ESP32 serial port")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--access-point", action="store_true", help="Run the station on a temporary ESP32 access point")
    modes.add_argument("--no-power-save", action="store_true", help="Disable ESP32 Wi-Fi power saving for this test")
    args = parser.parse_args()

    if not args.access_point:
        ssid = input("Wi-Fi network name (SSID): ")
        if not ssid:
            parser.error("Enter a Wi-Fi network name.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        try:
            prompt = "Choose a temporary Wi-Fi password (8–63 ASCII characters): " if args.access_point else "Wi-Fi password: "
            password = getpass(prompt)
        except GetPassWarning:
            parser.error("Run this command in an interactive terminal to hide password entry.")

    project = Path(__file__).resolve().parent.parent
    if args.access_point:
        if not 8 <= len(password) <= 63 or not password.isascii() or not password.isprintable():
            parser.error("Use 8–63 printable ASCII characters for the temporary password.")
        program = (
            "import sys\nsys.path.insert(0, '/remote')\nfrom main import run_direct_ap\n"
            f"run_direct_ap({password.encode()!r}.decode())\n"
        ).encode()
        device_args = ["mount", str(project / "firmware"), "run", "/dev/stdin"]
    else:
        firmware = (project / "diagnostics" / "test_wifi.py").read_bytes()
        command = (
            f"\ntest_connection({ssid.encode()!r}.decode(), {password.encode()!r}.decode(), "
            f"disable_power_save={args.no_power_save!r})\n"
        )
        program = firmware + command.encode()
        device_args = ["resume", "run", "/dev/stdin"]

    return subprocess.run(
        ["mpremote", "connect", args.port] + device_args,
        input=program,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
