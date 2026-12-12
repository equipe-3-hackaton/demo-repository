from app.schemas import Draft
from app.services.canon import check_draft


async def write(task, context):
    result = await task.call("writer", Draft, context)
    check_draft(context["story"], result)
    return result
