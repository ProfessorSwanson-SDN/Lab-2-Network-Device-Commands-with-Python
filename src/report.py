import json
import logging
from pathlib import Path

# Configure directories
REPORTS = Path("data/reports")
LOG = Path("logs/lab.log")

REPORTS.mkdir(parents=True, exist_ok=True)
LOG.parent.mkdir(parents=True, exist_ok=True)

# Configure logging
logging.basicConfig(
    filename=LOG,
    level=logging.INFO,
    format="%(asctime)s %(message)s"
)

try:
    # Load parsed JSON files
    version = json.loads(
        (REPORTS / "show_version.json").read_text()
    )

    interfaces = json.loads(
        (REPORTS / "show_ip_interface_brief.json").read_text()
    )

    inventory = json.loads(
        (REPORTS / "show_inventory.json").read_text()
    )

    # Extract device information
    device = version[0]

    hostname = device.get("hostname", "Unknown")
    model = device.get("hardware") or device.get("platform")

    if isinstance(model, list):
        model = ", ".join(model)

    if not model:
        model = inventory[0].get("pid", "Unknown")

    ios_version = device.get("version", "Unknown")
    uptime = device.get("uptime", "Unknown")

    # Count interface states
    total = len(interfaces)

    up = sum(
        1 for i in interfaces
        if i.get("status", "").lower() == "up"
    )

    down = sum(
        1 for i in interfaces
        if i.get("status", "").lower() == "down"
    )

    admin_down = sum(
        1 for i in interfaces
        if i.get("status", "").lower() == "administratively down"
    )

    # Generate summary using f-strings
    summary = (
        f"{'=' * 50}\n"
        f"CISCO DEVICE SUMMARY REPORT\n"
        f"{'=' * 50}\n"
        f"Hostname: {hostname}\n"
        f"Model: {model}\n"
        f"IOS Version: {ios_version}\n"
        f"Uptime: {uptime}\n"
        f"\nINTERFACE SUMMARY\n"
        f"{'-' * 50}\n"
        f"Total Interfaces: {total}\n"
        f"Interfaces Up: {up}\n"
        f"Interfaces Down: {down}\n"
        f"Administratively Down: {admin_down}\n"
        f"\nINTERFACE DETAILS\n"
        f"{'-' * 50}\n"
    )

    for interface in interfaces:
        name = interface.get("interface", "Unknown")
        ip = interface.get("ip_address", "Unknown")
        status = interface.get("status", "Unknown")
        protocol = interface.get("proto", "Unknown")

        summary += (
            f"{name} | IP: {ip} | "
            f"Status: {status} | Protocol: {protocol}\n"
        )

    summary += f"{'=' * 50}\n"

    # Print summary
    print(summary)

    # Save report
    report_file = REPORTS / "device_summary.txt"

    report_file.write_text(
        summary,
        encoding="utf-8"
    )

    logging.info("[REPORT_SAVED]")

    print(f"Report saved to: {report_file}")

except Exception as error:
    logging.error(f"[REPORT_FAIL] {error}")
    print(f"Report generation failed: {error}")
    raise SystemExit(1)