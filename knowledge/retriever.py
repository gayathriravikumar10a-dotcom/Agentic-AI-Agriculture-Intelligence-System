from pathlib import Path
from functools import lru_cache

import chromadb
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parent.parent
VECTOR_STORE_DIR = PROJECT_ROOT / "knowledge" / "vector_store"

COLLECTION_NAME = "agriculture_knowledge"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the embedding model only when retrieval is required."""
    return SentenceTransformer(EMBEDDING_MODEL_NAME)


@lru_cache(maxsize=1)
def get_collection():
    """Initialize the independent agricultural vector database."""
    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(VECTOR_STORE_DIR)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def retrieve_agriculture_knowledge(
    question: str,
    top_k: int = 3,
) -> list[dict]:
    """Retrieve relevant agricultural knowledge chunks."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k < 1
    ):
        raise ValueError("top_k must be a positive integer.")

    collection = get_collection()
    total_documents = collection.count()

    if total_documents == 0:
        return []

    model = get_embedding_model()

    query_embedding = model.encode(
        question.strip(),
        normalize_embeddings=True,
    ).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_documents),
        include=["documents", "metadatas", "distances"],
    )

    retrieved_chunks = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances,
    ):
        if not document or distance is None:
            continue

        retrieved_chunks.append({
            "content": document,
            "source": (metadata or {}).get("source", "Unknown"),
            "distance": float(distance),
        })

    return retrieved_chunks


if __name__ == "__main__":
    results = retrieve_agriculture_knowledge(
        "How can farmers improve soil fertility?",
        top_k=3,
    )

    if not results:
        print("No agricultural documents have been indexed yet.")

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Source:", result["source"])
        print("Distance:", result["distance"])
        print("Content:", result["content"])
