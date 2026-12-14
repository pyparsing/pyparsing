#
# test cases adapted from apache/iceberg-python's row filter parser tests
# (tests/expressions/test_parser.py)
#
# iceberg-python builds Iceberg expression objects in its parse actions, so the
# grammar below is a standalone version of the same row filter syntax whose parse
# actions return plain tuples. This lets pyparsing be tested against the way
# iceberg-python uses it, without depending on iceberg-python.
#
import re

import pytest

import pyparsing as pp

ppc = pp.pyparsing_common

FLIPPED_OP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "=": "=", "!=": "!="}
NORMALIZED_OP = {"==": "=", "<>": "!="}


def make_row_filter_parser() -> pp.ParserElement:
    AND, OR, NOT, IS, IN, NULL, NAN, LIKE, BETWEEN = map(
        pp.CaselessKeyword, "and or not is in null nan like between".split()
    )

    unquoted_identifier = pp.Word(pp.alphas + "_", pp.alphanums + "_$")
    quoted_identifier = pp.QuotedString('"', esc_quote="\\")

    def reject_dotted_name(s, loc, t):
        if "." in t[0]:
            raise pp.ParseException(s, loc, "quoted identifier may not contain '.'")

    quoted_identifier.add_parse_action(reject_dotted_name)
    identifier = unquoted_identifier | quoted_identifier
    column = (
        pp.DelimitedList(identifier, delim=".")
        .set_name("a column name")
        .add_parse_action(lambda t: ".".join(t))
    )

    string = (
        pp.sgl_quoted_string.copy()
        .set_name("a quoted string")
        .add_parse_action(lambda t: t[0][1:-1].replace("''", "'"))
    )
    decimal = ppc.real().set_name("a decimal number")
    integer = ppc.signed_integer().set_name("an integer")
    boolean = (
        pp.one_of("true false", caseless=True)
        .set_name("a boolean")
        .add_parse_action(lambda t: t[0].lower() == "true")
    )
    literal = (string | decimal | integer | boolean).set_name("a literal value")
    literal_list = (
        pp.DelimitedList(string)
        | pp.DelimitedList(decimal)
        | pp.DelimitedList(integer)
        | pp.DelimitedList(boolean)
    ).set_name("a non-empty list of literals")

    comparison_op = pp.one_of("< <= > >= = == != <>").set_name("a comparison operator")
    comparison_op.add_parse_action(lambda t: NORMALIZED_OP.get(t[0], t[0]))
    column_first = (column + comparison_op + literal).add_parse_action(
        lambda t: (t[1], t[0], t[2])
    )
    literal_first = (literal + comparison_op + column).add_parse_action(
        lambda t: (FLIPPED_OP[t[1]], t[2], t[0])
    )
    comparison = column_first | literal_first

    between = (column + BETWEEN + literal + AND + literal).add_parse_action(
        lambda t: ("between", t[0], t[2], t[4])
    )
    null_check = (column + IS + pp.Opt(NOT)("negated") + NULL).add_parse_action(
        lambda t: ("not_null" if t.negated else "is_null", t[0])
    )
    nan_check = (column + IS + pp.Opt(NOT)("negated") + NAN).add_parse_action(
        lambda t: ("not_nan" if t.negated else "is_nan", t[0])
    )
    in_check = (
        column
        + pp.Opt(NOT)("negated")
        + IN
        + pp.Suppress("(")
        + pp.Group(literal_list)("values")
        + pp.Suppress(")")
    ).add_parse_action(
        lambda t: ("not_in" if t.negated else "in", t[0], tuple(t["values"]))
    )

    def like_to_tuple(t):
        # only a trailing, unescaped '%' wildcard is supported
        pattern = t.pattern
        if re.search(r"(?<!\\)%.", pattern) or pattern.startswith("%"):
            raise ValueError("LIKE only supports a '%' wildcard at the end of a string")
        if re.search(r"(?<!\\)%$", pattern):
            expr = ("starts_with", t[0], pattern[:-1].replace("\\%", "%"))
        else:
            expr = ("=", t[0], pattern.replace("\\%", "%"))
        return ("not", expr) if t.negated else expr

    like_check = (
        column + pp.Opt(NOT)("negated") + LIKE + string("pattern")
    ).add_parse_action(like_to_tuple)

    boolean_predicate = boolean.copy().add_parse_action(
        lambda t: ("true",) if t[0] else ("false",)
    )
    predicate = (
        between
        | comparison
        | in_check
        | null_check
        | nan_check
        | like_check
        | boolean_predicate
    ).set_name("a predicate")

    return pp.infix_notation(
        predicate,
        [
            (pp.Suppress(NOT), 1, pp.OpAssoc.RIGHT, lambda t: ("not", t[0][0])),
            (pp.Suppress(AND), 2, pp.OpAssoc.LEFT, lambda t: ("and", *t[0])),
            (pp.Suppress(OR), 2, pp.OpAssoc.LEFT, lambda t: ("or", *t[0])),
        ],
    ).set_name("a row filter")


