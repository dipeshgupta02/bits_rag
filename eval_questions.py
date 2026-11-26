# DEV questions: we looked at the data to write these, and tuned the system on them.
# "must_include" = words a correct answer has to contain ([] = read the answer yourself).

QUESTIONS = [
    # --- CS F213 handout ---
    {"question": "What is the mid-sem weightage in CS F213?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["25"]},
    {"question": "What are the evaluation components of CS F213?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["10", "25", "20", "35"]},
    {"question": "What happens if a student is caught cheating in CS F213?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["disciplinary"]},
    {"question": "Can I get a make-up exam in CS F213?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["Instruction Division"]},
    {"question": "When are the office hours for CS F213?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["Wednesday"]},
    {"question": "Which textbook is used in CS F213?",
     "file": "CSF213_handout.pdf", "page": 1, "must_include": []},

    # --- other handouts ---
    {"question": "When is the comprehensive exam for CS F372?",
     "file": "CSF372_handout.pdf", "page": 3, "must_include": ["Dec"]},
    {"question": "What is the mid-semester weightage for CS F372?",
     "file": "CSF372_handout.pdf", "page": 3, "must_include": ["25"]},
    {"question": "When is the midsem for CS F214?",
     "file": "CSF214_handout.pdf", "page": 3, "must_include": []},
    {"question": "What is the evaluation scheme of CS F351?",
     "file": "CSF351_handout.pdf", "page": 4, "must_include": []},

    # --- concept questions (no course code) ---
    {"question": "Explain method overriding and inheritance in Java",
     "file": "CSF213_slides.pdf", "page": 6, "must_include": []},
    {"question": "What is an unbounded wildcard in Java generics?",
     "file": "CSF213_slides.pdf", "page": 56, "must_include": []},

    # --- added Day 7: course names instead of codes, and exact-term questions ---
    {"question": "What is the mid-sem weightage in OOP?",
     "file": "CSF213_handout.pdf", "page": 2, "must_include": ["25"]},
    {"question": "When is the OS comprehensive exam?",
     "file": "CSF372_handout.pdf", "page": 3, "must_include": ["Dec"]},
    {"question": "What is the weightage of the Kernel Assignment in CS F372?",
     "file": "CSF372_handout.pdf", "page": 3, "must_include": ["20"]},
]