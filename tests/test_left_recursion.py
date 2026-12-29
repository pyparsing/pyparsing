import pytest

import pyparsing as pp


@pytest.fixture(params=[None, 1, 4])
def left_recursion(request):
    with pp.pyparsing_test.reset_pyparsing_context():
        previous_memos = pp.ParserElement.recursion_memos
        try:
            pp.ParserElement.enable_left_recursion(
                cache_size_limit=request.param, force=True
            )
            yield
        finally:
            pp.ParserElement.disable_memoization()
            pp.ParserElement.recursion_memos = previous_memos


@pytest.mark.parametrize("length", [1, 3, 5, 9])
def test_indirect_left_and_right_recursion(left_recursion, length):
    # Issue #451: introducing a Forward must not change the accepted language.
    indirect = pp.Forward()
    production = pp.Forward()
    production <<= indirect + "a" + indirect
    indirect <<= production | "b"

    direct = pp.Forward()
    direct <<= direct + "a" + direct | "b"

    text = "ba" * (length // 2) + "b"
    expected = direct.parse_string(text, parse_all=True).as_list()
    assert indirect.parse_string(text, parse_all=True).as_list() == expected


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_indirect_left_recursion_grows_completed_matches(left_recursion, depth):
    expression = pp.Forward()
    production = expression
    for _ in range(depth):
        production = pp.Forward(production)
    expression <<= production + "a" | "b"

    for text in ["b", "ba", "baaaa"]:
        assert expression.parse_string(text, parse_all=True).as_list() == list(text)


def test_indirect_left_recursion_parse_actions(left_recursion):
    expression = pp.Forward()
    production = pp.Forward()
    number = pp.Word(pp.nums).set_parse_action(lambda t: int(t[0]))
    production <<= (expression + "+" + number).set_parse_action(lambda t: t[0] + t[2])
    expression <<= production | number

    assert expression.parse_string("1+2+3+4", parse_all=True).as_list() == [10]
    # Lookahead clears its positional tokens; the cached result must remain
    # intact for the real match that follows it.
    lookahead = pp.FollowedBy(expression) + expression
    assert lookahead.parse_string("2+3+4", parse_all=True).as_list() == [9]


def test_indirect_left_recursion_grouping(left_recursion):
    expression = pp.Forward()
    production = pp.Forward()
    production <<= pp.Group(expression) + "+" + pp.Word(pp.nums)
    expression <<= production | pp.Word(pp.nums)

    assert expression.parse_string("1+2+3", parse_all=True).as_list() == [
        [["1"], "+", "2"],
        "+",
        "3",
    ]


def test_indirect_left_recursion_scan(left_recursion):
    expression = pp.Forward()
    production = pp.Forward()
    production <<= expression + "a"
    expression <<= production | "b"

    assert [
        (tokens.as_list(), start, end)
        for tokens, start, end in expression.scan_string("!baaa?baa!")
    ] == [(["b", "a", "a", "a"], 1, 5), (["b", "a", "a"], 6, 9)]


def test_indirect_left_recursion_recovers_after_failure(left_recursion):
    expression = pp.Forward()
    production = pp.Forward()
    production <<= expression + "a"
    expression <<= production | "b"

    with pytest.raises(pp.ParseException):
        expression.parse_string("c", parse_all=True)
    assert expression.parse_string("baaa", parse_all=True).as_list() == list("baaa")


def test_indirect_left_recursion_fatal_action(left_recursion):
    expression = pp.Forward()
    production = pp.Forward()
    number = pp.Word(pp.nums).set_parse_action(lambda t: int(t[0]))
    production <<= (expression + "+" + number).add_condition(
        lambda t: t[-1] != 0, fatal=True, message="zero is not allowed"
    )
    expression <<= production | number

    with pytest.raises(pp.ParseFatalException, match="zero is not allowed"):
        expression.parse_string("1+0", parse_all=True)
    assert expression.parse_string("1+2", parse_all=True).as_list() == [1, "+", 2]


def test_independent_forward_reuses_memo_during_seed_growth(left_recursion):
    calls = []
    independent = pp.Forward(pp.Empty().add_parse_action(lambda: calls.append(None)))
    expression = pp.Forward()
    expression <<= (independent + expression + "a") | "b"

    assert expression.parse_string("baaa", parse_all=True).as_list() == list("baaa")
    assert len(calls) == 1


def test_nested_parse_in_action(left_recursion):
    # A nested parse resets the memo, but the outer expansion is still active.
    word = pp.Forward()

    def expand_alias(tokens):
        if tokens[0] == "alias":
            return word.parse_string("value", parse_all=True)

    word <<= pp.Word(pp.alphas).set_parse_action(expand_alias)
    assert word.parse_string("alias", parse_all=True).as_list() == ["value"]


def test_intermediate_forwards_do_not_repeat_seed_search(left_recursion):
    calls = []
    expression = pp.Forward()
    production = pp.Forward(expression).set_parse_action(
        lambda: calls.append(None), call_during_try=True
    )
    depth = 8
    for _ in range(depth - 1):
        production = pp.Forward(production)
    expression <<= production + "a" | "b"

    text = "baaaa"
    assert expression.parse_string(text, parse_all=True).as_list() == list(text)
    # Each wrapper can peek and match per seed. Avoid doubling the number
    # of searches for every additional wrapper.
    assert len(calls) <= 2 * depth * len(text)


def test_independent_failed_forward_reuses_memo(left_recursion):
    calls = []
    probe = pp.Empty().set_parse_action(
        lambda: calls.append(None), call_during_try=True
    )
    shared = pp.Forward(probe + "x")
    choice = pp.Forward((shared + "a") | (shared + "b"))

    with pytest.raises(pp.ParseException):
        choice.parse_string("z", parse_all=True)
    assert len(calls) == 1


def test_forward_preserves_empty_dict(left_recursion):
    fields = pp.Forward(pp.Dict(pp.Empty()))
    row = pp.Group(fields)("row")

    assert row.parse_string("").as_dict() == {"row": {}}
    assert (pp.FollowedBy(fields) + row).parse_string("").as_dict() == {"row": {}}


def test_forward_preserves_parse_results_subclass(left_recursion):
    class CustomResults(pp.ParseResults):
        pass

    word = pp.Forward(
        pp.Word(pp.alphas).set_parse_action(lambda t: CustomResults(t.as_list()))
    )

    assert isinstance(word.parse_string("abc"), CustomResults)
