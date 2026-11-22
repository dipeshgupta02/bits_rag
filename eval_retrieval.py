from eval_questions import QUESTIONS
from search import search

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


def evaluate(use_filter, mode):
    print(f"\n=== Filter: {'ON ' if use_filter else 'OFF'} | Mode: {mode} ===")
    hit1 = hit5 = 0
    for q in QUESTIONS:
        results = search(q["question"], k=5, use_filter=use_filter, mode=mode)
        rank = find_rank(results, q["file"], q["page"])
        hit1 += rank == 1
        hit5 += rank is not None
        shown = f"rank {rank}" if rank else "MISS  "
        print(f"  {shown:7} {q['question']}")
    print(f"  --> hit@1 = {hit1}/{len(QUESTIONS)}   hit@5 = {hit5}/{len(QUESTIONS)}")
    return hit1, hit5


if __name__ == "__main__":
    summary = [(f, m, *evaluate(f, m)) for f, m in SETTINGS]

    n = len(QUESTIONS)
    print("\n================ SUMMARY ================")
    print(f"{'Filter':8}{'Mode':10}{'hit@1':>8}{'hit@5':>8}")
    for use_filter, mode, hit1, hit5 in summary:
        print(f"{'ON' if use_filter else 'OFF':8}{mode:10}{f'{hit1}/{n}':>8}{f'{hit5}/{n}':>8}")