import os
import sys

# Ensure windows console handles utf-8
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from backend.main import app

def test_backend_endpoints():
    print("="*60)
    print("TESTING FASTAPI BACKEND ENDPOINTS VIA TESTCLIENT")
    print("="*60)
    
    with TestClient(app) as client:
        # 1. Status Check
        print("1. Testing GET /api/status ...")
        res_status = client.get("/api/status")
        assert res_status.status_code == 200, f"Expected 200, got {res_status.status_code}"
        print(f"   [OK] /api/status response: {res_status.json()}")
        
        # 2. Documents endpoint
        print("\n2. Testing GET /api/documents ...")
        res_docs = client.get("/api/documents")
        assert res_docs.status_code == 200, f"Expected 200, got {res_docs.status_code}"
        docs_list = res_docs.json()
        print(f"   [OK] /api/documents returned {len(docs_list)} indexed documents:")
        for d in docs_list[:5]:
            print(f"       - {d['filename']} ({d['doc_type']})")
            
        # 3. Knowledge Graph endpoint
        print("\n3. Testing GET /api/graph ...")
        res_graph = client.get("/api/graph")
        assert res_graph.status_code == 200, f"Expected 200, got {res_graph.status_code}"
        graph_data = res_graph.json()
        print(f"   [OK] /api/graph returned {len(graph_data.get('nodes', []))} nodes and {len(graph_data.get('edges', []))} edges.")
        
    print("\n[OK] ALL FASTAPI ENDPOINT TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_backend_endpoints()
