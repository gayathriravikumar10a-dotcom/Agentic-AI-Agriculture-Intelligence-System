from pathlib import Path
import hashlib
import re

from pypdf import PdfReader

from knowledge.retriever import (
    get_collection,
    get_embedding_model,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = PROJECT_ROOT / "knowledge" / "documents"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
BATCH_SIZE = 32


def extract_pdf_pages(pdf_path: Path) -> list[dict]:
    """Extract text from a PDF while preserving page numbers."""
    reader = PdfReader(str(pdf_path))
    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = re.sub(r"\s+", " ", text).strip()

        if text:
            pages.append({
                "page": page_number,
                "text": text,
            })

    return pages


def split_into_chunks(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def ingest_pdf(pdf_path: Path) -> int:
    """Extract, chunk, embed, and store one PDF."""
    pages = extract_pdf_pages(pdf_path)

    if not pages:
        print(f"WARNING: No extractable text found in {pdf_path.name}")
        return 0

    documents = []
    metadatas = []
    ids = []

    relative_source = str(pdf_path.relative_to(PROJECT_ROOT))

    for page_data in pages:
        chunks = split_into_chunks(page_data["text"])

        for chunk_index, chunk in enumerate(chunks):
            document_id = hashlib.sha256(
                f"{relative_source}:{page_data['page']}:{chunk_index}:{chunk}".encode("utf-8")
            ).hexdigest()

            documents.append(chunk)
            metadatas.append({
                "source": pdf_path.name,
                "source_path": relative_source,
                "page": page_data["page"],
                "chunk_index": chunk_index,
            })
            ids.append(document_id)

    if not documents:
        return 0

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

    return len(documents)


def ingest_directory(directory: Path = DOCUMENTS_DIR) -> dict:
    """Ingest every PDF in the documents directory."""
    directory.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(directory.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in: {directory}")
        return {
            "files_processed": 0,
            "chunks_stored": 0,
        }

    total_chunks = 0
    successful_files = 0

    for pdf_path in pdf_files:
        try:
            chunk_count = ingest_pdf(pdf_path)
            total_chunks += chunk_count
            successful_files += 1
            print(f"{pdf_path.name}: {chunk_count} chunks stored")

        except Exception as exc:
            print(f"ERROR processing {pdf_path.name}: {exc}")

    summary = {
        "files_processed": successful_files,
        "chunks_stored": total_chunks,
    }

    print("\n========== INGESTION SUMMARY ==========")
    print(f"PDF files processed: {summary['files_processed']}")
    print(f"Chunks stored: {summary['chunks_stored']}")

    return summary


if __name__ == "__main__":
    ingest_directory()
