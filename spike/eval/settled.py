"""Score the settled matcher (spike/settled.py) on the labelled eval cases. Offline, no model.

    python -m spike.eval.settled

The cases hold no repeated asks, so there is no direct test of the job (a new ask that repeats a closed one).
What the labels do allow:

- Different things: every pair of messages from two different cases is about two different things, as is every
  pair of labelled items in different cases. Any match there is a false match. This is what precision rests on.
- Same thing, other words: the messages one labelled item cites (an offer, its yes, the message that did it) are
  about one thing in different words. The share matched is a rough stand-in for recall; a real re-ask is usually
  closer in wording than an offer and its "yes please", so it understates recall.

A message stands in for both the action and the source text, since the cases label no action wording.
"""
from __future__ import annotations

import argparse
import itertools
import sys

from .. import settled
from .cases import CASES


def score(action_min: float, text_min: float) -> dict:
    def match(a: str, b: str) -> bool:
        wa, wb = settled.words(a), settled.words(b)
        return settled.jaccard(wa, wb) >= action_min and settled.overlap(wa, wb) >= text_min

    msgs = [(c["id"], text) for c in CASES for (_, _, _, text) in c["messages"]]
    cross = [(a, b) for (ca, a), (cb, b) in itertools.combinations(msgs, 2) if ca != cb]
    items = [(c["id"], c["messages"][e["sources"][0] - 1][3]) for c in CASES for e in c["expected"]]
    item_cross = [(a, b) for (ca, a), (cb, b) in itertools.combinations(items, 2) if ca != cb]
    same = []
    for c in CASES:
        for e in c["expected"]:
            ids = sorted(set(e["sources"]) | set(e["done"]))
            same += [(c["messages"][i - 1][3], c["messages"][j - 1][3]) for i, j in itertools.combinations(ids, 2)]
    fp = [(a, b) for a, b in cross if match(a, b)]
    return dict(cross=len(cross), cross_fp=fp, items=len(item_cross), items_fp=sum(match(a, b) for a, b in item_cross),
                same=len(same), same_hit=[(a, b) for a, b in same if match(a, b)])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m spike.eval.settled")
    ap.add_argument("--action-min", type=float, default=settled.ACTION_MIN)
    ap.add_argument("--text-min", type=float, default=settled.TEXT_MIN)
    a = ap.parse_args(argv)
    r = score(a.action_min, a.text_min)
    print(f"thresholds: action {a.action_min}  text {a.text_min}  (window {settled.WINDOW_DAYS} days, not tested here)")
    print(f"different things, messages: {len(r['cross_fp'])} false matches in {r['cross']} pairs")
    print(f"different things, labelled items: {r['items_fp']} false matches in {r['items']} pairs")
    print(f"same thing, other words: {len(r['same_hit'])} matched of {r['same']} pairs")
    for x, y in r["cross_fp"][:10]:
        print(f"  false: {x!r} ~ {y!r}")
    for x, y in r["same_hit"]:
        print(f"  same:  {x!r} ~ {y!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
