from sqlalchemy.orm import Session
from . import models
import json

def insert_doc_record(db: Session, filename: str):
    doc = models.DocumentStore(filename=filename)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc.id

def delete_doc_record(db: Session, file_id: int):
    doc = db.query(models.DocumentStore).filter(models.DocumentStore.id == file_id).first()

    if doc: 
        db.delete(doc)
        db.commit()
        return True
    return False

def get_all_documents(db: Session):
    return db.query(models.DocumentStore).order_by(models.DocumentStore.upload_timestamp.desc()).all()

def insert_application_logs(db: Session, session_id: str, user_query: str, response: str, model: str):
    log = models.ApplicationLog(
        session_id=session_id,
        user_query=user_query,
        response=json.dumps(response),
        model=model
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log.id

def get_chat_history(db: Session, session_id: str):
    logs = db.query(models.ApplicationLog).filter(models.ApplicationLog.session_id == session_id).order_by(models.ApplicationLog.created_at).all()
    messages = []
    for row in logs:
        messages.extend([
            {"role": "human", "content": row.user_query},
            {"role": "ai", "content": row.response}
        ])
    return messages

