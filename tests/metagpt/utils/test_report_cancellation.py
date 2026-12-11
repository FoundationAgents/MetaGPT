import asyncio

import pytest

from metagpt.utils.report import BlockType, ResourceReporter


@pytest.mark.asyncio
async def test_llm_stream_task_is_cancelled_when_context_is_cancelled():
    reporter = ResourceReporter(block=BlockType.TERMINAL, enable_llm_stream=True, callback_url="")

    async def noop_report(*args, **kwargs):
        return None

    object.__setattr__(reporter, "async_report", noop_report)

    async def run():
        async with reporter:
            await asyncio.sleep(60)

    task = asyncio.create_task(run())
    await asyncio.sleep(0.05)
    stream_task = reporter._llm_task
    assert stream_task is not None and not stream_task.done()

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert stream_task.done()
    assert reporter._llm_task is None
