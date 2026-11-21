import time

from rag import answer

# Pick 3 free models from the list day2_test_llm.py prints (they change over time)
MODELS = [
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-super-vl:free",
]

QUESTIONS = [
    "What is the mid-sem weightage in CS F213?",                # answer: 25% (2025-26 handout, p.2)
    "What happens if a student is caught cheating in CS F213?",  # answer: disciplinary committee
    "When is the comprehensive exam for CS F372?",               # answer: Dec 4, 10 AM-1 PM, 30%
    "What is the dress code for the CS F213 lab?",               # NOT in documents -> must refuse
    "Who won the IPL in 2025?",                                   # off-topic -> must refuse
]

for question in QUESTIONS:
    print("=" * 90)
    print(f"Q: {question}")
    for model in MODELS:
        start = time.perf_counter()
        reply, _ = answer(question, model=model)
        seconds = time.perf_counter() - start
        print(f"\n--- {model}  ({seconds:.1f} s) ---")
        print(reply)
        time.sleep(4)   # stay under the free limit of 20 requests per minute
    print()