row_filter = make_row_filter_parser()


@pytest.fixture(params=["default", "packrat"])
def memoization(request):
    # iceberg-python enables packrat parsing, so run every case with and without it
    if request.param == "packrat":
        pp.ParserElement.enable_packrat(force=True)
    yield request.param
    if request.param == "packrat":
        pp.ParserElement.disable_memoization()


def parse(text):
    return row_filter.parse_string(text, parse_all=True)[0]


# fmt: off
@pytest.mark.parametrize(
    "text, expected",
    [
        ("true", ("true",)),
        ("false", ("false",)),
        ('"foo" = TRUE', ("=", "foo", True)),
        ("_foo = true", ("=", "_foo", True)),
        ("foo == FALSE", ("=", "foo", False)),
        ("foo is null", ("is_null", "foo")),
        ("foo IS NOT NULL", ("not_null", "foo")),
        ("foo IS NAN", ("is_nan", "foo")),
        ("foo is not NaN", ("not_nan", "foo")),
        ("foo < 5", ("<", "foo", 5)),
        ("'a' > foo", ("<", "foo", "a")),
        ("foo <= 5", ("<=", "foo", 5)),
        ("'a' >= foo", ("<=", "foo", "a")),
        ("foo > 5", (">", "foo", 5)),
        ("'a' < foo", (">", "foo", "a")),
        ("foo >= 5", (">=", "foo", 5)),
        ("'a' <= foo", (">=", "foo", "a")),
        ("5 == foo", ("=", "foo", 5)),
        ("foo != 5", ("!=", "foo", 5)),
        ("foo <> 'a'", ("!=", "foo", "a")),
        ("foo in (5, 6, 7)", ("in", "foo", (5, 6, 7))),
        ("foo IN ('a', 'b', 'c')", ("in", "foo", ("a", "b", "c"))),
        ("foo not in (5, 6, 7)", ("not_in", "foo", (5, 6, 7))),
        ("foo in (true, false)", ("in", "foo", (True, False))),
        ("foo LIKE 'data'", ("=", "foo", "data")),
        ("foo LIKE 'data\\%'", ("=", "foo", "data%")),
        ("foo LIKE 'data%'", ("starts_with", "foo", "data")),
        ("foo LIKE 'some \\% data%'", ("starts_with", "foo", "some % data")),
        ("foo NOT LIKE 'data%'", ("not", ("starts_with", "foo", "data"))),
        ("foo.bar = 'data'", ("=", "foo.bar", "data")),
        ("location.x < 52.00", ("<", "location.x", 52.0)),
        ("contact.email = 'test@example.com'", ("=", "contact.email", "test@example.com")),
        ('"Foo Bar" = \'data\'', ("=", "Foo Bar", "data")),
        ("foo between 1 and 3", ("between", "foo", 1, 3)),
        ("foo between 1.0 and 4.0", ("between", "foo", 1.0, 4.0)),
        ("foo between '2025-05-10' and '2025-05-12'", ("between", "foo", "2025-05-10", "2025-05-12")),
        ("5 <= foo and foo < 10", ("and", (">=", "foo", 5), ("<", "foo", 10))),
        ("not 5 <= foo and foo < 10", ("and", ("not", (">=", "foo", 5)), ("<", "foo", 10))),
        ("5 <= foo and not foo < 10", ("and", (">=", "foo", 5), ("not", ("<", "foo", 10)))),
        ("foo < 5 or not 10 < foo", ("or", ("<", "foo", 5), ("not", (">", "foo", 10)))),
        (
            "foo is not null and foo < 5 or 10 < foo",
            ("or", ("and", ("not_null", "foo"), ("<", "foo", 5)), (">", "foo", 10)),
        ),
        (
            "foo is null or 5 <= foo and foo < 10",
            ("or", ("is_null", "foo"), ("and", (">=", "foo", 5), ("<", "foo", 10))),
        ),
        (
            "foo is not null and (foo < 5 or 10 < foo)",
            ("and", ("not_null", "foo"), ("or", ("<", "foo", 5), (">", "foo", 10))),
        ),
        (
            "(foo is null) or (5 <= foo) and not(foo < 10)",
            ("or", ("is_null", "foo"), ("and", (">=", "foo", 5), ("not", ("<", "foo", 10)))),
        ),
        (
            "foo = 1 and bar = 2 and baz = 3",
            ("and", ("=", "foo", 1), ("=", "bar", 2), ("=", "baz", 3)),
        ),
        (
            "foo = 1 or foo = 2 or foo = 3",
            ("or", ("=", "foo", 1), ("=", "foo", 2), ("=", "foo", 3)),
        ),
        ("true and foo = 1", ("and", ("true",), ("=", "foo", 1))),
        ("not false", ("not", ("false",))),
    ],
)
# fmt: on
def test_row_filter(memoization, text, expected):
    assert parse(text) == expected


