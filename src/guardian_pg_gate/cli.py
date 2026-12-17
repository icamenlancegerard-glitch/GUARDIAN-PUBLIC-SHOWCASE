"""Command-line installer for the PostgreSQL permit gate."""
from __future__ import annotations

import argparse
import os
import sys

import psycopg

from . import install_schema, __version__


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="guardian-pg-gate",
        description="Install the Guardian PostgreSQL single-use permit reference schema.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    install = subparsers.add_parser("install", help="install schema and database roles")
    install.add_argument(
        "--dsn-env",
        default="PG_DSN",
        help="environment variable containing the administrator DSN (default: PG_DSN)",
    )
    args = parser.parse_args()
    dsn = os.environ.get(args.dsn_env)
    if not dsn:
        parser.error(f"environment variable {args.dsn_env!r} is not set")
    try:
        with psycopg.connect(dsn) as conn:
            install_schema(conn)
        print("Installed guardian_gate schema and roles.")
        print("Provision separate login roles and grant them guardian_gate_issuer or guardian_gate_executor.")
        return 0
    except Exception as exc:
        print(f"Installation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
