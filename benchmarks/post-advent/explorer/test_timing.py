"""Resident results must use one timer across days and input transports."""
import unittest
from unittest.mock import patch
from qualification.protocol import seal

from explorer.build import timing_windows


class ResidentTests(unittest.TestCase):
    def test_resident_timer(self):
        selected = {"id": "abc", "variant_index": 2}
        for transport in ("pipe", "file"):
            sample = {"key": "04/author/lang", "id": "abc", "variant": 2,
                      "resident": {"ns": [100, 400, 200], "transport": transport}}
            for invalid in (None, "polling"):
                with self.subTest(transport=transport, timer=invalid):
                    if invalid:
                        sample["resident"]["timer"] = invalid
                    with self.assertRaisesRegex(ValueError, "resident timer"):
                        timing_windows(sample, selected)

            sample["resident"]["timer"] = "waiting-reader-v1"
            with patch('qualification.historical.snapshot',
                       return_value={"pairs": {sample["key"]: seal([sample, selected])}}):
                result = timing_windows(sample, selected)["resident"]
            self.assertEqual(result["timer"], "waiting-reader-v1")
            self.assertEqual(result["ms"], 200 / 1_000_000)
            self.assertEqual(result["runs"], 3)
            self.assertEqual(result.get("transport", "pipe"), transport)
