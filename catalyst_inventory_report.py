"""
Read-only Cisco DevNet Catalyst Center inventory report.

The script asks for sandbox credentials while it runs.
It does not save credentials or the temporary access token.
"""

import base64
import getpass
import json
import ssl
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://sandboxdnac.cisco.com"
TOKEN_URL = f"{BASE_URL}/dna/system/api/v1/auth/token"
DEVICE_URL = f"{BASE_URL}/dna/intent/api/v1/network-device"
REPORT_FILE = Path(__file__).with_name("inventory_report.json")

# Cisco DevNet's shared sandbox uses a test certificate.
# This exception is limited to the hard-coded DevNet address above.
SANDBOX_SSL_CONTEXT = ssl._create_unverified_context()


def get_json(request):
    """Send an API request and return its JSON response."""
    with urlopen(request, context=SANDBOX_SSL_CONTEXT, timeout=30) as response:
        return json.load(response)


def get_token(username, password):
    """Request a temporary access token from the DevNet sandbox."""
    encoded_credentials = base64.b64encode(
        f"{username}:{password}".encode("utf-8")
    ).decode("ascii")

    request = Request(
        TOKEN_URL,
        method="POST",
        headers={
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/json",
        },
    )

    response = get_json(request)
    return response["Token"]


def get_devices(token):
    """Read the Catalyst Center network-device inventory."""
    request = Request(
        DEVICE_URL,
        headers={
            "X-Auth-Token": token,
            "Accept": "application/json",
        },
    )

    response = get_json(request)
    return response.get("response", [])


def make_report(devices):
    """Keep useful device fields and write a local JSON report."""
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Cisco DevNet Catalyst Center Always On",
        "device_count": len(devices),
        "devices": [
            {
                "hostname": device.get("hostname", "unknown"),
                "management_ip": device.get("managementIpAddress", "unknown"),
                "platform": device.get("platformId", "unknown"),
                "role": device.get("role", "unknown"),
                "software_version": device.get("softwareVersion", "unknown"),
                "reachability": device.get("reachabilityStatus", "unknown"),
            }
            for device in devices
        ],
    }

    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    print("Cisco DevNet Catalyst Center - read-only inventory report")
    username = input("Sandbox username: ").strip()
    password = getpass.getpass("Sandbox password: ")

    if not username or not password:
        sys.exit("A username and password are required.")

    try:
        token = get_token(username, password)
        devices = get_devices(token)
        report = make_report(devices)

        print(f"Inventory request successful. Devices returned: {report['device_count']}")
        print(f"Local report saved as: {REPORT_FILE.name}")

    except HTTPError as error:
        print(f"HTTP error {error.code}: {error.reason}")
        if error.code == 401:
            print("The sandbox rejected the login or the temporary token.")
    except URLError as error:
        print(f"Connection error: {error.reason}")
    except KeyError:
        print("The sandbox response did not contain the expected access token.")


if __name__ == "__main__":
    main()