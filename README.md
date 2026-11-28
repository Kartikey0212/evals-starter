# evals-starter

A 135-line, runnable walkthrough of how to evaluate an AI agent. No API keys, no dependencies.

```
python3 evals.py
```

```
v1: 1/8 cases pass all 3 trials (pass^3)
   12  wrong action
    7  false confirmation

v2: 8/8 cases pass all 3 trials (pass^3)

judge vs human on 9 labelled replies: 1 missed failure(s), 0 false alarm(s)
   -> fix the judge's rubric before you trust its score
v2 is better
```

## What it shows

1. **A small dataset** of realistic requests, each with the end state you expect (cancelled, escalated, ask which order).
2. **Code checks on the end state**, not on the wording: did the order really get cancelled? Binary pass/fail.
3. **Error analysis**: count failures by type, fix the biggest one first.
4. **An LLM-style judge** for the subjective part (tone), and a check of the judge against human labels: missed failures and false alarms.
5. **Repeat each case 3 times** against a flaky tool. A case only passes if it passes every time (pass^3).

The agent and the judge are small fakes so it runs offline. Swap them for real model calls; the steps stay the same.

## Files

- `evals.py`: the whole walkthrough.
- `test_evals.py`: `python3 -m unittest test_evals`

Write-up: coming soon on [Medium](https://medium.com/@nigamkartikey0212).

MIT licence. By [Kartikey Nigam](https://kartikey-nigam.github.io).
