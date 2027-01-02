import unittest

from examples.log_timestamps import command_blocks


class TestLogTimestamps(unittest.TestCase):
    def test_latest_and_repeated_commands(self):
        stamp = "Mon Jan  1 10:01:00 2024"
        block = "cmd_prefix a\n\tresult\n"
        log = f"[Mon Jan  1 10:00:00 2024]\nnoise\n[{stamp}]\n"
        log += (block + "cmd_prefix b\n") * 2
        self.assertEqual(list(command_blocks(log)), [(stamp, block)] * 2)

    def test_incomplete_blocks(self):
        block = "cmd_prefix a\n"
        stamp = "Mon Jan  1 10:00:00 2024\n"
        log = (
            block + "cmd_prefix b\n" + stamp + block + stamp + "cmd_prefix b\n" + block
        )
        self.assertEqual(list(command_blocks(log)), [])
