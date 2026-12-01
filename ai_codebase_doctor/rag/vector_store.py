"""
Vector Index & Embedding Store for Semantic Code Search (ChromaDB / TF-IDF Vectorizer).
"""
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ai_codebase_doctor.rag.code_chunker import CodeChunk

class CodeVectorStore:
    def __init__(self):
        self.chunks: List[CodeChunk] = []
        self.vectorizer = TfidfVectorizer(
            token_pattern=r'(?u)\b[a-zA-Z_][a-zA-Z0-9_]*\b',
            ngram_range=(1, 2)
        )
        self.tfidf_matrix = None
        self.is_indexed = False

    def add_chunks(self, chunks: List[CodeChunk]):
        """Adds code chunks to the vector index and computes representations."""
        if not chunks:
            return

        self.chunks = chunks
        corpus = []
        for c in chunks:
            # Combine signature, docstring, file path, and code content for rich semantic indexing
            searchable_text = f"{c.file_path} {c.name} {c.signature} {c.docstring}\n{c.code_content}"
            corpus.append(searchable_text)

        self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        self.is_indexed = True

    def similarity_search(self, query: str, top_k: int = 4) -> List[Tuple[CodeChunk, float]]:
        """
        Executes semantic cosine similarity search against indexed code chunks.
        Returns tuples of (CodeChunk, similarity_score).
        """
        if not self.is_indexed or not self.chunks or self.tfidf_matrix is None:
            return []

        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix)[0]

        # Sort descending by similarity score
        ranked_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in ranked_indices:
            score = float(scores[idx])
            results.append((self.chunks[idx], score))

        return results

    def get_all_chunks(self) -> List[CodeChunk]:
        return self.chunks
