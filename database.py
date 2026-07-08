from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

engine = create_engine('sqlite:///translator.db')
Base = declarative_base()

class TranslationHistory(Base):
    __tablename__ = 'history'

    id = Column(Integer, primary_key=True)
    source_text = Column(String)
    translated_text = Column(String)
    source_lang = Column(String)
    target_lang = Column(String)

Base.metadata.create_all(engine)

Session = sessionmaker(bind=engine)
session = Session()