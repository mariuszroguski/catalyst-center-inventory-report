import base64
import csv
import getpass
import json
import ssl
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request

# This project is intentionally limited to Cisco's DevNet sandbox.
# Do not use this certificate setting for company or production systems.
BASE_URL = "https://sandboxdnac.cisco.com"
TOKEN_URL = f"{BASE_URL}/dna/system/api/v1/auth/token"
DEVICE_COUNT_URL = f"{BASE_URL}/dna/intent/api/v1/network-device/count"
DEVICES_URL = f"{BASE_URL}/dna/intent/api/v1/network-device"

CSV_REPORT = Path("inventory_report.csv")
MARKDOWN_REPORT = Path("inventory_summary.md")

# Cisco DevNet sandbox uses a self-signed test certificate.
SANDBOX_SSL_CONTEXT = ssl._create_unverified_context()


def send_request(url, method="GET", headers=None, data=None):
    """Send an HTTPS request and return the decoded JSON response."""
    try:
        api_request = request.Request(
            url,
            data=data,
            headers=headers or {},
            method=method,
        )

        with request.urlopen(
            api_request,
            context=SANDBOX_SSL_CONTEXT,
            timeout=30,
        ) as response:
            return json.loads(response.read().decode("utf-8"))

    except error.HTTPError as exc:
        response_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP error {exc.code}: {exc.reason}\n"
            f"{response_body[:300]}"
        ) from exc

    except error.URLError as exc:
        raise RuntimeError(
            "Could not reach Cisco DevNet Catalyst Center. "
            f"Check your internet connection and try again.\n{exc.reason}"
        ) from exc


def get_token(username, password):
    """Request a temporary Catalyst Center API token."""
    credentials = f"{username}:{password}".encode("utf-8")
    basic_auth = base64.b64encode(credentials).decode("utf-8")

    response = send_request(
        TOKEN_URL,
        method="POST",
        headers={
            "Authorization": f"Basic {basic_auth}",
            "Content-Type": "application/json",
        },
        data=b"",
    )

    token = response.get("Token")

    if not token:
        raise RuntimeError("The sandbox did not return an authentication token.")

    return token


def get_api_data(url, token):
    """Request read-only information from Catalyst Center."""
    return send_request(
        url,
        headers={
            "X-Auth-Token": token,
            "Accept": "application/json",
        },
    )


def get_value(device, *field_names):
    """Return the first non-empty value from the supplied device fields."""
    for field_name in field_names:
        value = device.get(field_name)
        if value not in (None, ""):
            return str(value)

    return "Unknown"


def normalise_reachability(value):
    """Convert reachability values into consistent report labels."""
    value = str(value).strip().lower()

    if value == "reachable":
        return "Reachable"

    if value == "unreachable":
        return "Unreachable"

    return "Unknown"


def prepare_devices(devices):
    """Keep only the fields needed for the local reports."""
    prepared_devices = []

    for device in devices:
        prepared_devices.append(
            {
                "Hostname": get_value(device, "hostname", "name"),
                "Management IP": get_value(device, "managementIpAddress"),
                "Platform": get_value(device, "platformId", "family"),
                "Software Version": get_value(device, "softwareVersion"),
                "Reachability": normalise_reachability(
                    get_value(device, "reachabilityStatus")
                ),
            }
        )

    return prepared_devices


def write_csv_report(devices):
    """Create a spreadsheet-friendly CSV inventory report."""
    field_names = [
        "Hostname",
        "Management IP",
        "Platform",
        "Software Version",
        "Reachability",
    ]

    with CSV_REPORT.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=field_names)
        writer.writeheader()
        writer.writerows(devices)


def markdown_safe(value):
    """Prevent table formatting problems in the Markdown report."""
    return str(value).replace("|", "\\|").replace("\n", " ")


def write_markdown_report(devices, reported_device_count):
    """Create a human-readable Markdown inventory summary."""
    reachable_count = sum(
        device["Reachability"] == "Reachable" for device in devices
    )
    unreachable_count = sum(
        device["Reachability"] == "Unreachable" for device in devices
    )
    unknown_count = len(devices) - reachable_count - unreachable_count

    generated_time = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    lines = [
        "# Cisco DevNet Catalyst Center Inventory Summary",
        "",
        f"Generated: {generated_time}",
        "",
        "## Summary",
        "",
        f"- Devices reported by Catalyst Center: {reported_device_count}",
        f"- Device records retrieved: {len(devices)}",
        f"- Reachable: {reachable_count}",
        f"- Unreachable: {unreachable_count}",
        f"- Unknown reachability: {unknown_count}",
        "",
        "## Device Inventory",
        "",
        "| Hostname | Management IP | Platform | Software Version | Reachability |",
        "| --- | --- | --- | --- | --- |",
    ]

    for device in devices:
        lines.append(
            "| "
            f"{markdown_safe(device['Hostname'])} | "
            f"{markdown_safe(device['Management IP'])} | "
            f"{markdown_safe(device['Platform'])} | "
            f"{markdown_safe(device['Software Version'])} | "
            f"{markdown_safe(device['Reachability'])} |"
        )

    MARKDOWN_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    print("Cisco DevNet Catalyst Center — read-only inventory health report")
    print("This script uses Cisco's public DevNet sandbox only.")
    print()

    username = input("Sandbox username: ").strip()
    password = getpass.getpass("Sandbox password: ")

    if not username or not password:
        print("Username and password are required.")
        sys.exit(1)

    try:
        token = get_token(username, password)

        count_response = get_api_data(DEVICE_COUNT_URL, token)
        reported_device_count = count_response.get("response", 0)

        devices_response = get_api_data(DEVICES_URL, token)
        raw_devices = devices_response.get("response", [])

        if not isinstance(raw_devices, list):
            raise RuntimeError(
                "The device-inventory response was not in the expected format."
            )

        devices = prepare_devices(raw_devices)

        write_csv_report(devices)
        write_markdown_report(devices, reported_device_count)

        reachable_count = sum(
            device["Reachability"] == "Reachable" for device in devices
        )
        unreachable_count = sum(
            device["Reachability"] == "Unreachable" for device in devices
        )

        print()
        print("Inventory request successful.")
        print(f"Devices reported by Catalyst Center: {reported_device_count}")
        print(f"Device records retrieved: {len(devices)}")
        print(f"Reachable: {reachable_count}")
        print(f"Unreachable: {unreachable_count}")
        print(f"CSV report saved as: {CSV_REPORT}")
        print(f"Markdown summary saved as: {MARKDOWN_REPORT}")

    except RuntimeError as exc:
        print()
        print(str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()