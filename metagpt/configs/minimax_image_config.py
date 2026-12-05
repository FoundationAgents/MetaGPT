from typing import Literal

from pydantic import SecretStr

from metagpt.utils.yaml_model import YamlModel


class MiniMaxImageConfig(YamlModel):
    api_key: SecretStr
    region: Literal["global", "cn"] = "global"
    model: Literal["MiniMax-H3-Image", "MiniMax-H3-Image-Highspeed"] = "MiniMax-H3-Image"
