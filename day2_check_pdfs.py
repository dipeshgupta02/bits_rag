from pathlib import Path
import pymupdf  # PyMuPDF: reads PDF files

DATA_DIR = Path("data")

for pdf_path in sorted(DATA_DIR.glob("*.pdf")):
    doc = pymupdf.open(pdf_path)
    total_chars = 0
    empty_pages = 0
    for page in doc:
        text = page.get_text()
        total_chars += len(text.strip())
        if len(text.strip()) < 20:   # almost no text on this page
            empty_pages += 1

    status = "OK" if total_chars > 200 else "NO TEXT (scanned?)"
    print(f"{pdf_path.name:35} pages={len(doc):3}  chars={total_chars:6}  "
          f"empty_pages={empty_pages:3}  {status}")

    # Show a small sample of page 1 so we can see what the text looks like
    first_page = doc[0].get_text().strip().replace("\n", " ")
    print("   page 1 sample:", first_page[:150] or "(nothing)")
    print()