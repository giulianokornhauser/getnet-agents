import chromadb
from app.config import settings

client = chromadb.PersistentClient(path=settings.chroma_path)


def get_collection():
    return client.get_or_create_collection(
        name=settings.collection,
        metadata={"hnsw:space": "cosine"},
    )