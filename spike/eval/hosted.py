"""Score hosted Gemma 4 sizes on the 30 made-up chats, with what each setup would cost (docs/CLOUD.md, step 0).

    SOLOYOLO_LLM_URL=https://api.deepinfra.com/v1/openai SOLOYOLO_LLM_KEY=... python -m spike.eval.hosted

Runs four setups by default: the 26B A4B alone, the 31B alone, the 26B reading with the 31B checking (thinking
off), and the 26B in both jobs. Each line has precision, recall and F1 as `python -m spike.eval` counts them,
the tokens the server reported per chat, and dollars per 1,000 chats at list price (spike/cloud.py's PRICES,
or SOLOYOLO_LLM_PRICES). One full run is about 150 to 250 calls: a few cents at DeepInfra's list prices.

The model ids are the host's own and differ between hosts. The defaults are a guess at DeepInfra's (unverified):
set SOLOYOLO_GEMMA_26B and SOLOYOLO_GEMMA_31B, or name setups yourself with --setup (repeatable):
`model` for one model, `reader=<model>,checker=<model>` for a council. Only the made-up eval chats are sent.
Without SOLOYOLO_LLM_KEY it says so and exits 0, so the workflow that runs it does nothing until a key exists.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from .. import cloud
from ..council import Council
from ..extract import OpenModelExtractor
from . import __main__ as ev
from .cases import CASES


def default_setups() -> list[str]:
    small = os.environ.get("SOLOYOLO_GEMMA_26B") or "google/gemma-4-26B-A4B-it"
    big = os.environ.get("SOLOYOLO_GEMMA_31B") or "google/gemma-4-31B-it"
    return [small, big, f"reader={small},checker={big}@none", f"reader={small},checker={small}@none"]


def build(setup: str):
    return Council(setup) if "=" in setup else OpenModelExtractor(setup)


def score_setup(setup: str, jobs: int = 4, cases: list[dict] | None = None, ex=None) -> dict:
    ex = ex or build(setup)
    cases = cases if cases is not None else CASES
    started = time.time()
    rows, (precision, recall, f1, matched, status_ok, kind_ok) = ev.evaluate(ex, jobs, cases)
    seconds = time.time() - started
    calls = tin = tout = 0
    cost, unpriced = 0.0, False
    for m in cloud.models_of(ex):
        calls += m.usage["calls"]
        tin += m.usage["tokens_in"]
        tout += m.usage["tokens_out"]
        c = cloud.price(m.model, m.usage["tokens_in"], m.usage["tokens_out"])
        unpriced |= c is None and m.usage["calls"] > 0
        cost += c or 0.0
    n = max(1, len(cases))
    return {"setup": setup, "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
            "matched": matched, "status_ok": status_ok, "kind_ok": kind_ok,
            "errors": sum(1 for r in rows if "error" in r), "calls": calls,
            "tokens_in_per_chat": round(tin / n), "tokens_out_per_chat": round(tout / n),
            "usd_per_1000_chats": None if unpriced else round(cost / n * 1000, 3),
            "seconds_per_chat": round(seconds / n * max(1, jobs), 1),  # wall time per chat as if run one at a time
            "no_usage_reported": calls > 0 and tin == 0, "rows": rows}


def table(results: list[dict]) -> str:
    out = ["| Setup | Precision | Recall | F1 | Errors | Tokens in / out per chat | $ per 1,000 chats | Seconds per chat |",
           "|---|---|---|---|---|---|---|---|"]
    for r in results:
        cost = "unpriced" if r["usd_per_1000_chats"] is None else f"{r['usd_per_1000_chats']:.2f}"
        tokens = "not reported" if r["no_usage_reported"] else f"{r['tokens_in_per_chat']:,} / {r['tokens_out_per_chat']:,}"
        out.append(f"| `{r['setup']}` | {r['precision']:.2f} | {r['recall']:.2f} | {r['f1']:.2f} | {r['errors']} | {tokens}"
                   f" | {cost} | {r['seconds_per_chat']} |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m spike.eval.hosted", description=__doc__.split("\n\n")[0])
    ap.add_argument("--setup", action="append", help="a model id, or reader=<model>,checker=<model> (repeatable)")
    ap.add_argument("--jobs", type=int, default=4, help="cases run in parallel")
    ap.add_argument("--out", type=Path, help="write the results (and every case) as JSON")
    ap.add_argument("--markdown", type=Path, help="write the table as Markdown")
    a = ap.parse_args(argv)
    if not (os.environ.get("SOLOYOLO_LLM_KEY") or os.environ.get("OPENROUTER_API_KEY")):
        print("No SOLOYOLO_LLM_KEY: nothing scored. Set it (and SOLOYOLO_LLM_URL for the host) to run.")
        return 0
    results = []
    for setup in a.setup or default_setups():
        print(f"scoring {setup} ...", flush=True)
        try:
            results.append(score_setup(setup, a.jobs))
        except Exception as err:  # a wrong model id fails at the first call: report it and go on
            print(f"  {setup}: {type(err).__name__}: {str(err)[:200]}", file=sys.stderr)
            continue
        r = results[-1]
        print(f"  precision {r['precision']:.2f}  recall {r['recall']:.2f}  F1 {r['f1']:.2f}  errors {r['errors']}", flush=True)
    md = table(results)
    print("\n" + md)
    if a.markdown:
        a.markdown.write_text(md + "\n")
    if a.out:
        a.out.write_text(json.dumps(results, indent=2))
    return 0 if results and not any(r["errors"] == len(CASES) for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
