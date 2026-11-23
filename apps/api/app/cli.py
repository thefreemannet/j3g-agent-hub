import argparse
import os

from app.core.config import Settings
from app.db import session as db
from app.services.accounts import bootstrap_admin


def main() -> None:
    parser = argparse.ArgumentParser(description="J3G Agent Hub administration")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-admin")
    create.add_argument("--email", required=True)
    create.add_argument("--password", required=True)
    create.add_argument("--name", default="Hub Admin")
    args = parser.parse_args()
    settings = Settings()
    migrate_url = os.environ.get("MIGRATE_DATABASE_URL") or settings.database_url
    settings = settings.model_copy(update={"database_url": migrate_url, "auto_create_schema": False})
    db.init_engine(settings)
    if args.command == "create-admin":
        with db.SessionLocal() as session:
            user = bootstrap_admin(session, args.email, args.password, args.name)
            session.commit()
            print(f"created {user.email}")


if __name__ == "__main__":
    main()
