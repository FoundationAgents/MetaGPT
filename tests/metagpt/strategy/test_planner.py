import asyncio
import contextvars
import json

import pytest

from metagpt.actions.di.write_plan import WritePlan
from metagpt.schema import Plan, Task
from metagpt.strategy.planner import Planner
from metagpt.strategy.task_type import TaskType

MOCK_TASK_MAP = {
    "1": Task(
        task_id="1",
        instruction="test instruction for finished task",
        task_type=TaskType.EDA.type_name,
        dependent_task_ids=[],
        code="some finished test code",
        result="some finished test result",
        is_finished=True,
    ),
    "2": Task(
        task_id="2",
        instruction="test instruction for current task",
        task_type=TaskType.DATA_PREPROCESS.type_name,
        dependent_task_ids=["1"],
    ),
}
MOCK_PLAN = Plan(
    goal="test goal",
    tasks=list(MOCK_TASK_MAP.values()),
    task_map=MOCK_TASK_MAP,
    current_task_id="2",
)


def test_planner_get_plan_status():
    planner = Planner(plan=MOCK_PLAN)
    status = planner.get_plan_status()

    assert "some finished test code" in status
    assert "some finished test result" in status
    assert "test instruction for current task" in status
    assert TaskType.DATA_PREPROCESS.value.guidance in status  # current task guidance


@pytest.mark.asyncio
async def test_overlapping_update_plan_calls_keep_goal_and_tasks_together(monkeypatch):
    goal = contextvars.ContextVar("goal", default="")
    delay = contextvars.ContextVar("delay", default=0.0)

    async def stub_write_plan(self, context, max_tasks=5, **kwargs):
        await asyncio.sleep(delay.get())
        tasks = [
            {
                "task_id": str(i),
                "dependent_task_ids": [],
                "instruction": f"{goal.get()} task {i}",
                "task_type": "other",
            }
            for i in (1, 2)
        ]
        return json.dumps(tasks)

    monkeypatch.setattr(WritePlan, "run", stub_write_plan)

    async def update(planner, planner_goal, planner_delay):
        goal.set(planner_goal)
        delay.set(planner_delay)
        await planner.update_plan(goal=planner_goal)

    planner = Planner(goal="", auto_run=True)
    # The first call's model reply arrives after the second call has finished.
    await asyncio.gather(update(planner, "G1", 0.2), update(planner, "G2", 0.0))

    assert planner.plan.goal == "G2"
    assert [task.instruction for task in planner.plan.tasks] == ["G2 task 1", "G2 task 2"]
