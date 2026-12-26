import asyncio

import pytest

from metagpt.actions import Action
from metagpt.roles.role import Role, RoleReactMode
from metagpt.utils.common import any_to_str


class FirstStep(Action):
    async def run(self, history):
        return "first step"


class SecondStep(Action):
    async def run(self, history):
        return "second step"


def pause_first_step(monkeypatch):
    entered = asyncio.Event()
    resume = asyncio.Event()

    async def pause_once(self, history):
        if not entered.is_set():
            entered.set()
            await resume.wait()
        return "first step"

    monkeypatch.setattr(FirstStep, "run", pause_once)
    return entered, resume


@pytest.mark.asyncio
@pytest.mark.parametrize("steps", [[FirstStep], [FirstStep, SecondStep]])
async def test_overlapping_run_does_not_change_the_active_turn(monkeypatch, steps):
    entered, resume = pause_first_step(monkeypatch)
    role = Role()
    role.set_actions(steps)
    role._set_react_mode(RoleReactMode.BY_ORDER.value)
    active = asyncio.create_task(role.run("first request"))
    try:
        await asyncio.wait_for(entered.wait(), timeout=5)
        with pytest.raises(RuntimeError, match="already running"):
            await role.run("overlapping request")
        assert [msg.content for msg in role.get_memories()] == ["first request"]
        assert role.rc.msg_buffer.empty()
        assert "_run_in_progress" not in role.model_dump()
        # An unrelated role need not wait for this one.
        assert (await Role(actions=[FirstStep()]).run("independent request")).content == "first step"
    finally:
        resume.set()
        await active

    assert [msg.cause_by for msg in role.get_memories()[1:]] == [any_to_str(step) for step in steps]
    assert (await role.run("later request")).cause_by == any_to_str(steps[-1])


@pytest.mark.asyncio
async def test_cancelled_run_releases_the_role(monkeypatch):
    entered, _ = pause_first_step(monkeypatch)
    role = Role(actions=[FirstStep()])
    active = asyncio.create_task(role.run("interrupted request"))
    try:
        await asyncio.wait_for(entered.wait(), timeout=5)
    finally:
        active.cancel()
        with pytest.raises(asyncio.CancelledError):
            await active

    assert (await role.run("later request")).content == "first step"


@pytest.mark.asyncio
async def test_failed_run_releases_the_role(monkeypatch):
    role = Role(actions=[FirstStep()])

    async def fail(self, history):
        raise ValueError("action failed")

    with monkeypatch.context() as patch:
        patch.setattr(FirstStep, "run", fail)
        with pytest.raises(Exception, match="action failed"):
            await role.run("failed request")

    assert role.get_memories() == []
    assert (await role.run("retry")).content == "first step"
