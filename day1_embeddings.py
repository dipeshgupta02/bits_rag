import numpy as np
from fastembed import TextEmbedding

# Load the embedding model (the "meaning map" maker).
# The first run downloads it (~130 MB), so it takes a minute.
model = TextEmbedding("BAAI/bge-small-en-v1.5")

# Pretend these are small pieces ("chunks") cut from your PDFs
chunks = [
    "A deadlock occurs when processes wait forever for resources held by each other. "
    "Four conditions: mutual exclusion, hold and wait, no preemption, circular wait.",
    "CS F111 evaluation components: Mid-semester exam 30%, Comprehensive exam 40%, Quizzes 15%, Lab 15%.",
    "CS F112 evaluation components: Mid-semester exam 35%, Comprehensive exam 45%, Assignments 20%.",
    "Paging divides physical memory into fixed-size frames, which avoids external fragmentation.",
]

# Cosine similarity: how close are two points on the meaning map?
def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

# Turn every chunk into its list of 384 numbers
chunk_vecs = list(model.embed(chunks))
print("Each sentence becomes", len(chunk_vecs[0]), "numbers")

# Two test questions a student might ask
questions = [
    "When do processes get stuck waiting on each other?",
    "What is the mid-sem weightage in CS F112?",
]

for question in questions:
    q_vec = next(model.embed([question]))          # question -> numbers
    scores = [cosine(q_vec, v) for v in chunk_vecs]  # compare with each chunk
    ranked = sorted(zip(scores, chunks), reverse=True)  # best match first

    print(f"\nQuestion: {question}")
    for score, text in ranked:
        print(f"  {score:.3f}  {text[:70]}")