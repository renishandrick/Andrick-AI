import streamlit as st
import requests
import pandas as pd
import time

st.set_page_config(
    page_title="Andrick AI - Knowledge OS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for modern premium look
st.markdown("""
<style>
    .reportview-container {
        background: #0f172a;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #1e293b;
        border-radius: 8px 8px 0px 0px;
        padding: 10px 20px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #3b82f6 !important;
        color: white !important;
    }
</style>
""", unsafe_allow_html=True)

st.title("🧠 Andrick AI - Personal Knowledge OS")

API_BASE = "http://localhost:8000/api"

# Sidebar System Status
st.sidebar.title("⚡ System Status")
try:
    status_res = requests.get(f"{API_BASE}/status", timeout=2)
    if status_res.status_code == 200:
        st.sidebar.success("🟢 Backend API: Online")
    else:
        st.sidebar.warning("🟡 Backend API: Degraded")
except Exception:
    st.sidebar.error("🔴 Backend API: Offline")

st.sidebar.markdown("---")
st.sidebar.markdown("### 🛠️ Quick Actions")
if st.sidebar.button("🔄 Reset Conversation Memory"):
    st.session_state.messages = []
    st.session_state.conversation_id = None
    st.sidebar.info("Conversation reset!")

# Main Tabs
tab_chat, tab_graph, tab_docs = st.tabs([
    "💬 Assistant & RAG",
    "🕸️ Knowledge Graph",
    "📁 Document Manager"
])

# ==========================================
# TAB 1: ASSISTANT & CHAT
# ==========================================
with tab_chat:
    st.markdown("### Interactive Personal Assistant")
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = None

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask Andrick AI anything about your knowledge base..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Retrieving knowledge and synthesizing response..."):
                try:
                    payload = {"message": prompt}
                    if st.session_state.conversation_id:
                        payload["conversation_id"] = st.session_state.conversation_id
                        
                    res = requests.post(f"{API_BASE}/chat", json=payload, timeout=60)
                    data = res.json()
                    response_text = data.get("response", "Error: No response format matched.")
                    
                    if "conversation_id" in data:
                        st.session_state.conversation_id = data["conversation_id"]
                        
                except Exception as e:
                    response_text = f"Connection Error: Could not reach backend API ({e})"
                
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})

# ==========================================
# TAB 2: KNOWLEDGE GRAPH
# ==========================================
with tab_graph:
    st.markdown("### 🕸️ Document & Concept Knowledge Graph")
    st.write("Entities and concepts automatically extracted from your documents using SpaCy NLP & NetworkX.")
    
    if st.button("🔄 Refresh Knowledge Graph", key="btn_refresh_kg"):
        st.rerun()

    try:
        graph_res = requests.get(f"{API_BASE}/graph", timeout=5)
        graph_data = graph_res.json()
        nodes = graph_data.get("nodes", [])
        edges = graph_data.get("edges", [])
        
        col1, col2 = st.columns(2)
        col1.metric("Total Extracted Nodes", len(nodes))
        col2.metric("Total Relationship Edges", len(edges))
        
        if nodes:
            st.markdown("#### 🔹 Extracted Entities & Concepts")
            df_nodes = pd.DataFrame(nodes)
            st.dataframe(df_nodes[["id", "label", "category", "type", "degree"]], use_container_width=True)
            
            if edges:
                st.markdown("#### 🔗 Relationships & Co-occurrences")
                df_edges = pd.DataFrame(edges)
                st.dataframe(df_edges[["source", "target", "relation", "weight"]], use_container_width=True)
        else:
            st.info("Knowledge Graph is currently empty. Upload or index documents in the Document Manager to generate nodes!")
    except Exception as e:
        st.error(f"Could not load Knowledge Graph data from backend: {e}")

# ==========================================
# TAB 3: DOCUMENT MANAGER
# ==========================================
with tab_docs:
    st.markdown("### 📁 Personal Knowledge Index")
    st.write("Upload documents (.pdf, .docx, .txt, .md, .csv) to index them into local FAISS vector storage and Knowledge Graph.")
    
    uploaded_file = st.file_uploader(
        "Upload a document to index",
        type=["pdf", "docx", "txt", "md", "csv", "pptx"],
        key="doc_uploader"
    )
    if uploaded_file is not None:
        if st.button("🚀 Index Document Now", type="primary"):
            with st.spinner(f"Indexing {uploaded_file.name}..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    upload_res = requests.post(f"{API_BASE}/documents/upload", files=files, timeout=30)
                    if upload_res.status_code == 200:
                        st.success(f"Successfully indexed '{uploaded_file.name}'!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(f"Failed to upload: {upload_res.text}")
                except Exception as e:
                    st.error(f"Upload error: {e}")
                    
    st.markdown("---")
    st.markdown("#### 📚 Indexed Documents Repository")
    
    col_ref1, col_ref2 = st.columns([4, 1])
    with col_ref2:
        if st.button("🔄 Refresh List", key="btn_refresh_docs"):
            st.rerun()
            
    try:
        docs_res = requests.get(f"{API_BASE}/documents", timeout=5)
        docs_list = docs_res.json()
        if docs_list:
            df_docs = pd.DataFrame(docs_list)
            if "last_modified" in df_docs.columns:
                df_docs["last_modified_formatted"] = pd.to_datetime(df_docs["last_modified"], unit="s").dt.strftime("%Y-%m-%d %H:%M:%S")
            st.dataframe(
                df_docs[["filename", "doc_type", "last_modified_formatted"]],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No documents indexed yet. Upload one above or drop files into data/indexed_folders!")
    except Exception as e:
        st.error(f"Could not load documents from backend: {e}")
