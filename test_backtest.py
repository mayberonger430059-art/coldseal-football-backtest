import math
import tempfile
import unittest
from datetime import date
from pathlib import Path

from backtest import evaluate


class PairedEvaluation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "matches.csv"
        self.header = ("date,home,away,result,odds_H,odds_D,odds_A,model_H,model_D,model_A,"
                       "without_form_H,without_form_D,without_form_A\n")
        self.row = "2025-03-01,X,Y,H,2,2,4,0.5,0.25,0.25,0.4,0.4,0.2\n"

    def test_score_and_coverage(self):
        self.path.write_text(self.header + self.row + "2025-03-02,Y,X,A,3,3,3,.3,.3,.4,,,\n")
        result = evaluate(self.path)
        self.assertEqual(result["market_comparison"]["n"], 2)
        pair = result["module_comparisons"]["form"]
        self.assertEqual(pair["n"], 1)
        self.assertAlmostEqual(pair["delta"]["log_loss"], math.log(.4 / .5))
        self.assertAlmostEqual(pair["delta"]["brier"], .375 - .56)
        self.assertAlmostEqual(pair["mean_abs_change_pp"]["H"], 10)
        self.assertAlmostEqual(pair["delta"]["top_hit"], .5)
        last = evaluate(self.path, date(2025, 3, 2), date(2025, 3, 3))
        self.assertEqual(last["module_comparisons"]["form"], {"n": 0})

    def test_bad_inputs(self):
        for body in (self.row * 2, self.row.replace("0.4,0.4,0.2", "0.4,,0.2"),
                     self.row.replace("0.5,0.25", "NaN,0.25"), self.row.replace(",H,2", ",H,1")):
            with self.subTest(body=body):
                self.path.write_text(self.header + body)
                with self.assertRaisesRegex(ValueError, "CSV line"):
                    evaluate(self.path)


if __name__ == "__main__":
    unittest.main()
