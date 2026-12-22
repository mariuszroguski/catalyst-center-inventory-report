\# Cisco Catalyst Center DevNet Inventory Report



A read-only Python automation project that connects to the Cisco DevNet Catalyst Center Always On sandbox and creates a local device-inventory report.



\## What it does



1\. Prompts for the sandbox username and password while it runs.

2\. Requests a temporary access token from Catalyst Center.

3\. Reads the device inventory through Cisco's API.

4\. Creates a local `inventory\_report.json` file containing selected device details:

&#x20;  - hostname

&#x20;  - management IP address

&#x20;  - platform

&#x20;  - role

&#x20;  - software version

&#x20;  - reachability status



\## Safe design



\- The script is locked to the Cisco DevNet sandbox address.

\- It uses read-only API requests after authentication.

\- It does not save the username, password, or temporary token.

\- `inventory\_report.json` is excluded from GitHub to avoid publishing raw sandbox data.

\- The DevNet sandbox uses a test security certificate. The certificate exception in this script is limited to that hard-coded test environment and must not be used for company or production systems.



\## Validation performed



I ran the script locally in Windows PowerShell against the Cisco DevNet Catalyst Center Always On sandbox.



Result: the API returned 4 device records and the script created the local inventory report. Sandbox data can change, so the count may differ on a later run.



\## Run locally



Python is the only requirement; no additional package installation is needed.



From the project folder, run:



```text

py .\\catalyst\_inventory\_report.py

