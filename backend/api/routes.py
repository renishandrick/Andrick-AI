import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.core.llm import get_llm
from backend.memory.database import get_db
from backend.memory.models import Conversation, Message, DocumentMeta
from backend.rag.document_processor import DocumentProcessor
from backend.graph.graph_engine import KnowledgeGraphEngine
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

router = APIRouter()

# Singleton processor to avoid reloading embeddings model on every request
doc_processor = DocumentProcessor()

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

@router.get("/status")
def get_status():
    return {"status": "ok", "message": "Andrick AI backend is running."}

@router.post("/chat")
async def chat_endpoint(request: ChatRequest, db: Session = Depends(get_db)):
    try:
        if request.conversation_id:
            conv = db.query(Conversation).filter(Conversation.id == request.conversation_id).first()
            if not conv:
                raise HTTPException(status_code=404, detail="Conversation not found")
        else:
            conv = Conversation(title=request.message[:50])
            db.add(conv)
            db.commit()
            db.refresh(conv)

        user_msg = Message(conversation_id=conv.id, role="user", content=request.message)
        db.add(user_msg)
        db.commit()

        # Fetch history
        history_msgs = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.timestamp.desc()).limit(10).all()
        history_msgs.reverse()
        chat_history = []
        for msg in history_msgs:
            if msg.role == "user" and msg.id != user_msg.id: # Skip the one we just added to avoid duplicate
                chat_history.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                chat_history.append(AIMessage(content=msg.content))

        # Fetch FAISS context
        context = ""
        if doc_processor.vector_store:
            retriever = doc_processor.vector_store.as_retriever(search_kwargs={"k": 3})
            docs = retriever.invoke(request.message)
            context = "\n\n".join([d.page_content for d in docs])

        system_prompt = "You are Andrick AI, a privacy-first personal assistant. Use the following context to answer the question if relevant:\n\n{context}"
        
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{question}")
        ])
        
        llm = get_llm()
        chain = prompt_template | llm
        response = chain.invoke({
            "context": context,
            "history": chat_history,
            "question": request.message
        })

        ai_msg = Message(conversation_id=conv.id, role="assistant", content=response.content)
        db.add(ai_msg)
        db.commit()

        return {"response": response.content, "conversation_id": conv.id}
    except Exception as e:
        return {"response": f"Error from LLM: {str(e)}"}

@router.get("/graph")
def get_graph():
    try:
        kg = KnowledgeGraphEngine()
        return kg.get_graph_data()
    except Exception as e:
        return {"nodes": [], "edges": [], "error": str(e)}

@router.get("/documents")
def get_documents(db: Session = Depends(get_db)):
    docs = db.query(DocumentMeta).all()
    return [
        {
            "id": d.id,
            "filepath": d.filepath,
            "filename": os.path.basename(d.filepath),
            "doc_type": d.doc_type,
            "last_modified": d.last_modified
        }
        for d in docs
    ]

@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    try:
        upload_dir = os.path.join(os.getcwd(), "data", "indexed_folders")
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        doc_processor.process_and_index(file_path)
        return {"status": "success", "filename": file.filename, "filepath": file_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
