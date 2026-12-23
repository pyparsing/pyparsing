#
# test_examples.py
#
from importlib import import_module
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pyparsing import ParserElement
from pyparsing import testing as ppt


class TestExamples(unittest.TestCase):
    def _run(self, name):
        # use pyparsing context to reset each test to clean
        # pyparsing settings
        with ppt.reset_pyparsing_context():
            mod = import_module("examples." + name)
            getattr(mod, "main", lambda *args, **kwargs: None)()

    def test_import_restores_pyparsing_configuration(self):
        previous_whitespace = ParserElement.DEFAULT_WHITE_CHARS

        def import_with_whitespace_change(name):
            ParserElement.set_default_whitespace_chars("!")
            return SimpleNamespace()

        with patch(__name__ + ".import_module", side_effect=import_with_whitespace_change):
            self._run("example")

        self.assertEqual(previous_whitespace, ParserElement.DEFAULT_WHITE_CHARS)

    def test_numerics(self):
        self._run("numerics")

    def test_parse_python_value(self):
        self._run("parse_python_value")

    def test_tap(self):
        self._run("TAP")

    def test_roman_numerals(self):
        self._run("roman_numerals")

    def test_sexp_parser(self):
        self._run("sexpParser")

    def test_oc(self):
        self._run("oc")

    def test_delta_time(self):
        self._run("delta_time")

    def test_eval_arith(self):
        self._run("eval_arith")

    def test_select_parser(self):
        self._run("select_parser")

    def test_booleansearchparser(self):
        self._run("booleansearchparser")

    def test_rosettacode(self):
        self._run("rosettacode")

    def test_excelExpr(self):
        self._run("excel_expr")

    def test_lucene_grammar(self):
        self._run("lucene_grammar")

    def test_range_check(self):
        self._run("range_check")

    def test_stackish(self):
        self._run("stackish")

    def test_email_parser(self):
        self._run("email_address_parser")

    def test_mongodb_query_parser(self):
        self._run("mongodb_query_expression")

    def test_lox_parser(self):
        self._run("lox_parser")

    def test_directx_scalar_and_array_members(self):
        mod = import_module("examples.directx_x_file_parser")
        with ppt.reset_pyparsing_context():
            template = mod.directx_template_defn.parse_string(
                "template Vector { STRING label; array FLOAT coords[3]; }",
                parse_all=True,
            )
            parser = mod.make_template_parser(template)
            result = parser.parse_string(
                'Vector p1 {"datum_A"; 1.0, 3.0, 5.0;}', parse_all=True
            )
            self.assertEqual(result.fields.label, "datum_A")
            self.assertEqual(result.fields.coords.as_list(), [1.0, 3.0, 5.0])

    def test_inv_regex(self):
        self._run("inv_regex")
