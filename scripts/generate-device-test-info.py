"""Generate only WakTrainerDeviceTest's Info.plist in Xcode's derived files."""
import ipaddress
import plistlib
from pathlib import Path
import re
import subprocess
import sys


PRIVATE_NETWORKS = tuple(ipaddress.IPv4Network(value) for value in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
))


def private_ipv4(value):
    try:
        address = ipaddress.IPv4Address(value.strip())
    except ipaddress.AddressValueError as error:
        raise ValueError("Expected a private IPv4 address.") from error
    if not any(address in network for network in PRIVATE_NETWORKS):
        raise ValueError("Expected an RFC 1918 private IPv4 address.")
    return str(address)


def wifi_device(hardware_ports):
    is_wifi = False
    for line in hardware_ports.splitlines():
        line = line.strip()
        if line.startswith("Hardware Port:"):
            is_wifi = line.partition(":")[2].strip() in ("Wi-Fi", "AirPort")
        elif is_wifi and line.startswith("Device:"):
            name = line.partition(":")[2].strip()
            if re.fullmatch(r"en[0-9]+", name):
                return name
            break
    raise ValueError("No macOS Wi-Fi hardware interface found.")


def read_command(*args):
    return subprocess.check_output(args, text=True, timeout=10).strip()


def select_host(platform, override="", command=read_command):
    if platform == "iphonesimulator":
        return "127.0.0.1"
    if platform != "iphoneos":
        raise ValueError("Unsupported DeviceTest build platform.")
    if override.strip():
        return private_ipv4(override)
    try:
        device = wifi_device(command("/usr/sbin/networksetup", "-listallhardwareports"))
        return private_ipv4(command("/usr/sbin/ipconfig", "getifaddr", device))
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise ValueError(
            "No private Wi-Fi IPv4 address detected on the build Mac. "
            "Connect to the trusted development Wi-Fi or explicitly set "
            "WAKTRAINER_DEVICE_TEST_HOST to your Mac's private IPv4 address."
        ) from error


def generate(template, destination, platform, override="", command=read_command):
    host = select_host(platform, override, command)
    info = plistlib.loads(template.read_bytes())
    info["API_BASE_URL"] = f"http://{host}:8080"
    info["WORKOUT_API_BASE_URL"] = f"http://{host}:8081"
    data = plistlib.dumps(info, sort_keys=False)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists() or destination.read_bytes() != data:
        destination.write_bytes(data)
    return host


def main():
    if len(sys.argv) != 5:
        print("error: Expected template, output, platform and override.", file=sys.stderr)
        return 1
    try:
        host = generate(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
    except (OSError, ValueError, plistlib.InvalidFileException) as error:
        print(f"error: DeviceTest LAN configuration: {error}", file=sys.stderr)
        return 1
    print(f"DeviceTest LAN host: {host}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