def test_row_filter_keeps_literal_types(memoization):
    assert type(parse("foo between 1 and 3")[2]) is int
    assert type(parse("foo between 1.0 and 4.0")[2]) is float


# fmt: off
@pytest.mark.parametrize(
    "text, loc",
    [
        ("foo = ", 6),
        ("foo in (1, 'a')", 9),
        ("foo not in (5, 'a')", 13),
        ("'foo.bar'.baz = 'data'", 9),
        ("foo = 1 and lower(bar) = '2'", 8),
        ("a = 1 and", 6),
        ("foo is", 6),
        ("(foo = 1", 8),
    ],
)
# fmt: on
def test_row_filter_error_location(memoization, text, loc):
    # parse errors should be reported where parsing failed, not at the start of the
    # failing operand (regression in 3.3.3, see Issue #672)
    with pytest.raises(pp.ParseException) as exc_info:
        parse(text)
    assert exc_info.value.loc == loc


@pytest.mark.parametrize(
    "text, message",
    [
        ("id =", "Expected a literal value"),
        ("id IN ()", "Expected a non-empty list of literals"),
        ("id between 1", "Expected CaselessKeyword 'and'"),
    ],
)
def test_row_filter_error_message(memoization, text, message):
    with pytest.raises(pp.ParseException, match=re.escape(message)):
        parse(text)


@pytest.mark.parametrize(
    "text", ["foo LIKE '%data%'", "foo LIKE 'da%ta'", "foo LIKE '%data'"]
)
def test_row_filter_parse_action_exception(memoization, text):
    with pytest.raises(ValueError, match="LIKE only supports"):
        parse(text)


def test_row_filter_quoted_column_with_dots(memoization):
    with pytest.raises(pp.ParseException):
        parse("\"foo.bar\".baz = 'data'")
