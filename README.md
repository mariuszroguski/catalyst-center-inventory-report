# Cisco Catalyst Center Inventory Health Report

A read-only Python automation project that retrieves device inventory from the Cisco DevNet Catalyst Center Always On sandbox and creates local reports.

## Purpose

This project demonstrates a safe network-automation workflow:

1. Prompt for Cisco DevNet sandbox credentials at runtime.
2. Request a temporary Catalyst Center API authentication token.
3. Retrieve the Catalyst Center device count.
4. Retrieve device inventory details.
5. Create a CSV inventory report and a Markdown summary.
6. Show reachable and unreachable device totals.

The project is intentionally read-only. It does not create, modify, or delete Catalyst Center configuration.

## What the script reports

For each device, the report includes:

- Hostname
- Management IP address
- Platform or model
- Software version
- Reachability status

The Markdown summary also includes:

- Total devices reported by Catalyst Center
- Device records retrieved
- Reachable-device total
- Unreachable-device total
- Unknown-reachability total

## Requirements

- Python 3
- Internet access
- An active Cisco DevNet Catalyst Center Always On sandbox session

No third-party Python packages are required.

## Run the report

From PowerShell in this project folder:

```powershell
py .\catalyst_inventory_report.py