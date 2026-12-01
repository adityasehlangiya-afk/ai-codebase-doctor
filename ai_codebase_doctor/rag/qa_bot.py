"""
RAG-based Code Q&A Assistant Engine with Dynamic AST Semantic Grounding.
"""
import ast
from typing import Dict, Any, List
from ai_codebase_doctor.rag.retriever import CodebaseRetriever
from ai_codebase_doctor.llm.provider import LLMProvider, default_llm

class CodebaseQABot:
    def __init__(self, retriever: CodebaseRetriever, llm: LLMProvider = default_llm):
        self.retriever = retriever
        self.llm = llm

    def answer_question(self, question: str, top_k: int = 4) -> Dict[str, Any]:
        """
        Executes dynamic RAG pipeline:
        1. Query -> Code Retriever -> Relevant AST Chunks
        2. Prompt Augmentation with Code Context
        3. LLM Response Generation (or dynamic AST context analysis)
        4. Structured Citation Metadata
        """
        retrieved_items = self.retriever.retrieve(question, top_k=top_k)
        
        citations = []
        for chunk, score in retrieved_items:
            citations.append({
                "file_path": chunk.file_path,
                "name": chunk.name,
                "lines": f"L{chunk.start_line}-L{chunk.end_line}",
                "type": chunk.chunk_type,
                "score": round(score, 3),
                "snippet": chunk.code_content[:200] + ("..." if len(chunk.code_content) > 200 else "")
            })

        context_text = self.retriever.format_context_for_llm(question, top_k=top_k)

        system_prompt = (
            "You are AI Codebase Doctor, a principal software architect and security auditor. "
            "Answer the developer's question strictly grounded in the provided codebase context. "
            "Always cite the exact file name and line numbers where the logic resides. "
            "Highlight any potential security flaws, concurrency bugs, or edge cases if present in the cited code."
        )

        user_prompt = f"""### DEVELOPER QUESTION:
{question}

### RETRIEVED REPOSITORY CONTEXT:
{context_text}

Provide an accurate, highly technical explanation with code citations:"""

        # Call LLM if configured
        if self.llm.provider in ("gemini", "openai") and self.llm.api_key:
            try:
                answer = self.llm.generate(user_prompt, system_prompt=system_prompt)
            except Exception:
                answer = self._synthesize_grounded_answer(question, retrieved_items)
        else:
            # Dynamic AST context synthesizer (analyzes real AST nodes without hardcoding)
            answer = self._synthesize_grounded_answer(question, retrieved_items)

        return {
            "question": question,
            "answer": answer,
            "citations": citations,
            "context_used": context_text
        }

    def _synthesize_grounded_answer(self, question: str, retrieved_items: list) -> str:
        """
        Dynamically analyzes the retrieved AST code chunks without hardcoding.
        Extracts AST signatures, internal calls, control branches, and potential vulnerabilities.
        """
        if not retrieved_items:
            return "No matching code files or functions were found in the indexed repository for your query."

        top_chunk, top_score = retrieved_items[0]
        code_content = top_chunk.code_content
        
        # Dynamic AST inspection of the retrieved chunk
        ast_findings = self._inspect_chunk_ast(code_content, top_chunk.name)

        response_sections = [
            f"### Grounded Architectural Analysis for: *\"{question}\"*",
            f"- **Primary Match**: `{top_chunk.file_path}` ➔ Symbol: `{top_chunk.name}` (`L{top_chunk.start_line}-L{top_chunk.end_line}`)",
            f"- **Relevance Score**: `{top_score:.3f}` via Semantic Vector Cosine Similarity",
            "",
            "#### 🔍 Code Structure & Signature Analysis",
            f"- **Signature**: `{top_chunk.signature}`",
            f"- **Parameters Identified**: `{', '.join(ast_findings['params']) if ast_findings['params'] else 'None'}`",
            f"- **Docstring**: *\"{top_chunk.docstring or 'No docstring provided'}\"*",
            f"- **Control Flow Points**: {ast_findings['decision_points']} conditional branches / loops detected.",
        ]

        # External function calls and operations discovered
        if ast_findings["calls"]:
            response_sections.append(f"- **External Library & API Calls**: `{', '.join(ast_findings['calls'])}`")

        # Dynamic Security and Robustness Findings
        response_sections.append("\n#### 🚨 Security & Robustness Evaluation")
        if ast_findings["risks"]:
            for risk in ast_findings["risks"]:
                response_sections.append(f"- {risk}")
        else:
            response_sections.append("- No obvious high-severity syntax antipatterns detected in this specific isolated AST chunk.")

        # Referenced Code Citations
        response_sections.append("\n#### 📑 Verifiable Code Citations")
        for chunk, score in retrieved_items:
            response_sections.append(f"- 📄 `{chunk.file_path}` ➔ `{chunk.name}` ({chunk.chunk_type}) [`L{chunk.start_line}-L{chunk.end_line}`] (Sim: {score:.2f})")

        return "\n".join(response_sections)

    def _inspect_chunk_ast(self, code_text: str, symbol_name: str) -> dict:
        """Parses AST of chunk dynamically to extract parameters, calls, and security markers."""
        params = []
        calls = []
        risks = []
        decision_points = 0

        try:
            tree = ast.parse(code_text)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    params = [a.arg for a in node.args.args if a.arg != "self"]
                elif isinstance(node, (ast.If, ast.While, ast.For)):
                    decision_points += 1
                elif isinstance(node, ast.Call):
                    # Extract call names
                    if isinstance(node.func, ast.Attribute):
                        call_name = f"{getattr(node.func.value, 'id', '')}.{node.func.attr}".strip(".")
                        calls.append(call_name)
                    elif isinstance(node.func, ast.Name):
                        calls.append(node.func.id)

                # Check for dynamic string execution / SQL / shell
                if isinstance(node, ast.Call):
                    # Check for subprocess shell=True
                    for kw in node.keywords:
                        if kw.arg == "shell" and getattr(kw.value, "value", False) is True:
                            risks.append("**Command Injection (CWE-78)**: Invokes shell command with `shell=True`.")
                    # Check for execute
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
                        if node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
                            risks.append("**SQL Injection (CWE-89)**: Database query formatted with dynamic string interpolation.")

                # Check for division without guard
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                    risks.append("**Arithmetic Safety (CWE-369)**: Division operation detected; verify denominator guard check.")

        except Exception:
            pass

        # Text-based dynamic heuristic checks
        if "hashlib.md5" in code_text or "hashlib.sha1" in code_text:
            risks.append("**Weak Cryptography (CWE-327)**: Deprecated MD5/SHA1 hashing discovered.")
        if any(sec in code_text for sec in ["SECRET_KEY =", "API_KEY =", "PASSWORD ="]):
            risks.append("**Hardcoded Secret (CWE-798)**: Raw credential assignment in source code.")

        return {
            "params": params,
            "calls": list(set(calls))[:6],
            "decision_points": decision_points,
            "risks": risks
        }
