from pathlib import Path
import hashlib

import pyarrow.parquet as pq

from knowledge.retriever import (
    get_collection,
    get_embedding_model,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PARQUET_FILE = (
    PROJECT_ROOT
    / "knowledge"
    / "documents"
    / "train-00000-of-00001.parquet"
)

BATCH_SIZE = 32
SOURCE_NAME = "KisanVaani Agriculture QA Dataset"


def load_unique_records(parquet_file: Path) -> tuple[list[dict], int]:
    """Load valid, unique question-answer pairs from Parquet."""

    if not parquet_file.exists():
        raise FileNotFoundError(f"Dataset not found: {parquet_file}")

    table = pq.read_table(parquet_file)

    required_columns = {"question", "answers"}
    if not required_columns.issubset(set(table.column_names)):
        raise ValueError(
            "Dataset must contain question and answers columns."
        )

    original_count = table.num_rows
    unique_records = {}

    for row in table.select(["question", "answers"]).to_pylist():
        question = (row["question"] or "").strip()
        answer = (row["answers"] or "").strip()

        if question and answer:
            unique_records.setdefault(
                (question, answer),
                {"question": question, "answer": answer},
            )

    return list(unique_records.values()), original_count



def ingest_parquet(parquet_file: Path = PARQUET_FILE) -> dict:
    """Deduplicate, embed, and store agriculture QA records."""

    records, original_count = load_unique_records(parquet_file)

    if not records:
        print("No valid question-answer records found.")
        return {
            "records_loaded": 0,
            "unique_records": 0,
            "records_stored": 0,
        }

    documents = []
    metadatas = []
    ids = []

    for record in records:
        question = record["question"]
        answer = record["answer"]

        document = (
            f"Question: {question}\n"
            f"Answer: {answer}"
        )

        document_id = hashlib.sha256(
            document.encode("utf-8")
        ).hexdigest()

        documents.append(document)

        metadatas.append({
            "source": SOURCE_NAME,
            "source_type": "parquet_qa",
            "question": question,
        })

        ids.append(document_id)

    collection = get_collection()
    model = get_embedding_model()

    for start in range(0, len(documents), BATCH_SIZE):
        end = start + BATCH_SIZE

        batch_documents = documents[start:end]

        batch_embeddings = model.encode(
            batch_documents,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()

        collection.upsert(
            ids=ids[start:end],
            documents=batch_documents,
            metadatas=metadatas[start:end],
            embeddings=batch_embeddings,
        )

        print(
            f"Stored {min(end, len(documents))}"
            f"/{len(documents)} records"
        )

    summary = {
        "records_loaded": original_count,
        "unique_records": len(records),
        "records_stored": len(documents),
    }

    print("\n========== PARQUET INGESTION SUMMARY ==========")
    print(f"Original records: {summary['records_loaded']}")
    print(f"Unique records: {summary['unique_records']}")
    print(f"Records stored: {summary['records_stored']}")
    print(f"ChromaDB collection count: {collection.count()}")

    return summary


if __name__ == "__main__":
    ingest_parquet()
