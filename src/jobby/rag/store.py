from qdrant_client import QdrantClient, models
from qdrant_client.models import Distance, VectorParams
from jobby.config import settings
from functools import lru_cache
from jobby.models import Chunk
from jobby.rag.embed import embed_texts
from jobby.rag.ingest import load_documents
from jobby.rag.chunk import chunk_document

COLLECTION_NAME = "profile_chunks"

def _create_collection(client: QdrantClient):
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
    )

@lru_cache()
def get_client():
    client = QdrantClient(path=str(settings.qdrant_path))

    if not client.collection_exists(COLLECTION_NAME):
        _create_collection(client)
    return client

# Deletes all profile chunks.
# Not via delete_collection: in local mode on Windows it removes the folder with
# shutil.rmtree(ignore_errors=True) while storage.sqlite is still open, so the delete fails
# silently and a re-created collection loads the old points again.
def reset_collection():
    client = get_client()
    if not client.collection_exists(COLLECTION_NAME):
        _create_collection(client)
        return

    while True:
        points, _ = client.scroll(collection_name=COLLECTION_NAME, limit=256, with_payload=False)
        if not points:
            break
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.PointIdsList(points=[point.id for point in points]),
        )

    remaining = client.count(COLLECTION_NAME).count
    if remaining != 0:
        raise RuntimeError(f"Vektordatenbank konnte nicht geleert werden: {remaining} Chunks übrig")

def load_profile_chunks() -> list[Chunk]:
    chunks = []
    for doc in load_documents(settings.profile_dir):
        chunks.extend(chunk_document(doc))
    return chunks

def count_chunks() -> int:
    return get_client().count(COLLECTION_NAME).count

def index_chunks(chunks: list[Chunk]):
    client = get_client()
    points = []
    chunk_texts = [chunk.text for chunk in chunks]
    embeds = embed_texts(chunk_texts, False)

    for chunk, embed in zip(chunks, embeds):
        points.append(
                models.PointStruct(
                    id=chunk.id,
                    vector=embed.tolist(),
                    payload= {"text": chunk.text,
                              "source": chunk.source,
                              "page": chunk.page
                              }
                )
        )
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )

def get_chunks_by_ids(ids: list[str]) -> dict[str, Chunk]:
    """Evidence lookup for the frontend. Ids from an earlier CV may no longer exist and are skipped."""
    if not ids:
        return {}
    points = get_client().retrieve(collection_name=COLLECTION_NAME, ids=ids, with_payload=True)
    return {
        str(point.id): Chunk(
            text=point.payload["text"],
            source=point.payload["source"],
            id=str(point.id),
            page=point.payload.get("page"),
        )
        for point in points
    }


def list_indexed_chunks() -> list[Chunk]:
    client = get_client()
    chunks = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=COLLECTION_NAME, limit=256, offset=offset, with_payload=True,
        )
        for point in points:
            chunks.append(Chunk(
                text=point.payload["text"],
                source=point.payload["source"],
                id=str(point.id),
                page=point.payload.get("page"),
            ))
        if offset is None:
            break
    chunks.sort(key=lambda c: (c.source, c.page or 0))
    return chunks
