import json
import sys
from pathlib import Path

chunks = json.loads(Path("data/chunks.json").read_text(encoding="utf-8"))

# Print every chunk whose number you type after the script name
for arg in sys.argv[1:]:
    c = chunks[int(arg)]
    print(f"===== chunk #{c['chunk_id']} | {c['course']} | {c['file']} "
          f"| pages {c['page_start']}-{c['page_end']} =====")
    print(c["text"])
    print()