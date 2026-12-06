#!/usr/bin/env python3
"""GT - Cambia las contrasenas del panel de los usuarios precargados y cierra
todas las sesiones abiertas.

Se ejecuta en la Pi como usuario `gt`, para que la base conserve su dueno:

    sudo -u gt /opt/gt/venv/bin/python /opt/gt/tools/cambiar_claves.py

Las contrasenas se leen con getpass (no se muestran, no se registran, no se
escriben en disco). Solo se guarda la sal y el hash PBKDF2, con
main.hash_password, el mismo metodo con el que el backend las verifica.
Ctrl+C en cualquier momento cancela sin cambiar nada.
"""

import getpass
import os
import secrets
import sqlite3
import sys

ENV_FILE = "/etc/gt/gt.env"
APP_DIR = "/opt/gt/app"
USERS = ("admin", "bomberos", "salud", "policia")
MIN_LENGTH = 10


def load_env(path: str) -> None:
    """Carga KEY=VALUE para usar el mismo GT_DB_PATH que gt-backend."""
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
    except OSError as error:
        sys.exit(f"no se pudo leer {path}: {error}")


def ask_password(username: str, salt: str, current_hash: str, hash_password) -> str:
    while True:
        first = getpass.getpass(f"Nueva contrasena para '{username}': ")
        if len(first) < MIN_LENGTH:
            print(f"  Debe tener al menos {MIN_LENGTH} caracteres.")
            continue
        if username.lower() in first.lower():
            print("  No debe contener el nombre de usuario.")
            continue
        _, digest = hash_password(first, salt)
        if secrets.compare_digest(digest, current_hash):
            print("  Es la contrasena actual; elige otra.")
            continue
        second = getpass.getpass("Repitela: ")
        if first != second:
            print("  No coinciden. Intenta de nuevo.")
            continue
        return first


def main() -> int:
    load_env(ENV_FILE)
    sys.path.insert(0, APP_DIR)
    from main import DB_PATH, hash_password  # mismo PBKDF2 que el backend

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = {
        row["username"]: row
        for row in conn.execute(
            "SELECT id, username, salt, hash FROM users WHERE username IN (?,?,?,?)",
            USERS,
        )
    }
    missing = [u for u in USERS if u not in rows]
    if missing:
        print(f"No existen los usuarios: {', '.join(missing)}. No se cambio nada.")
        return 1

    print(f"Base de datos: {DB_PATH}")
    print("Elige una contrasena nueva para cada usuario. Ctrl+C cancela sin cambios.\n")
    updates = []
    try:
        for username in USERS:
            row = rows[username]
            password = ask_password(username, row["salt"], row["hash"], hash_password)
            salt, digest = hash_password(password)
            updates.append((salt, digest, row["id"]))
            print(f"  '{username}': lista\n")
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado. No se cambio nada.")
        return 1

    with conn:
        conn.executemany("UPDATE users SET salt=?, hash=? WHERE id=?", updates)
        closed = conn.execute("DELETE FROM sessions").rowcount
    conn.close()
    print(f"Contrasenas actualizadas: {len(updates)}. Sesiones cerradas: {closed}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
