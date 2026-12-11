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

# Deletes all profile chunks by dropping and recreating the collection
def reset_collection():
    client = get_client()
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)
    _create_collection(client)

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