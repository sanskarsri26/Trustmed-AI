"""Register the verified local TrustMedAI snapshot in PostgreSQL."""

import json

from sqlalchemy.exc import IntegrityError, OperationalError

from trustmed.db.import_options import parser_for_import
from trustmed.db.importer import prepare_import
from trustmed.db.repositories import import_snapshot
from trustmed.db.session import database_engine, session_factory
from trustmed.retrieval.config import load_retrieval_config


def main():
    parser = parser_for_import(__doc__)
    args = parser.parse_args()
    try:
        prepared = prepare_import(args, load_retrieval_config(args.config).dense)
        if args.dry_run:
            print(
                json.dumps({"validated": {t.name: len(v) for t, v in prepared.items()}}, indent=2)
            )
            return
        engine = database_engine()
        try:
            with session_factory(engine).begin() as session:
                counts = import_snapshot(session, prepared)
        finally:
            engine.dispose()
    except IntegrityError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        parser.error(f"Import rolled back: constraint violation ({constraint or 'unknown'})")
    except OperationalError:
        parser.error("PostgreSQL connection failed. Check the engine and database environment.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(f"Import rejected: {exc}")
    print(json.dumps({"release_id": args.release_id, "tables": counts}, indent=2))


if __name__ == "__main__":
    main()
