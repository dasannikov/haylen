import json
from pathlib import Path
from typing import ClassVar

import pytest

from haylen.toolchains.apple_devices import AppleDevices
from tests.platforms.apple.apple_fixture import AppleFixture


class AppleDevicesTest:
    """The devices paired with this Mac, read from both forms of the hardware that the versions of devicectl report."""

    # The fields that name the system of a device, whether it is physical and its family, in each form.
    FORMS: ClassVar[list[tuple[str, str, str]]] = [("osPlatform", "fidelity", "productFamily"), ("platform", "reality", "deviceType")]
    DEVICES: ClassVar[list[tuple[str, str, str, str]]] = [
        ("Phone", "iOS", "physical", "iPhone"),
        ("Tablet", "iOS", "physical", "iPad"),
        ("Living Room", "tvOS", "physical", "appleTV"),
        ("Watch", "watchOS", "physical", "appleWatch"),
        ("Simulator", "iOS", "simulated", "iPhone"),
    ]

    @staticmethod
    def devicectl(form: tuple[str, str, str], command: list[str]) -> str:
        """Writes the list of the devices in one form into the file that the command names."""
        devices = [
            {
                "properties": {
                    "hardware": {"udid": f"{name}-id", **dict(zip(form, values, strict=True))},
                    "software": {"osVersionNumber": {"stringValue": "27.2"}},
                    "state": {"name": name},
                    "connection": {"state": "connected"},
                }
            }
            for name, *values in AppleDevicesTest.DEVICES
        ]
        Path(command[command.index("--json-output") + 1]).write_text(json.dumps({"result": {"devices": devices}}), encoding="utf-8")
        return ""

    @pytest.mark.parametrize("form", FORMS)
    def test_lists_the_physical_devices_of_each_form_of_devicectl(self, tmp_path, monkeypatch, form):
        apple = AppleFixture(tmp_path, monkeypatch)
        apple.recorded.answer = lambda command: AppleDevicesTest.devicectl(form, command)
        devices = AppleDevices(apple.context)

        assert [(device.name, device.system, device.version, device.targets) for device in devices.physical()] == [
            ("Phone", "iOS", "27.2", ("ios",)),
            ("Tablet", "iPadOS", "27.2", ("ios",)),
            ("Living Room", "tvOS", "27.2", ("tvos",)),
            ("Watch", "watchOS", "27.2", ()),
        ]
        assert devices.device("Phone-id", "ios").name == "Phone"
        assert devices.device("Living Room", "tvos").identifier == "Living Room-id"
