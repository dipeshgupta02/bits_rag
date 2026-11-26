import json
import sys
from pathlib import Path

# Usage: python find_text.py CSF351 make-up
#        (part of the file name, then the words to look for)
chunks = json.loads(Path("data/chunks.json").read_text(encoding="utf-8"))
file_part = sys.argv[1].lower()
words = " ".join(sys.argv[2:]).lower()

found = 0
for c in chunks:
    text = c["text"].lower()
    if file_part in c["file"].lower() and words in text:
        found += 1
        i = text.index(words)
        pages = (str(c["page_start"]) if c["page_start"] == c["page_end"]
                 else f"{c['page_start']}-{c['page_end']}")
        print(f"#{c['chunk_id']}  {c['file']}  p.{pages}")
        print(f"   ...{c['text'][max(0, i - 80): i + 220]}...\n")
print(f"{found} chunk(s) found")