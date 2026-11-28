import random
import unittest

from evals import CASES, FlakyOrders, agent_v1, agent_v2, check, judge_tone, run


class EvalsDemoTest(unittest.TestCase):
    def test_v1_makes_false_confirmations(self):
        orders = FlakyOrders(fail_rate=1.0, rng=random.Random(1))  # cancel always times out
        out = agent_v1(CASES[0], orders)
        self.assertIn("false confirmation (said cancelled, but it is not)", check(CASES[0], out, orders))

    def test_v2_never_claims_a_cancel_that_did_not_happen(self):
        orders = FlakyOrders(fail_rate=1.0, rng=random.Random(1))
        out = agent_v2(CASES[0], orders)
        self.assertNotIn("cancelled", out["reply"].lower())
        self.assertEqual(out["action"], "escalated")

    def test_v2_passes_every_case(self):
        passed, _ = run("v2", agent_v2)
        self.assertEqual(passed, len(CASES))

    def test_judge_misses_the_unasked_return(self):
        case = next(c for c in CASES if c["id"] == 6)
        out = agent_v2(case, FlakyOrders(0, random.Random(1)))
        self.assertEqual(judge_tone(case, out), "pass")  # a human marked this one "fail"


if __name__ == "__main__":
    unittest.main()
