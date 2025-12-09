#!/usr/bin/env python3
import argparse
import subprocess


PREFIX = "virtual_output"


def run_cmd(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def list_sinks():
    out = run_cmd(["pactl", "list", "short", "sinks"])
    sinks = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            sinks.append(parts[1])
    return sinks


def next_sink_name(prefix=PREFIX):
    sinks = list_sinks()
    max_n = 0
    for name in sinks:
        if name.startswith(prefix + "_"):
            suffix = name[len(prefix) + 1 :]
            if suffix.isdigit():
                n = int(suffix)
                if n > max_n:
                    max_n = n
    return f"{prefix}_{max_n + 1}"


def create_sink(name):
    subprocess.run(
        [
            "pactl",
            "load-module",
            "module-null-sink",
            f"sink_name={name}",
            f"sink_properties=device.description={name}",
        ],
        check=True,
        capture_output=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", "-n", help="Nome do sink (opcional)")
    args = parser.parse_args()

    sink_name = args.name or next_sink_name()
    create_sink(sink_name)

    # saída mínima solicitada
    print(sink_name)


if __name__ == "__main__":
    main()
