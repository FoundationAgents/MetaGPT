import base64

import pytest

from metagpt.config2 import config
from metagpt.configs.minimax_image_config import MiniMaxImageConfig
from metagpt.learn.text_to_image import text_to_image
from metagpt.tools.minimax_text_to_image import minimax_text_to_image
from metagpt.utils.s3 import S3


@pytest.mark.asyncio
async def test_minimax_image_skill(mocker):
    options = MiniMaxImageConfig(api_key="test", region="cn", model="MiniMax-H3-Image-Highspeed")
    cfg = config.model_copy(update={"minimax_image": options})
    encoded = base64.b64encode(b"image").decode()
    mocker.patch.object(S3, "cache", return_value=None)
    factory = mocker.patch("metagpt.tools.minimax_text_to_image.aiohttp.ClientSession")
    session = factory.return_value.__aenter__.return_value
    session.post = mocker.MagicMock()
    response = session.post.return_value.__aenter__.return_value
    response.status = 200
    response.json.return_value = {"data": [{"b64_json": encoded}]}

    assert await text_to_image("A kite", config=cfg) == "data:image/png;base64," + encoded
    assert factory.call_args.kwargs["timeout"].total == 600
    session.post.assert_called_once_with(
        "https://api.minimax.cn/v1/images/generations",
        headers={"Authorization": "Bearer test"},
        json={
            "model": "MiniMax-H3-Image-Highspeed",
            "prompt": "A kite",
            "size": "auto",
            "response_format": "b64_json",
            "output_format": "png",
        },
        allow_redirects=False,
    )


@pytest.mark.asyncio
async def test_rejected_image(mocker):
    options = MiniMaxImageConfig(api_key="test")
    factory = mocker.patch("metagpt.tools.minimax_text_to_image.aiohttp.ClientSession")
    session = factory.return_value.__aenter__.return_value
    session.post = mocker.MagicMock()
    response = session.post.return_value.__aenter__.return_value
    response.status = 200
    response.json.return_value = {"data": [{"error": {"message": "Rejected"}}]}

    with pytest.raises(ValueError, match="no image data"):
        await minimax_text_to_image("A kite", "1024x1024", options)
    assert session.post.call_count == 1
    assert session.post.call_args.args == ("https://api.minimax.io/v1/images/generations",)
    assert session.post.call_args.kwargs["json"]["model"] == "MiniMax-H3-Image"
    assert session.post.call_args.kwargs["json"]["size"] == "1024x1024"
