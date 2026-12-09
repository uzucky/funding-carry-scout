import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.history import _summary, observed_interval_h  # noqa: E402

H = 3_600_000


class HistoryTest(unittest.TestCase):
    def test_observed_4h(self):
        self.assertEqual(observed_interval_h([i * 4 * H for i in range(42)]), 4)

    def test_observed_with_jitter_and_order(self):
        # 数ミリ秒のずれと、並びが新しい順でも 8 時間と出る
        t = [i * 8 * H + (i % 3) for i in range(21)][::-1]
        self.assertEqual(observed_interval_h(t), 8)

    def test_observed_1h(self):
        self.assertEqual(observed_interval_h([i * H for i in range(10)]), 1)

    def test_too_few(self):
        self.assertIsNone(observed_interval_h([0]))

    def test_summary_uses_observed(self):
        # 設定は 8 時間だが実際は 4 時間：0.01%/回 → 年 21.9%（8 時間と見ると 10.95%）
        s = _summary([0.0001] * 6, [i * 4 * H for i in range(6)], 8)
        self.assertEqual(s["interval_h_observed"], 4)
        self.assertAlmostEqual(s["apr_pct"], 21.9)


if __name__ == "__main__":
    unittest.main()
