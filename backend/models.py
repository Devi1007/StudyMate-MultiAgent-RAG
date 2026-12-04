from sqlalchemy import create_engine,String,Integer,Text
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker
engine=create_engine('sqlite:///./studymate.db',connect_args={'check_same_thread':False})
SessionLocal=sessionmaker(bind=engine)
class Base(DeclarativeBase): pass
class Document(Base):
 __tablename__='documents'; id:Mapped[int]=mapped_column(primary_key=True); filename:Mapped[str]=mapped_column(String(255)); content:Mapped[str]=mapped_column(Text)
class Run(Base):
 __tablename__='runs'; id:Mapped[int]=mapped_column(primary_key=True); topic:Mapped[str]=mapped_column(String(255)); status:Mapped[str]=mapped_column(String(50)); result_json:Mapped[str]=mapped_column(Text); approval_note:Mapped[str|None]=mapped_column(Text,nullable=True)
def init_db(): Base.metadata.create_all(engine)
