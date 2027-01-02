"""Associate command output with the most recent timestamp (issue #583).

A SkipTo from a timestamp to a command can skip newer timestamps.
Scan the events in order instead. A new timestamp or start marker
discards an incomplete block. Ignore commands before the first timestamp.
"""

import pyparsing as pp

stamp = pp.Regex(r"\w{3} \w{3} +\d{1,2} \d\d:\d\d:\d\d \d{4}")
timestamp = pp.Suppress("[") + stamp + pp.Suppress("]") | stamp
event = (
    (
        pp.LineStart()
        + (
            timestamp("time")
            | pp.Literal("cmd_prefix a")("start")
            | pp.Literal("cmd_prefix b")("end")
        )
        + pp.LineEnd()
    )
    .leave_whitespace()
    .parse_with_tabs()
)


def command_blocks(log):
    """Yield timestamp and original text from each start up to its end marker."""
    current = start = None
    for tokens, pos, _ in event.scan_string(log):
        if "time" in tokens:
            current = tokens[0]
            start = None
        elif "start" in tokens:
            start = pos
        elif current is not None and start is not None:
            yield current, log[start:pos]
            start = None


if __name__ == "__main__":
    sample = """[Mon Jan  1 10:00:00 2024]
waiting
[Mon Jan  1 10:01:00 2024]
cmd_prefix a
    ready
cmd_prefix b
"""
    for when, output in command_blocks(sample):
        print(when, output, sep="\n")
