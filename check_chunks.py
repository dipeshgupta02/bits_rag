import json
from collections import Counter
from pathlib import Path

from tokenizers import Tokenizer

chunks = json.loads(Path("data/chunks.json").read_text(encoding="utf-8"))

# Load the SAME tokenizer that bge-small uses, so the counts are real
tokenizer = Tokenizer.from_pretrained("BAAI/bge-small-en-v1.5")
tokenizer.no_truncation()   # count ALL tokens, don't stop at 512

token_counts = [len(tokenizer.encode(c["text"]).ids) for c in chunks]

print("Chunks per course:")
for course, count in sorted(Counter(c["course"] for c in chunks).items()):
    print(f"  {course:10} {count}")

print(f"\nTokens per chunk: min={min(token_counts)}  "
      f"avg={sum(token_counts) // len(token_counts)}  max={max(token_counts)}")

too_long = [c["chunk_id"] for c, n in zip(chunks, token_counts) if n > 512]
print("Chunks over 512 tokens:", too_long if too_long else "none (good)")

print("\nChunks that mention 'evaluation':")
for c, n in zip(chunks, token_counts):
    if "evaluation" in c["text"].lower():
        pages = (str(c["page_start"]) if c["page_start"] == c["page_end"]
                 else f"{c['page_start']}-{c['page_end']}")
        print(f"  #{c['chunk_id']:<3} {c['file']:22} p.{pages:<6} {n} tokens")