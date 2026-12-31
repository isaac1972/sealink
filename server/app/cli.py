"""Administrative command line:  python -m app.cli <command> [--options]"""

from __future__ import annotations

import argparse
import getpass
import sys

from . import db, security, services
from .settings import Settings


def _conn(settings: Settings):
    settings.require_data_dir()
    conn = db.connect(settings.db_path)
    db.migrate(conn)
    return conn


def _password(args: argparse.Namespace) -> str:
    if args.password:
        return args.password
    while True:
        first = getpass.getpass("Password (min 8 caratteri): ")
        if len(first) >= 8:
            break
        print("Troppo corta.", file=sys.stderr)
    if first != getpass.getpass("Ripeti la password: "):
        sys.exit("Le password non coincidono.")
    return first


def cmd_init_db(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    print(f"Database pronto: {settings.db_path} (schema v{version})")
    users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if users == 0 and args.admin_email:
        uid = services.create_user(conn, args.admin_email, args.admin_name or "Amministratore", _password(args), is_admin=True)
        print(f"Amministratore creato (id {uid}): {args.admin_email}")
    elif users == 0:
        print("Nessun utente: crea l'amministratore con  python -m app.cli create-user --email you@example.com --admin")
    conn.close()
    return 0


def cmd_create_user(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    if conn.execute("SELECT 1 FROM users WHERE email = ?", (args.email.strip().lower(),)).fetchone():
        print("Esiste già un utente con questa email.", file=sys.stderr)
        return 1
    uid = services.create_user(conn, args.email, args.name or args.email.split("@")[0], _password(args), is_admin=args.admin)
    conn.close()
    print(f"Utente creato (id {uid}): {args.email}")
    return 0


def cmd_list_users(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    for row in conn.execute("SELECT id, email, name, is_admin, disabled FROM users ORDER BY id"):
        flags = ("admin " if row["is_admin"] else "") + ("DISABILITATO" if row["disabled"] else "")
        print(f"{row['id']:>4}  {row['email']:<36} {row['name']:<24} {flags}")
    conn.close()
    return 0


def _boat_id(conn, ref: str) -> int:
    row = conn.execute("SELECT id FROM boats WHERE id = ? OR name = ?", (ref, ref)).fetchone()
    if row is None:
        sys.exit(f"Imbarcazione non trovata: {ref}")
    return row["id"]


def cmd_create_boat(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    owner = conn.execute("SELECT id FROM users WHERE email = ?", (args.owner.strip().lower(),)).fetchone()
    if owner is None:
        sys.exit(f"Proprietario inesistente: {args.owner} (crea prima l'utente)")
    boat_id = services.create_boat(conn, args.name, owner["id"])
    conn.close()
    print(f"Imbarcazione creata (id {boat_id}): {args.name} — proprietario {args.owner}")
    return 0


def cmd_add_member(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    boat_id = _boat_id(conn, args.boat)
    try:
        services.add_member(conn, boat_id, args.email, args.role)
    except (LookupError, ValueError) as exc:
        sys.exit(str(exc))
    conn.close()
    print(f"{args.email} è ora {args.role} della barca {boat_id}")
    return 0


def cmd_provision_gateway(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    boat_id = _boat_id(conn, args.boat)
    gateway_id, token = services.provision_gateway(conn, boat_id, args.name or "Gateway")
    conn.close()
    print(f"Gateway creato per la barca {boat_id}: id {gateway_id}")
    print("\nToken (mostrato UNA SOLA VOLTA, custodiscilo):")
    print(f"  {token}")
    print("\nIncolla in firmware/gateway/gateway-secret.h:")
    print(f'  #define SERVER_URL    "{settings.origin}/api/v1/ingest"')
    print(f'  #define GATEWAY_TOKEN "{token}"')
    return 0


def cmd_list_gateways(args: argparse.Namespace, settings: Settings) -> int:
    conn = _conn(settings)
    boat_id = _boat_id(conn, args.boat) if args.boat else None
    rows = conn.execute(
        "SELECT g.id, g.boat_id, g.name, g.firmware, g.last_seen FROM gateways g" + (" WHERE g.boat_id = ?" if boat_id else ""),
        (boat_id,) if boat_id else (),
    ).fetchall()
    for g in rows:
        print(f"barca {g['boat_id']:>3}  {g['id']}  {g['name']:<16} fw {g['firmware'] or '-':<10} last {g['last_seen'] or 'mai'}")
    conn.close()
    return 0


def cmd_rotate(args: argparse.Namespace, settings: Settings) -> int:
    """Revokes a gateway and prints a replacement token."""
    conn = _conn(settings)
    row = conn.execute("SELECT boat_id, name FROM gateways WHERE id = ?", (args.gateway_id,)).fetchone()
    if row is None:
        sys.exit("Gateway non trovato")
    services.revoke_gateway(conn, args.gateway_id)
    gateway_id, token = services.provision_gateway(conn, row["boat_id"], row["name"])
    conn.close()
    print(f"Vecchio token revocato. Nuovo gateway {gateway_id}, token:")
    print(f"  {token}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boatmon", description="Amministrazione server boatmon")
    parser.add_argument("--data-dir", help="override BOATMON_DATA_DIR")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init-db", help="crea/migra il database")
    p.add_argument("--admin-email"); p.add_argument("--admin-name"); p.add_argument("--password")
    p.set_defaults(fn=cmd_init_db)

    p = sub.add_parser("create-user", help="crea un utente")
    p.add_argument("--email", required=True); p.add_argument("--name"); p.add_argument("--password"); p.add_argument("--admin", action="store_true")
    p.set_defaults(fn=cmd_create_user)

    p = sub.add_parser("list-users", help="elenca gli utenti"); p.set_defaults(fn=cmd_list_users)

    p = sub.add_parser("create-boat", help="crea un'imbarcazione con un proprietario")
    p.add_argument("--name", required=True); p.add_argument("--owner", required=True, help="email del proprietario")
    p.set_defaults(fn=cmd_create_boat)

    p = sub.add_parser("add-member", help="aggiunge un utente a una barca")
    p.add_argument("--boat", required=True, help="id o nome"); p.add_argument("--email", required=True)
    p.add_argument("--role", default="viewer", choices=security.ROLES)
    p.set_defaults(fn=cmd_add_member)

    p = sub.add_parser("provision-gateway", help="crea un gateway e stampa il token")
    p.add_argument("--boat", required=True, help="id o nome"); p.add_argument("--name", default="Gateway")
    p.set_defaults(fn=cmd_provision_gateway)

    p = sub.add_parser("list-gateways", help="elenca i gateway"); p.add_argument("--boat"); p.set_defaults(fn=cmd_list_gateways)

    p = sub.add_parser("rotate-token", help="revoca un gateway e crea il sostituto")
    p.add_argument("--gateway-id", required=True); p.set_defaults(fn=cmd_rotate)

    args = parser.parse_args(argv)
    if args.data_dir:
        import os

        os.environ["BOATMON_DATA_DIR"] = args.data_dir
    return args.fn(args, Settings.from_env())


if __name__ == "__main__":
    sys.exit(main())
