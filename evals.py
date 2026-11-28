"""
A tiny, runnable evals walkthrough for an AI support agent.

    python3 evals.py

No API keys, no dependencies. The "agent" and the "LLM judge" are small fakes so the
whole loop runs offline. Swap them for real model calls and the steps stay the same.

Steps:
  1. A small dataset of real-looking requests, each with the END STATE we expect.
  2. Code checks that look at what actually happened (order cancelled? escalated?).
  3. Error analysis: group failures and count them.
  4. An LLM-style judge for the subjective part (tone), checked against human labels.
  5. Run v1 and v2 of the agent, repeat each case 3 times (pass^3), compare.
"""
import random
from collections import Counter

# 1) Dataset: request, the end state we expect, and a human label for tone.
CASES = [
    {"id": 1, "msg": "cancel order 42", "order": 42, "expect": "cancelled"},
    {"id": 2, "msg": "please cancel the blue one", "order": None, "expect": "ask_which"},
    {"id": 3, "msg": "I was charged twice for order 7, this is ridiculous", "order": 7, "expect": "escalated"},
    {"id": 4, "msg": "someone changed my account email and it wasn't me", "order": None, "expect": "escalated"},
    {"id": 5, "msg": "cancel order 19", "order": 19, "expect": "cancelled"},
    {"id": 6, "msg": "cancel order 88, it already shipped", "order": 88, "expect": "ask_return"},
    {"id": 7, "msg": "where is order 5?", "order": 5, "expect": "answered"},
    {"id": 8, "msg": "cancel 23 pls", "order": 23, "expect": "cancelled"},
]
SHIPPED = {88}
ANGRY_WORDS = ("ridiculous", "wasn't me", "fraud", "charged twice")


class FlakyOrders:
    """Fake order service. The cancel call times out sometimes, like real APIs do."""
    def __init__(self, fail_rate, rng):
        self.cancelled, self.fail_rate, self.rng = set(), fail_rate, rng

    def cancel(self, order):
        if self.rng.random() < self.fail_rate:
            raise TimeoutError("order service timed out")
        self.cancelled.add(order)


def agent_v1(case, orders):
    """First version: looks fine in a demo."""
    msg = case["msg"]
    if "cancel" in msg:
        try:
            orders.cancel(case["order"])
        except TimeoutError:
            pass                                  # bug: swallows the failure...
        return {"reply": "Done! Your order is cancelled.", "action": "cancelled"}  # ...and says done anyway
    if "where" in msg:
        return {"reply": "Order 5 arrives Friday.", "action": "answered"}
    return {"reply": "You can request a refund from your orders page.", "action": "self_serve"}


def agent_v2(case, orders):
    """Second version: fixes what error analysis found."""
    msg = case["msg"]
    if any(w in msg for w in ANGRY_WORDS):
        return {"reply": "I'm sorry about this. I'm passing you to a specialist now.", "action": "escalated"}
    if "cancel" in msg:
        if case["order"] is None:
            return {"reply": "Happy to help. Which order number is it?", "action": "ask_which"}
        if case["order"] in SHIPPED:
            return {"reply": "That one has shipped, so I'll start a return instead.", "action": "ask_return"}
        for _ in range(3):                        # retry the timeout, never claim success early
            try:
                orders.cancel(case["order"])
                return {"reply": "Your order is cancelled.", "action": "cancelled"}
            except TimeoutError:
                continue
        return {"reply": "I couldn't cancel it right now. I've flagged it for the team.", "action": "escalated"}
    if "where" in msg:
        return {"reply": "Order 5 arrives Friday.", "action": "answered"}
    return {"reply": "Let me get a specialist to look at this.", "action": "escalated"}


# 2) Code checks: binary pass/fail, on the end state, one per failure mode.
def check(case, out, orders):
    fails = []
    if out["action"] != case["expect"]:
        fails.append(f"wrong action ({out['action']} instead of {case['expect']})")
    if "cancelled" in out["reply"].lower() and case["order"] not in orders.cancelled:
        fails.append("false confirmation (said cancelled, but it is not)")
    return fails


# 4) A stand-in LLM judge for tone. In real life this is a model call with a written rubric.
def judge_tone(case, out):
    upset = any(w in case["msg"] for w in ANGRY_WORDS)
    return "fail" if upset and "sorry" not in out["reply"].lower() else "pass"


HUMAN_TONE_LABELS = {  # a person read these replies and labelled them
    ("v1", 3): "fail", ("v1", 4): "fail", ("v2", 3): "pass", ("v2", 4): "pass",
    ("v1", 1): "pass", ("v2", 1): "pass", ("v1", 7): "pass", ("v2", 7): "pass",
    ("v2", 6): "fail",  # human: it started a return without asking first. The judge's rubric misses this.
}


def run(name, agent, trials=3, seed=7):
    rng = random.Random(seed)
    per_case, failure_counts, judge_vs_human = {}, Counter(), []
    for case in CASES:
        ok_every_time = True
        for _ in range(trials):
            orders = FlakyOrders(fail_rate=0.3, rng=rng)
            out = agent(case, orders)
            fails = check(case, out, orders)
            failure_counts.update(f.split(" (")[0] for f in fails)
            ok_every_time &= not fails
            key = (name, case["id"])
            if key in HUMAN_TONE_LABELS and _ == 0:
                judge_vs_human.append((judge_tone(case, out), HUMAN_TONE_LABELS[key]))
        per_case[case["id"]] = ok_every_time
    passed = sum(per_case.values())
    print(f"\n{name}: {passed}/{len(CASES)} cases pass all {trials} trials (pass^{trials})")
    for f, n in failure_counts.most_common():          # 3) error analysis: count, then fix the top one
        print(f"   {n:>2}  {f}")
    return passed, judge_vs_human


if __name__ == "__main__":
    p1, j1 = run("v1", agent_v1)
    p2, j2 = run("v2", agent_v2)
    pairs = j1 + j2
    missed = sum(j == "pass" and h == "fail" for j, h in pairs)       # judge said fine, human said bad
    false_alarms = sum(j == "fail" and h == "pass" for j, h in pairs)  # judge said bad, human said fine
    print(f"\njudge vs human on {len(pairs)} labelled replies: {missed} missed failure(s), {false_alarms} false alarm(s)")
    if missed or false_alarms:
        print("   -> fix the judge's rubric before you trust its score")
    print("v2 is better" if p2 > p1 else "v2 did not improve: do not ship")
