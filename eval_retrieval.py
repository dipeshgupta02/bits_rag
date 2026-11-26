import sys

from eval_questions import QUESTIONS as DEV_QUESTIONS
from heldout_questions import QUESTIONS as HELDOUT_QUESTIONS
from search import search

QUESTION_SETS = {"dev": DEV_QUESTIONS, "heldout": HELDOUT_QUESTIONS}

# Each setting we want to compare: (course filter on?, search mode)
SETTINGS = [
    (False, "vector"),
    (True, "vector"),
    (False, "hybrid"),
    (True, "hybrid"),
]


def find_rank(results, expected_file, expected_page):
    """Position (1-5) of the first result from the right file AND page, or None."""
    for rank, row in enumerate(results, start=1):
        if (row["file"] == expected_file
                and row["page_start"] <= expected_page <= row["page_end"]):
            return rank
    return None


def evaluate(questions, use_filter, mode):
    print(f"\n=== Filter: {'ON ' if use_filter else 'OFF'} | Mode: {mode} ===")
    hit1 = hit5 = 0
    for q in questions:
        results = search(q["question"], k=5, use_filter=use_filter, mode=mode)
        rank = find_rank(results, q["file"], q["page"])
        hit1 += rank == 1
        hit5 += rank is not None
        shown = f"rank {rank}" if rank else "MISS  "
        print(f"  {shown:7} {q['question'][:80]}")
    print(f"  --> hit@1 = {hit1}/{len(questions)}   hit@5 = {hit5}/{len(questions)}")
    return hit1, hit5


if __name__ == "__main__":
    set_name = sys.argv[1] if len(sys.argv) > 1 else "dev"     # python eval_retrieval.py heldout
    questions = QUESTION_SETS[set_name]
    print(f"Question set: {set_name} ({len(questions)} questions)")

    summary = [(f, m, *evaluate(questions, f, m)) for f, m in SETTINGS]

    n = len(questions)
    print(f"\n========== SUMMARY ({set_name}) ==========")
    print(f"{'Filter':8}{'Mode':10}{'hit@1':>8}{'hit@5':>8}")
    for use_filter, mode, hit1, hit5 in summary:
        print(f"{'ON' if use_filter else 'OFF':8}{mode:10}{f'{hit1}/{n}':>8}{f'{hit5}/{n}':>8}")