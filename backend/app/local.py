"""Cluster de démonstration isolé. Jamais de connexion à un serveur local préexistant."""

import os
import subprocess
from .config import DATA, DATABASE

CLUSTER = DATA / "postgres"
SOCKET = DATA / "socket"


def manage(stop=False):
    if DATABASE:
        return
    if os.name == "nt":
        raise RuntimeError("Configurer DATABASE_URL sur Windows.")
    DATA.mkdir(exist_ok=True)
    SOCKET.mkdir(exist_ok=True, mode=0o700)

    def run(*cmd, **kwargs):
        return subprocess.run(cmd, check=True, **kwargs)

    if not (CLUSTER / "PG_VERSION").exists():
        if stop:
            return
        run(
            "initdb",
            "-D",
            CLUSTER,
            "-U",
            "plume",
            "--auth-local=trust",
            "--auth-host=reject",
            "-E",
            "UTF8",
            "--locale=C",
        )
    ctl = ["pg_ctl", "-D", CLUSTER]
    active = subprocess.run([*ctl, "status"], capture_output=True).returncode == 0
    if active and stop:
        run(*ctl, "stop")
    elif not active and not stop:
        run(
            *ctl,
            "-l",
            DATA / "postgres.log",
            "-o",
            f"-h '' -k '{SOCKET}' -p 55439",
            "start",
        )
