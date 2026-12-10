import json
from ntc_templates.parse import parse_output
import getpass
import logging
from pathlib import Path
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException as AuthenticationException,
    NetmikoTimeoutException as NetMikoTimeoutException
)
from paramiko.ssh_exception import SSHException

# Configure logging
LOG = Path("logs/lab.log")
LOG.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG,
    level=logging.INFO,
    format="%(asctime)s %(message)s"
)

def main():
    # Step 3 - Collect credentials securely
    username = input("Enter username: ").strip()
    password = getpass.getpass("Enter password: ")

    if not username or not password:
        print("Username and password cannot be empty.")
        raise SystemExit(1)

    logging.info("[CREDENTIALS_COLLECTED]")

    # Step 4 - Device configuration
    device = {
        "device_type": "cisco_ios",
        "host": "devnetsandboxiosxec9k.cisco.com",
        "port": 22,
        "username": username,
        "password": password,
        "conn_timeout": 30
    }

    connection = None

    # Establish SSH connection
    try:
        print("Connecting to Catalyst 9k...")

        connection = ConnectHandler(**device)

        hostname = connection.find_prompt()

        print("SSH connection successful!")
        print(f"Device prompt: {hostname}")

        logging.info("[CONNECT_OK]")

        # Step 5 - Run show commands
        raw_dir = Path("data/raw")
        raw_dir.mkdir(parents=True, exist_ok=True)

        commands = {
            "show version": "show_version.txt",
            "show ip interface brief": "show_ip_interface_brief.txt",
            "show inventory": "show_inventory.txt"
        }

        for command, filename in commands.items():
            print(f"Running: {command}")

            output = connection.send_command(command)

            file_path = raw_dir / filename
            file_path.write_text(output + "\n", encoding="utf-8")

            logging.info(f"[CMD_RUN:{command}]")

            print(f"Output saved to {file_path}")

        logging.info("[CMD_RUN]")
        print("All show commands completed successfully.")

        # Step 6 - Parse output with NTC Templates
        reports_dir = Path("data/reports")
        reports_dir.mkdir(parents=True, exist_ok=True)

        all_parsed = True

        for command, filename in commands.items():
            try:
                print(f"Parsing: {command}")

                raw_file = raw_dir / filename
                raw_output = raw_file.read_text(encoding="utf-8")

                parsed_data = parse_output(
                    platform="cisco_ios",
                    command=command,
                    data=raw_output
                )

                # Validate structured data
                if not isinstance(parsed_data, (list, dict)) or not parsed_data:
                    raise ValueError("Parsed data is empty or invalid")

                # Verify structured keys and values
                records = (
                    parsed_data
                    if isinstance(parsed_data, list)
                    else [parsed_data]
                )

                if not all(
                    isinstance(record, dict) and record
                    and any(record.values())
                    for record in records
                ):
                    raise ValueError("Invalid structured records")

                # Save structured JSON output
                json_file = reports_dir / filename.replace(".txt", ".json")

                json_file.write_text(
                    json.dumps(parsed_data, indent=4),
                    encoding="utf-8"
                )

                logging.info(f"[PARSE_OK:{command}]")

                print(f"Parsing successful: {command}")
                print(f"Structured data saved to {json_file}")

            except Exception as error:
                all_parsed = False
                logging.error(f"[PARSE_FAIL:{command}] {error}")
                print(f"Parsing failed: {command}")
                print(f"Error: {error}")

        if all_parsed:
            logging.info("[PARSE_OK]")
            print("All commands parsed successfully.")

    except AuthenticationException:
        print("Authentication failed. Check your credentials.")
        logging.error("[CONNECT_FAIL] Authentication failed")

    except NetMikoTimeoutException:
        print("Connection timed out. Check sandbox availability.")
        logging.error("[CONNECT_FAIL] Connection timeout")

    except SSHException:
        print("SSH connection error.")
        logging.error("[CONNECT_FAIL] SSH error")

    except Exception as error:
        print(f"Unexpected error: {type(error).__name__}")
        logging.error("[CONNECT_FAIL] Unexpected error")

    finally:
        if connection is not None:
            connection.disconnect()
            print("SSH connection closed.")


if __name__ == "__main__":
    logging.info("[LAB2-START]")

    try:
        main()
    finally:
        logging.info("[LAB2-END]")