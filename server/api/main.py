from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from .schemas import QueryRequest, QueryResponse, DeleteFileRequest, DocumentInfo
import uuid
import os
import shutil
from .db_utils import get_db, engine
from .crud import insert_doc_record, delete_doc_record, get_all_documents, insert_application_logs, get_chat_history
from . import models
from .chroma_utils import index_doc, delete_doc_from_vector_store
from .langchain_utils import get_rag_chain
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware


models.Base.metadata.create_all(bind=engine)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],  # Allow all headers
)

@app.post('/chat', response_model=QueryResponse)
def chat(query_input: QueryRequest, db: Session = Depends(get_db)):
    session_id = query_input.session_id or str(uuid.uuid4())
    chat_history = get_chat_history(db, session_id)

    rag_chain = get_rag_chain(query_input.model.value)
    answer = rag_chain.invoke({
        'input': query_input.question,
        'chat_history': chat_history
    })['answer']

    insert_application_logs(db, session_id, query_input.question, answer, query_input.model.value)
    return QueryResponse(answer=answer, session_id=session_id, model=query_input.model)


@app.post('/upload-doc')
def upload_and_index_doc(file: UploadFile = File(...), db: Session = Depends(get_db)):
    allowed_extensions = ['.pdf', '.docx', '.html']
    file_extenstion = os.path.splitext(file.filename)[1].lower()

    if file_extenstion not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed types are: {', '.join(allowed_extensions)}")
    
    temp_file_path = f"temp_{file.filename}"

    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_id = insert_doc_record(db, file.filename)
        success = index_doc(temp_file_path, file_id)

        if success:
            return {'message': f'File {file.filename} has been uploaded and indexed successfully.', 'file_id': file_id} 
        else:
            delete_doc_record(db, file_id)
            raise HTTPException(status_code=500, detail=f"Failed to index {file.filename}") 
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@app.get('/list-doc', response_model=list[DocumentInfo])
def list_docs(db: Session = Depends(get_db)):
    return get_all_documents(db)



@app.post('/delete-doc')
def delete_doc(request: DeleteFileRequest, db: Session = Depends(get_db)):
    vector_delete_success = delete_doc_from_vector_store(request.file_id)

    if vector_delete_success:
        db_delete_success = delete_doc_record(db, request.file_id)
        if db_delete_success:
            return {"message": f"Successfully deleted document with file_id {request.file_id} from the system."}
        else:
            return {"error": f"Deleted from Chroma but failed to delete document with file_id {request.file_id} from the database."}
    else:
        return {"error": f"Failed to delete document with file_id {request.file_id} from Chroma."}

# @app.delete("/delete-doc/{file_id}")
# def delete_doc(file_id: int, db: Session = Depends(get_db)):
#     vector_delete_success = delete_doc_from_vector_store(file_id)

#     if vector_delete_success:
#         db_delete_success = delete_doc_record(db, file_id)
#         if db_delete_success:
#             return {"message": f"Successfully deleted document with file_id {file_id} from the system."}
#         else:
#             return {"error": f"Deleted from Chroma but failed to delete document with file_id {file_id} from the database."}
#     else:
#         return {"error": f"Failed to delete document with file_id {file_id} from Chroma."}

    
from .schemas import ChatHistoryResponse, ChatMessage

@app.get("/chat-history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history_endpoint(session_id: str, db: Session = Depends(get_db)):
    logs = get_chat_history(db, session_id)

    return ChatHistoryResponse(
        session_id=session_id,
        messages=[ChatMessage(**msg) for msg in logs]
    )
