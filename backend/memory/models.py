from sqlalchemy import Column, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from backend.memory.database import Base
import time
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=generate_uuid)
    title = Column(String, default="New Conversation")
    created_at = Column(Float, default=time.time)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete")

class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    conversation_id = Column(String, ForeignKey("conversations.id"))
    role = Column(String) # 'user' or 'assistant'
    content = Column(String)
    timestamp = Column(Float, default=time.time)

    conversation = relationship("Conversation", back_populates="messages")

class DocumentMeta(Base):
    __tablename__ = "documents"
    id = Column(String, primary_key=True, default=generate_uuid)
    filepath = Column(String, unique=True)
    file_hash = Column(String)
    last_modified = Column(Float)
    doc_type = Column(String)
