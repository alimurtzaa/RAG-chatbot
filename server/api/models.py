from api.db_utils import Base
from sqlalchemy import Column, Integer, String, TIMESTAMP, func

class DocumentStore(Base):
    __tablename__ = "documentstore"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=True)
    upload_timestamp = Column(TIMESTAMP(timezone=True), server_default=func.now())

class ApplicationLog(Base):
    __tablename__ = "application_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_query = Column(String, nullable=False)
    response = Column(String, nullable=False)
    model = Column(String, nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())


