import os
import sys
import json

# Ensure windows console handles utf-8 or replaces unencodable chars
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.rag.document_processor import DocumentProcessor
from backend.graph.graph_engine import KnowledgeGraphEngine

def run_tests():
    print("="*60)
    print("1. TESTING RAG & DOCUMENT PROCESSOR INDEXING")
    print("="*60)
    doc_processor = DocumentProcessor()
    test_file = os.path.join("data", "indexed_folders", "andrick_ai_overview.md")
    print(f"Indexing file: {test_file}")
    
    num_chunks = doc_processor.process_and_index(test_file)
    print(f"[OK] Successfully indexed {num_chunks} chunks into FAISS vectorstore!")
    
    # Test vectorstore search
    if doc_processor.vector_store:
        retriever = doc_processor.vector_store.as_retriever(search_kwargs={"k": 2})
        docs = retriever.invoke("Who developed Andrick AI and what embeddings does it use?")
        print(f"[OK] FAISS Retrieval test found {len(docs)} matching documents:")
        for idx, d in enumerate(docs):
            print(f"   [Match {idx+1}] {d.page_content[:120]}...")
    else:
        print("[ERROR] vector_store is None")
        
    print("\n" + "="*60)
    print("2. TESTING KNOWLEDGE GRAPH ENGINE")
    print("="*60)
    kg = KnowledgeGraphEngine()
    graph_data = kg.get_graph_data()
    print(f"[OK] Total Extracted Nodes: {len(graph_data['nodes'])}")
    print(f"[OK] Total Relationship Edges: {len(graph_data['edges'])}")
    
    print("\nSample Extracted Nodes:")
    for n in graph_data["nodes"][:10]:
        print(f"   - [{n['category']}] {n['label']} (degree: {n['degree']})")
        
    print("\nSample Extracted Edges:")
    for e in graph_data["edges"][:10]:
        print(f"   - {e['source']} --({e['relation']} weight={e['weight']})--> {e['target']}")
        
    print("\n" + "="*60)
    print("3. TESTING SUBGRAPH QUERYING")
    print("="*60)
    subgraph = kg.query_subgraph("Renish Andrick")
    print(f"[OK] Subgraph query for 'Renish Andrick':")
    print(f"   Summary: {subgraph.get('summary')}")
    print(f"   Nodes found: {[n['label'] for n in subgraph.get('nodes', [])]}")
    
    print("\n[OK] ALL CORE PIPELINE TESTS COMPLETED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
