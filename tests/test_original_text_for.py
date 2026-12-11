# # test_original_text_for.py
#
# Regression tests for original_text_for with leave_whitespace

from unittest import TestCase

import pyparsing as pp


class TestOriginalTextForLeaveWhitespace(TestCase):
    def test_honors_wrapped_expressions_whitespace_policy(self):
        # original_text_for must honor the wrapped expression's whitespace
        # policy: an expression with leave_whitespace can match leading
        # whitespace
        expr = pp.original_text_for(pp.Literal(" abc").leave_whitespace())
        result = expr.parse_string(" abc")
        self.assertEqual(" abc", result[0])

    def test_leading_whitespace_in_extracted_text(self):
        # leading whitespace is part of the preserved original text
        expr = pp.original_text_for(
            pp.Literal("a") + pp.Literal(" b").leave_whitespace()
        )
        result = expr.parse_string("a b")
        self.assertEqual("a b", result[0])

    def test_default_whitespace_skipping_unchanged(self):
        # normal whitespace skipping is unchanged
        expr = pp.original_text_for(pp.Word(pp.alphas) + pp.Word(pp.nums))
        result = expr.parse_string("  ab 12 ")
        self.assertEqual("ab 12", result[0])
