"""エージェントの指示文：候補が様子見より先に並ぶか（12/10 16時台）。"""
import glob
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.agent import build_payload  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class AgentOrderTest(unittest.TestCase):
    def test_candidates_first(self):
        paths = sorted(glob.glob(os.path.join(ROOT, "data", "step2-*.json")))
        if not paths:
            self.skipTest("data/step2-*.json が無い")
        for p in paths:
            _, rows = build_payload(p)
            classes = [r["class"] for r in rows]
            self.assertNotIn("exclude", classes)
            seen_watch = False
            for c in classes:
                if c == "watch":
                    seen_watch = True
                elif c == "candidate":
                    self.assertFalse(seen_watch, f"{os.path.basename(p)}: candidate after watch")


if __name__ == "__main__":
    unittest.main()
