from eval_questions import QUESTIONS
from search import search


def find_rank(results, expected_file, expected_page):
    """Position (1-5) of the first result from the right file AND page, or None."""
    for rank, row in enumerate(results, start=1):
        if (row["file"] == expected_file
                and row["page_start"] <= expected_page <= row["page_end"]):
            return rank
    return None


def evaluate(use_filter):
    print(f"\n=== Course filter: {'ON' if use_filter else 'OFF'} ===")
    hit1 = hit5 = 0
    for q in QUESTIONS:
        results = search(q["question"], k=5, use_filter=use_filter)
        rank = find_rank(results, q["file"], q["page"])
        hit1 += rank == 1
        hit5 += rank is not None
        shown = f"rank {rank}" if rank else "MISS  "
        print(f"  {shown:7} {q['question']}")
    n = len(QUESTIONS)
    print(f"  --> hit@1 = {hit1}/{n}   hit@5 = {hit5}/{n}")


if __name__ == "__main__":
    evaluate(use_filter=False)
    evaluate(use_filter=True)