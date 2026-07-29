# Andrick AI - Personal Knowledge Operating System

Andrick AI is a privacy-first, offline-capable Personal Knowledge Assistant developed by Renish Andrick. It integrates Retrieval-Augmented Generation (RAG) with local Large Language Models (LLMs) to provide secure knowledge management.

## System Architecture

1. **FastAPI Backend**: Built with Python and FastAPI, serving REST endpoints for real-time chat, document indexing, and knowledge graph exploration.
2. **LangChain & Ollama Integration**: Uses LangChain to orchestrate local Ollama models such as Qwen 2.5 (qwen2.5:3b), running on local hardware without cloud data leakage.
3. **FAISS Vector Store**: Embeds and indexes documents (.pdf, .docx, .md, .csv) using the BAAI bge-small-en-v1.5 embedding model from HuggingFace.
4. **Knowledge Graph Engine**: Built using SpaCy (en_core_web_sm) and NetworkX to extract entities, concepts, and relationships across user documents.
5. **Streamlit Frontend**: Features a responsive multi-tab interface for Chat, Knowledge Graph visualization, and Document Management.

## Key Technologies & Entities
- **Renish Andrick**: Lead Developer and Architect of Andrick AI.
- **Qwen 2.5**: Primary LLM running locally via Ollama.
- **HuggingFace**: Provider of BAAI/bge-small-en-v1.5 sentence embeddings.
- **FastAPI & Streamlit**: Primary Python frameworks powering the backend and frontend.
- **NetworkX**: Core library used for graph algorithms and relationship tracking.
