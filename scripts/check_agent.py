import asyncio
from app.providers.antigravity import run
from app.schemas import Plan
from app.repositories.supabase import tx, state, dump
from app.providers.base import PROMPTS
from app.services.canon import check_scenes


async def main():
    with tx() as db:
        story = state(
            db,
            db.one("select id from stories where hero='Léo' and parent_id is null")[
                "id"
            ],
        )
    prompt = (PROMPTS / "common.v1.txt").read_text() + (
        PROMPTS / "architect.v1.txt"
    ).read_text()
    result, usage = await run(
        prompt + dump(dict(story=story, choice="Prévenir la reine")), Plan, "", []
    )
    plan = Plan.model_validate(result)
    check_scenes(story, plan.model_dump())
    print(plan.title, usage)


if __name__ == "__main__":
    asyncio.run(main())
