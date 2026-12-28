from metagpt.utils.common import OutputParser


def test_parse_blocks_single_line_block() -> None:
    assert OutputParser.parse_blocks("## title") == {"title": ""}


def test_parse_blocks_single_line_trailing_colon() -> None:
    assert OutputParser.parse_blocks("## title:") == {"title": ""}


def test_parse_blocks_empty_title() -> None:
    assert OutputParser.parse_blocks("## \nbody") == {"": "body"}
