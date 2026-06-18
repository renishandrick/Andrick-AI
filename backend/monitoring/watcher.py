import os
import time
import hashlib
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from backend.memory.database import SessionLocal
from backend.memory.models import DocumentMeta
from backend.rag.document_processor import DocumentProcessor

def get_file_hash(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            buf = f.read()
            hasher.update(buf)
        return hasher.hexdigest()
    except:
        return None

class AndrickFileHandler(FileSystemEventHandler):
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        
    def process(self, event):
        if event.is_directory:
            return
            
        filepath = event.src_path
        ext = os.path.splitext(filepath)[1].lower()
        if ext not in ['.txt', '.md', '.markdown', '.pdf', '.docx', '.csv', '.xlsx', '.py', '.js']:
            return
            
        file_hash = get_file_hash(filepath)
        if not file_hash:
            return
            
        with SessionLocal() as db:
            doc_meta = db.query(DocumentMeta).filter(DocumentMeta.filepath == filepath).first()
            if doc_meta and doc_meta.file_hash == file_hash:
                # File hasn't changed
                return
                
            print(f"Indexing new/modified file: {filepath}")
            try:
                # Index in FAISS
                self.doc_processor.process_and_index(filepath)
                
                # Update SQLite tracker
                if doc_meta:
                    doc_meta.file_hash = file_hash
                    doc_meta.last_modified = time.time()
                else:
                    new_doc = DocumentMeta(
                        filepath=filepath,
                        file_hash=file_hash,
                        last_modified=time.time(),
                        doc_type=ext
                    )
                    db.add(new_doc)
                db.commit()
            except Exception as e:
                print(f"Failed to index {filepath}: {e}")

    def on_modified(self, event):
        self.process(event)

    def on_created(self, event):
        self.process(event)

def start_watcher(watch_dir: str):
    os.makedirs(watch_dir, exist_ok=True)
    event_handler = AndrickFileHandler()
    observer = Observer()
    observer.schedule(event_handler, watch_dir, recursive=True)
    observer.start()
    print(f"Started monitoring directory: {watch_dir}")
    return observer
