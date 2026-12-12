import sys
from pathlib import Path
import tempfile
from app import config as cfg
import json
import asyncio
from app.repositories.sqlite import migrate, seed, tx
from app.services.doctor import health, diagnostic


def main(command):
    if command == "doctor":
        print(json.dumps(health(), ensure_ascii=False, indent=2))
    elif command == "seed":
        migrate()
        seed()
        print("Schéma et données fictives prêts.")
    elif command == "smoke":
        from app.schemas import Request, NewStory
        from app.agents.orchestrator import enqueue, worker
        from app.api.routes import new_story

        with tempfile.TemporaryDirectory() as folder:
            cfg.DATA = Path(folder)
            migrate()
            runtime = diagnostic()
            if runtime["errors"]:
                sys.exit(" · ".join(runtime["errors"]))
            with tx() as db:
                story = new_story(
                    db,
                    NewStory(
                        hero="Iris",
                        level="CE2",
                        theme="forest",
                        length=500,
                        interests="Le violon",
                        quest="Réveiller un dragon avec une mélodie",
                    ),
                )
                run = enqueue(
                    db, story["id"], Request(choice=story["profile"]["quest"]), runtime
                )
            asyncio.run(worker(run))
            with tx() as db:
                result = db.one(
                    "select status,error from generation_runs where id=:id",
                    id=run["id"],
                )
                print(result)
                print(
                    db.query(
                        "select stage,provider,model,duration_ms,status from model_calls"
                    )
                )
                for item in db.query("select draft,report from iterations"):
                    print(
                        item["draft"]["title"],
                        item["report"]["word_count"],
                        "mots",
                        item["report"]["total"],
                        "/ 100",
                    )
                if result["status"] != "needs_review":
                    sys.exit(1)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as error:
        sys.exit(
            f"Échec {type(error).__name__}. Vérifier la configuration et make doctor."
        )
