from __future__ import annotations

from typing import Any, Callable

from .chunking import _dot
from .embeddings import _mock_embed
from .models import Document


class EmbeddingStore:
    """
    A vector store for text chunks.

    Tries to use ChromaDB if available; falls back to an in-memory store.
    The embedding_fn parameter allows injection of mock embeddings for tests.
    """

    def __init__(
        self,
        collection_name: str = "documents",
        embedding_fn: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._embedding_fn = embedding_fn or _mock_embed
        self._collection_name = collection_name
        self._use_chroma = False
        self._store: list[dict[str, Any]] = []
        self._collection = None
        self._next_index = 0

        try:
            import chromadb  # noqa: F401

            self._chroma_client = chromadb.Client()
            try:
                self._chroma_client.delete_collection(name=self._collection_name)
            except Exception:
                pass
            self._collection = self._chroma_client.get_or_create_collection(name=self._collection_name)
            self._use_chroma = True
        except Exception:
            self._use_chroma = False
            self._collection = None

    def _make_record(self, doc: Document) -> dict[str, Any]:
        embed = self._embedding_fn(doc.content)
        return {
            "id": doc.id,
            "content": doc.content,
            "metadata": doc.metadata,
            "embedding": embed
        }

    def _search_records(self, query: str, records: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_embed = self._embedding_fn(query)
        results = []
        for rec in records:
            score = _dot(query_embed, rec["embedding"])
            res = rec.copy()
            res["score"] = score
            results.append(res)
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def add_documents(self, docs: list[Document]) -> None:
        """
        Embed each document's content and store it.
        """
        if self._use_chroma and self._collection is not None:
            import uuid
            ids, documents, embeddings, metadatas = [], [], [], []
            for doc in docs:
                rec = self._make_record(doc)
                ids.append(f"{rec['id']}_{uuid.uuid4()}")
                documents.append(rec["content"])
                embeddings.append(rec["embedding"])
                
                meta = dict(rec["metadata"]) if rec["metadata"] else {}
                if not meta:
                    meta["doc_id"] = rec["id"]
                metadatas.append(meta)
            if ids:
                self._collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
        else:
            for doc in docs:
                # the in-memory array doesn't strictly need uuid
                self._store.append(self._make_record(doc))

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Find the top_k most similar documents to query.
        """
        if self._use_chroma and self._collection is not None:
            query_embed = self._embedding_fn(query)
            res = self._collection.query(query_embeddings=[query_embed], n_results=top_k)
            results = []
            if res["ids"] and res["ids"][0]:
                for i in range(len(res["ids"][0])):
                    results.append({
                        "id": res["ids"][0][i],
                        "content": res["documents"][0][i],
                        "metadata": res["metadatas"][0][i] if res["metadatas"] else {},
                        "score": 1.0 - (res["distances"][0][i] if res["distances"] else 0.0)
                    })
            return results
        else:
            return self._search_records(query, self._store, top_k)

    def get_collection_size(self) -> int:
        """Return the total number of stored chunks."""
        if self._use_chroma and self._collection is not None:
            return self._collection.count()
        return len(self._store)

    def search_with_filter(self, query: str, top_k: int = 3, metadata_filter: dict = None) -> list[dict]:
        """
        Search with optional metadata pre-filtering.
        """
        if not metadata_filter:
            return self.search(query, top_k)
            
        if self._use_chroma and self._collection is not None:
            query_embed = self._embedding_fn(query)
            res = self._collection.query(query_embeddings=[query_embed], n_results=top_k, where=metadata_filter)
            results = []
            if res["ids"] and res["ids"][0]:
                for i in range(len(res["ids"][0])):
                    results.append({
                        "id": res["ids"][0][i],
                        "content": res["documents"][0][i],
                        "metadata": res["metadatas"][0][i] if res["metadatas"] else {},
                        "score": 1.0 - (res["distances"][0][i] if res["distances"] else 0.0)
                    })
            return results
        else:
            filtered_records = []
            for rec in self._store:
                match = True
                for k, v in metadata_filter.items():
                    if rec["metadata"].get(k) != v:
                        match = False
                        break
                if match:
                    filtered_records.append(rec)
            return self._search_records(query, filtered_records, top_k)

    def delete_document(self, doc_id: str) -> bool:
        """
        Remove all chunks belonging to a document.
        """
        if self._use_chroma and self._collection is not None:
            initial_len = self._collection.count()
            try:
                self._collection.delete(where={"doc_id": doc_id})
            except Exception:
                pass
            try:
                self._collection.delete(ids=[doc_id])
            except Exception:
                pass
            return self._collection.count() < initial_len
        else:
            initial_len = len(self._store)
            self._store = [
                r for r in self._store 
                if r["id"] != doc_id and r["metadata"].get("doc_id") != doc_id
            ]
            return len(self._store) < initial_len
