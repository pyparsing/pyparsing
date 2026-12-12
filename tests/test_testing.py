import textwrap

import pytest

import pyparsing as pp
ppt = pp.testing

TAB = chr(9)

@pytest.mark.parametrize(
    "source, options, expected",
    [
        # simple call to with_line_numbers
        ("abcd", {},
         textwrap.dedent(
             """\
                        1
               1234567890
             1:abcd|
             """),
         ),

        # simple call to with_line_numbers with empty string
        ("", {}, ""),

        # simple call to with_line_numbers with single blank line
        ("\n", {}, '  \n  \n1:|\n'),

        # simple call to with_line_numbers with line longer than 99 chars
        ("abcdefghij" * 11, {},
         textwrap.dedent(
             """\
                                                                                                       1
             1         2         3         4         5         6         7         8         9         0         1
    12345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890
  1:abcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghijabcdefghij|
             """),
        ),

        # add indent = "...."
        ("abcd", {"indent": "...."},
         textwrap.dedent(
             """\
             ....           1
             ....  1234567890
             ....1:abcd|
             """),
         ),

        # show control characters as ?
        ("ab\tc\ad", {"mark_control": "?"},
         textwrap.dedent(
             f"""\
                        1         2
               12345678901234567890
             1:ab      c?d|
             """)
        ),

        # show control characters as ?
        ("ab\tc\ad", {"mark_control": "?", "expand_tabs": False},
         textwrap.dedent(
             f"""\
                        1
               1234567890
             1:ab?c?d|
             """)
        ),

        # show control characters as unicode
        ("ab\tc\ad", {"mark_control": "unicode"},
         textwrap.dedent(
             f"""\
                        1         2
               12345678901234567890
             1:ab␠␠␠␠␠␠c␇d␊
             """)
         ),

        # show space characters as "`"
        ("ab\tc  d", {"mark_spaces": "`", "expand_tabs": False},
         textwrap.dedent(
             f"""\
                       1
              1234567890
            1:ab\tc``d|
            """)
         ),

        # show space characters as unicode
        ("ab\tc\ad", {"mark_spaces": "unicode", "expand_tabs": False},
         textwrap.dedent(
             f"""\
                       1
              1234567890
            1:ab␉c\ad|
            """)
         ),

        # 1-based explicit start_line and end_line
        ("a\nb\nc\nd", {"start_line": 1, "end_line": 2},
         textwrap.dedent(
             """\
                        1
               1234567890
             1:a|
             2:b|
             """)
         ),

        # 1-based end_line clamped to last line (gutter width stays 1)
        ("a\nb\nc", {"start_line": 2, "end_line": 999},
         textwrap.dedent(
             """\
                        1
               1234567890
             2:b|
             3:c|
             """)
         ),

        # 1-based start_line=0 clamped to line 1
        ("a\nb\nc\nd", {"start_line": 0, "end_line": 2},
         textwrap.dedent(
             """\
                        1
               1234567890
             1:a|
             2:b|
             """)
         ),

        # 1-based single line 9 preserves 1-char line number width
        ("\n".join(f"L{i}" for i in range(1, 10)), {"start_line": 9, "end_line": 9},
         textwrap.dedent(
             """\
                        1
               1234567890
             9:L9|
             """)
         ),

        # 1-based start_line past end returns empty string
        ("a\nb\nc", {"start_line": 5}, ""),

        # mark_control="unicode" multi-line with trailing newline
        ("line1\nline2\n", {"mark_control": "unicode"},
         textwrap.dedent(
             """\
                        1
               1234567890
             1:line1␊
             2:line2␊
             """)
         ),

        # mark_control="unicode" multi-line CRLF with explicit slice
        ("a\r\nb\r\nc\r\n", {"start_line": 2, "end_line": 3, "mark_control": "unicode"},
         textwrap.dedent(
             """\
                        1
               1234567890
             2:b␍␊
             3:c␍␊
             """)
         ),

        # mark_control="unicode" does not split on literal "␊"
        ("a␊b\nc", {"start_line": 2, "end_line": 2, "mark_control": "unicode"},
         textwrap.dedent(
             """\
                        1
               1234567890
             2:c␊
             """)
         ),

        # mark_control="unicode" empty string
        ("", {"mark_control": "unicode"}, ""),

        # base_1=False single line 0
        ("a\nb\nc\nd", {"start_line": 0, "end_line": 0, "base_1": False},
         textwrap.dedent(
             """\
                         1
               01234567890
             0:a|
             """)
         ),

        # base_1=False inclusive slice start_line..end_line
        ("a\nb\nc\nd", {"start_line": 1, "end_line": 2, "base_1": False},
         textwrap.dedent(
             """\
                         1
               01234567890
             1:b|
             2:c|
             """)
         ),

        # base_1=False negative end_line returns empty string
        ("a\nb\nc", {"end_line": -1, "base_1": False}, ""),

        # base_1=False 10 lines (0..9) uses 1-char line number width
        ("\n".join(str(i) for i in range(10)), {"base_1": False},
         textwrap.dedent(
             """\
                         1
               01234567890
             0:0|
             1:1|
             2:2|
             3:3|
             4:4|
             5:5|
             6:6|
             7:7|
             8:8|
             9:9|
             """)
         ),

        # base_1=False with indent aligns header1 after indent
        ("abcd", {"indent": "....", "base_1": False},
         textwrap.dedent(
             """\
             ....            1
             ....  01234567890
             ....0:abcd|
             """)
         ),
    ]
)
def test_with_line_numbers(source: str, options: dict, expected: str):
    observed = ppt.with_line_numbers(source, **options)
    print()
    print(observed)
    assert observed == expected
