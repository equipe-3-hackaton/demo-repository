import sys
import json
import asyncio
from app.local import manage
from app.repositories.supabase import migrate, seed, tx
from app.services.doctor import health, diagnostic


def main(command):
    if command == "doctor":
        print(json.dumps(health(), ensure_ascii=False, indent=2))
    elif command == "stop":
        manage(stop=True)
    elif command == "seed":
        manage()
        migrate()
        seed()
        print("Schéma et données fictives prêts.")
    elif command == "smoke":
        if diagnostic()["errors"]:
            sys.exit("Configuration incomplète. Vérifier make doctor.")
        from app.schemas import Request
        from app.agents.orchestrator import enqueue, worker

        with tx() as db:
            sid = db.one(
                "select id from stories where hero='Léo' and parent_id is null"
            )["id"]
            run = enqueue(
                db, sid, Request(choice="Descendre par la trappe", feedback="hard")
            )
        asyncio.run(worker(run))
        with tx() as db:
            result = db.one(
                "select id,status,error from generation_runs where id=:id", id=run["id"]
            )
            print(result)
            if result["status"] != "needs_review":
                sys.exit(1)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as error:
        sys.exit(
            f"Échec {type(error).__name__}. Vérifier la configuration et make doctor."
        )
