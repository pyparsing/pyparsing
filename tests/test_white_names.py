import pytest

import pyparsing as pp


@pytest.mark.parametrize(
    "char", ["\v", "\x85", "\u2028", "\u2029", "\x1c", "\x1d", "\x1e", "\x1f"]
)
def test_white_unmapped_whitespace(char):
    assert char.isspace()
    expr = pp.White(char, exact=2)
    assert expr.name == f"<U+{ord(char):04X}>"
    assert expr.parse_string(char * 2, parse_all=True).as_list() == [char * 2]
    with pytest.raises(pp.ParseException):
        expr.parse_string("a", parse_all=True)


def test_white_mixed_names():
    expr = pp.White(" \v\u00a0")
    assert expr.name == "<SP><U+000B><NBSP>"
    assert expr.parse_string(" \v\u00a0", parse_all=True).as_list() == [" \v\u00a0"]


def test_white_known_names():
    expr = pp.White(" \n")
    assert expr.name == "<SP><LF>"
    assert expr.parse_string(" \n", parse_all=True).as_list() == [" \n"]
