import base64

import aiohttp

from metagpt.configs.minimax_image_config import MiniMaxImageConfig


async def minimax_text_to_image(text: str, size: str, config: MiniMaxImageConfig) -> bytes:
    """Generate one PNG with the configured MiniMax H3 image model."""
    endpoints = {
        "global": "https://api.minimax.io/v1/images/generations",
        "cn": "https://api.minimax.cn/v1/images/generations",
    }
    payload = {
        "model": config.model,
        "prompt": text,
        "size": size,
        "response_format": "b64_json",
        "output_format": "png",
    }
    headers = {"Authorization": f"Bearer {config.api_key.get_secret_value()}"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=600)) as session:
        async with session.post(
            endpoints[config.region], headers=headers, json=payload, allow_redirects=False
        ) as response:
            if response.status != 200:
                raise ValueError(f"MiniMax image generation failed with HTTP {response.status}.")
            data = (await response.json()).get("data")
    if not data or not data[0].get("b64_json"):
        raise ValueError("MiniMax image generation returned no image data.")
    return base64.b64decode(data[0]["b64_json"], validate=True)
