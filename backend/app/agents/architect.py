from app.schemas import Plan
from app.services.canon import check_scenes


async def plan(task, context):
    result = await task.call("architect", Plan, context)
    check_scenes(context["story"], result)
    return result
