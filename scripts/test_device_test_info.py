import importlib.util
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("generator", HERE / "generate-device-test-info.py")
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)
TEMPLATE = HERE.parent / "Config" / "DeviceTest-Info.plist"


class DeviceTestInfoTests(unittest.TestCase):
    def test_current_wifi_address_is_used_for_both_services(self):
        command = Mock(side_effect=[
            "Hardware Port: Ethernet\nDevice: en0\n\nHardware Port: Wi-Fi\nDevice: en1",
            "192.168.42.101",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "DerivedFiles" / "DeviceTest-Info.plist"
            self.assertEqual(generator.generate(TEMPLATE, output, "iphoneos", command=command),
                             "192.168.42.101")
            info = plistlib.loads(output.read_bytes())
            self.assertEqual(info["API_BASE_URL"], "http://192.168.42.101:8080")
            self.assertEqual(info["WORKOUT_API_BASE_URL"], "http://192.168.42.101:8081")
            original = plistlib.loads(TEMPLATE.read_bytes())
            for key, value in original.items():
                self.assertEqual(info[key], value)
            command.assert_called_with("/usr/sbin/ipconfig", "getifaddr", "en1")
            command.side_effect = ["Hardware Port: Wi-Fi\nDevice: en1", "192.168.42.102"]
            generator.generate(TEMPLATE, output, "iphoneos", command=command)
            updated = plistlib.loads(output.read_bytes())
            self.assertEqual(updated["API_BASE_URL"], "http://192.168.42.102:8080")
            self.assertEqual(updated["WORKOUT_API_BASE_URL"], "http://192.168.42.102:8081")

    def test_simulator_never_reads_host_network(self):
        command = Mock(side_effect=AssertionError("Unexpected network inspection"))
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "Info.plist"
            generator.generate(TEMPLATE, output, "iphonesimulator", "192.168.42.101", command)
            info = plistlib.loads(output.read_bytes())
            self.assertEqual(info["API_BASE_URL"], "http://127.0.0.1:8080")
            self.assertEqual(info["WORKOUT_API_BASE_URL"], "http://127.0.0.1:8081")
        command.assert_not_called()

    def test_override_is_private_and_does_not_inspect_network(self):
        command = Mock(side_effect=AssertionError("Unexpected network inspection"))
        for valid in ("10.2.3.4", "172.16.4.2", "192.168.42.101"):
            self.assertEqual(generator.select_host("iphoneos", valid, command), valid)
        for invalid in ("127.0.0.1", "0.0.0.0", "8.8.8.8", "169.254.1.2",
                        "192.168.42.101:8080", "https://example.com", "192.168.42.999"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                generator.select_host("iphoneos", invalid, command)
        command.assert_not_called()

    def test_no_wifi_or_invalid_ip_fails_without_stale_fallback(self):
        for sides in (["Hardware Port: Ethernet\nDevice: en0"],
                      ["Hardware Port: Wi-Fi\nDevice: en0", ""],
                      ["Hardware Port: Wi-Fi\nDevice: en0", "8.8.8.8"],
                      [subprocess.CalledProcessError(1, "networksetup")]):
            with self.subTest(sides=sides):
                with tempfile.TemporaryDirectory() as tmp:
                    output = Path(tmp) / "Info.plist"
                    with self.assertRaisesRegex(ValueError, "No private Wi-Fi IPv4"):
                        generator.generate(TEMPLATE, output, "iphoneos", command=Mock(side_effect=sides))
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
