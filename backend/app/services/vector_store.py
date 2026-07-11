import chromadb
from app.services.embedder import (
    get_text_embedding,
    get_image_embedding,
    get_combined_embedding
)

client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(
    name="mrare_items",
    metadata={"hnsw:space": "cosine"}
)


def store_item(id, text, image_path, metadata):
    embedding = get_combined_embedding(text, image_path)
    collection.add(
        ids=[id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[metadata]
    )


def store_text_item(id, text, metadata):
    embedding = get_text_embedding(text)
    collection.add(
        ids=[id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[metadata]
    )


def search_by_text(query, n_results=10):
    embedding = get_text_embedding(query)
    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results
    )
    return results


def search_by_image(image_path, n_results=10):
    embedding = get_image_embedding(image_path)
    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results
    )
    return results


def search_combined(text, image_path, n_results=10):
    embedding = get_combined_embedding(text, image_path)
    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results
    )
    return results


def delete_item(id):
    collection.delete(ids=[id])


def get_collection_count():
    return collection.count()