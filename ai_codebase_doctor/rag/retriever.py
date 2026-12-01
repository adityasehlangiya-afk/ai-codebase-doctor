"""
Semantic Code Retriever & Repository Indexer.
"""
from pathlib import Path
from typing import List, Tuple, Dict, Any
from ai_codebase_doctor.config import SUPPORTED_EXTENSIONS, IGNORED_DIRS
from ai_codebase_doctor.rag.code_chunker import ASTCodeChunker, CodeChunk
from ai_codebase_doctor.rag.vector_store import CodeVectorStore

class CodebaseRetriever:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.vector_store = CodeVectorStore()
        self.indexed_files_count = 0
        self.total_chunks_count = 0

    def index_repository(self):
        """Indexes all supported source files in the repository."""
        all_chunks: List[CodeChunk] = []
        files_indexed = 0

        if not self.repo_path.exists():
            return

        for file_path in self.repo_path.rglob("*"):
            if file_path.is_file() and file_path.suffix in SUPPORTED_EXTENSIONS:
                if any(part in IGNORED_DIRS for part in file_path.parts):
                    continue
                
                chunks = ASTCodeChunker.chunk_file(file_path, self.repo_path)
                all_chunks.extend(chunks)
                files_indexed += 1

        self.vector_store.add_chunks(all_chunks)
        self.indexed_files_count = files_indexed
        self.total_chunks_count = len(all_chunks)

    def retrieve(self, query: str, top_k: int = 4) -> List[Tuple[CodeChunk, float]]:
        """Retrieves most relevant code chunks for a query."""
        return self.vector_store.similarity_search(query, top_k=top_k)

    def format_context_for_llm(self, query: str, top_k: int = 4) -> str:
        """Formats retrieved chunks into a clean prompt context block."""
        results = self.retrieve(query, top_k=top_k)
        if not results:
            return "No relevant code chunks found in the repository."

        context_parts = []
        for i, (chunk, score) in enumerate(results, 1):
            header = f"--- Context Block #{i} | File: {chunk.file_path} | Lines: {chunk.start_line}-{chunk.end_line} | Relevance: {score:.2f} ---"
            context_parts.append(f"{header}\n{chunk.code_content}\n")

        return "\n".join(context_parts)
