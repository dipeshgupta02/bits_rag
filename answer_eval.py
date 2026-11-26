import sys
import time

from eval_questions import QUESTIONS as DEV_QUESTIONS
from heldout_questions import QUESTIONS as HELDOUT_QUESTIONS
from rag import answer, has_citation, is_refusal

QUESTION_SETS = {"dev": DEV_QUESTIONS, "heldout": HELDOUT_QUESTIONS}


def grade(reply, q):
    """Returns (verdict, reason). Verdicts: CORRECT, WRONG, CHECK (read it yourself), ERROR."""
    if reply.startswith("[LLM error"):
        return "ERROR", "AI service busy - run again later"
    if is_refusal(reply):
        return "WRONG", "refused, but the answer IS in the documents"
    if not has_citation(reply):
        return "WRONG", "no citation"
    missing = [word for word in q["must_include"] if word.lower() not in reply.lower()]
    if missing:
        return "WRONG", f"missing expected words: {missing}"
    if q["file"] not in reply:
        return "CHECK", f"facts OK but did not cite {q['file']}"
    if not q["must_include"]:
        return "CHECK", "no expected words given - read the answer yourself"
    return "CORRECT", ""


if __name__ == "__main__":
    set_name = sys.argv[1] if len(sys.argv) > 1 else "heldout"   # python answer_eval.py dev
    questions = QUESTION_SETS[set_name]
    print(f"Answer evaluation: {set_name} ({len(questions)} questions, 1 AI request each)\n")

    counts = {"CORRECT": 0, "WRONG": 0, "CHECK": 0, "ERROR": 0}
    for q in questions:
        reply, _ = answer(q["question"])
        verdict, reason = grade(reply, q)
        counts[verdict] += 1
        print(f"{verdict:8} {q['question'][:75]}")
        if reason:
            print(f"         reason: {reason}")
        print(f"         reply:  {reply[:250].replace(chr(10), ' ')}\n")
        time.sleep(4)   # stay under the free limit of 20 requests per minute

    print(f"========== {set_name}: CORRECT {counts['CORRECT']} | WRONG {counts['WRONG']} "
          f"| CHECK {counts['CHECK']} | ERROR {counts['ERROR']} ==========")