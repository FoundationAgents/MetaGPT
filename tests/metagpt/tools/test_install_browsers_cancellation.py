#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Cancelling _install_browsers must kill the playwright install child."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from metagpt.tools import web_browser_engine_playwright as module


@pytest.mark.asyncio
async def test_cancelled_install_kills_child_process():
    hanging = asyncio.StreamReader()  # never fed: readline() blocks
    process = MagicMock()
    process.stdout = hanging
    process.stderr = asyncio.StreamReader()
    process.wait = AsyncMock(return_value=-9)

    module._install_cache.discard("chromium")
    with patch.object(
        module.asyncio, "create_subprocess_exec", AsyncMock(return_value=process)
    ):
        task = asyncio.create_task(module._install_browsers("chromium"))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    process.kill.assert_called_once()
    process.wait.assert_awaited()
    # The browser must not be marked installed after a cancelled install.
    assert "chromium" not in module._install_cache
