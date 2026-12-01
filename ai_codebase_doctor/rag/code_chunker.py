"""
AST-aware Code Chunker for Semantic Repository Indexing.
"""
import ast
from pathlib import Path
from typing import List, Dict, Any
from pydantic import BaseModel

class CodeChunk(BaseModel):
    chunk_id: str
    file_path: str
    chunk_type: str  # 'function', 'class', 'module_header'
    name: str
    start_line: int
    end_line: int
    signature: str
    code_content: str
    docstring: str = ""

class ASTCodeChunker:
    @staticmethod
    def chunk_file(file_path: Path, repo_root: Path) -> List[CodeChunk]:
        """Parses a file and produces semantic code chunks."""
        chunks: List[CodeChunk] = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()
        except Exception:
            return []

        rel_path = str(file_path.relative_to(repo_root))

        if file_path.suffix == ".py":
            try:
                tree = ast.parse(content, filename=str(file_path))
                
                # Extract top-level functions and classes
                for node in tree.body:
                    if isinstance(node, ast.FunctionDef):
                        doc = ast.get_docstring(node) or ""
                        start = node.lineno
                        end = getattr(node, "end_lineno", start + len(node.body))
                        code = "\n".join(lines[start - 1:end])
                        sig = f"def {node.name}({', '.join(a.arg for a in node.args.args)})"
                        
                        chunks.append(CodeChunk(
                            chunk_id=f"{rel_path}::{node.name}:{start}",
                            file_path=rel_path,
                            chunk_type="function",
                            name=node.name,
                            start_line=start,
                            end_line=end,
                            signature=sig,
                            code_content=code,
                            docstring=doc
                        ))

                    elif isinstance(node, ast.ClassDef):
                        doc = ast.get_docstring(node) or ""
                        start = node.lineno
                        end = getattr(node, "end_lineno", start + len(node.body))
                        code = "\n".join(lines[start - 1:end])
                        sig = f"class {node.name}"

                        chunks.append(CodeChunk(
                            chunk_id=f"{rel_path}::{node.name}:{start}",
                            file_path=rel_path,
                            chunk_type="class",
                            name=node.name,
                            start_line=start,
                            end_line=end,
                            signature=sig,
                            code_content=code,
                            docstring=doc
                        ))

            except SyntaxError:
                pass

        # If no AST chunks or non-python file, create sliding window chunks
        if not chunks and lines:
            chunk_size = 40
            for i in range(0, len(lines), chunk_size):
                chunk_lines = lines[i:i + chunk_size]
                start = i + 1
                end = min(len(lines), i + chunk_size)
                chunks.append(CodeChunk(
                    chunk_id=f"{rel_path}:L{start}-L{end}",
                    file_path=rel_path,
                    chunk_type="module_block",
                    name=f"lines_{start}_{end}",
                    start_line=start,
                    end_line=end,
                    signature=f"{rel_path} [{start}:{end}]",
                    code_content="\n".join(chunk_lines),
                    docstring=""
                ))

        return chunks
