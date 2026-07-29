import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredMarkdownLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from backend.core.config import settings

class DocumentProcessor:
    def __init__(self):
        # We use BAAI bge-small as it fits well within the 4GB VRAM constraint
        self.embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)
        self.vector_store_path = settings.VECTOR_STORE_PATH
        
        # Initialize or load vector store
        if os.path.exists(self.vector_store_path) and os.path.exists(os.path.join(self.vector_store_path, "index.faiss")):
            self.vector_store = FAISS.load_local(self.vector_store_path, self.embeddings, allow_dangerous_deserialization=True)
        else:
            self.vector_store = None
            
    def load_document(self, file_path: str) -> List[Document]:
        from langchain_community.document_loaders import PyPDFLoader, TextLoader, CSVLoader
        ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if ext == '.pdf':
                loader = PyPDFLoader(file_path)
                return loader.load()
            elif ext == '.csv':
                loader = CSVLoader(file_path)
                return loader.load()
            elif ext == '.docx':
                from docx import Document as DocxDocument
                doc = DocxDocument(file_path)
                text = "\n".join([para.text for para in doc.paragraphs])
                return [Document(page_content=text, metadata={"source": file_path})]
            elif ext == '.pptx':
                from pptx import Presentation
                prs = Presentation(file_path)
                text = ""
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if hasattr(shape, "text"):
                            text += shape.text + "\n"
                return [Document(page_content=text, metadata={"source": file_path})]
            else:
                # TextLoader handles md, txt, py, js, java, etc.
                loader = TextLoader(file_path, encoding='utf-8', autodetect_encoding=True)
                return loader.load()
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return []
        
    def process_and_index(self, file_path: str):
        docs = self.load_document(file_path)
        # Using smaller chunk sizes for lower VRAM context windows
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = text_splitter.split_documents(docs)
        
        if self.vector_store is None:
            self.vector_store = FAISS.from_documents(chunks, self.embeddings)
        else:
            self.vector_store.add_documents(chunks)
            
        # Save locally
        os.makedirs(self.vector_store_path, exist_ok=True)
        self.vector_store.save_local(self.vector_store_path)
        
        # Extract entities and update Knowledge Graph
        try:
            from backend.graph.graph_engine import KnowledgeGraphEngine
            kg_engine = KnowledgeGraphEngine()
            chunk_texts = [c.page_content for c in chunks]
            kg_engine.extract_and_add(file_path, chunk_texts)
        except Exception as e:
            print(f"[DocumentProcessor] Warning during KG extraction: {e}")
        
        # Record in SQLite DocumentMeta
        try:
            import time
            import hashlib
            from backend.memory.database import SessionLocal
            from backend.memory.models import DocumentMeta
            
            ext = os.path.splitext(file_path)[1].lower()
            hasher = hashlib.md5()
            with open(file_path, 'rb') as f:
                hasher.update(f.read())
            file_hash = hasher.hexdigest()
            
            with SessionLocal() as db:
                doc_meta = db.query(DocumentMeta).filter(DocumentMeta.filepath == file_path).first()
                if doc_meta:
                    doc_meta.file_hash = file_hash
                    doc_meta.last_modified = time.time()
                else:
                    new_doc = DocumentMeta(
                        filepath=file_path,
                        file_hash=file_hash,
                        last_modified=time.time(),
                        doc_type=ext
                    )
                    db.add(new_doc)
                db.commit()
        except Exception as e:
            print(f"[DocumentProcessor] Warning recording DocumentMeta: {e}")
        
        return len(chunks)
