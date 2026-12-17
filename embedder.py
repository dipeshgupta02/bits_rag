from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

# Load the model once, when this file is imported
model = TextEmbedding(MODEL_NAME, cache_dir="models_cache")   # permanent folder, not Windows Temp


def embed_texts(texts):
    """Turn a list of texts into a list of vectors (each a list of 384 floats)."""
    return [vector.tolist() for vector in model.embed(texts)]


def embed_one(text):
    """Turn one text (e.g. a question) into one vector."""
    return embed_texts([text])[0]


def to_pgvector(vector):
    """[0.1, 0.2, ...] -> '[0.100000,0.200000,...]', the text format pgvector understands."""
    return "[" + ",".join(f"{x:.6f}" for x in vector) + "]"