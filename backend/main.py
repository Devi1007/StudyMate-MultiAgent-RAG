import json, os, requests
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI,UploadFile,File,HTTPException
from pydantic import BaseModel
from .models import init_db,SessionLocal,Document,Run
from .rag import extract_file
from .workflow import run_workflow
app=FastAPI(title='StudyMate Multi-Agent RAG API');init_db()
class Gen(BaseModel): topic:str;question_count:int=5;document_id:int
class Approval(BaseModel): approved:bool;note:str='';teacher_email:str=''
@app.get('/')
def root():return {'message':'StudyMate API is running'}
@app.get('/health')
def health():return {'status':'ok'}
@app.post('/api/documents/upload')
async def upload(file:UploadFile=File(...)):
 try:c=extract_file(file.filename or 'doc.txt',await file.read())
 except Exception as e:raise HTTPException(400,str(e))
 db=SessionLocal();d=Document(filename=file.filename or 'doc.txt',content=c);db.add(d);db.commit();db.refresh(d);db.close();return {'document_id':d.id,'filename':d.filename}
@app.post('/api/generate')
def generate(x:Gen):
 db=SessionLocal();d=db.get(Document,x.document_id)
 if not d:db.close();raise HTTPException(404,'Document not found')
 result=run_workflow(x.topic,d.content,d.filename,max(1,min(x.question_count,20)));r=Run(topic=x.topic,status='pending_approval',result_json=json.dumps(result));db.add(r);db.commit();db.refresh(r);db.close();return {'run_id':r.id,'status':r.status,'result':result}
@app.get('/api/runs/{rid}')
def get_run(rid:int):
 db=SessionLocal();r=db.get(Run,rid);db.close()
 if not r:raise HTTPException(404,'Run not found')
 return {'run_id':r.id,'topic':r.topic,'status':r.status,'result':json.loads(r.result_json),'approval_note':r.approval_note}
@app.post('/api/runs/{rid}/approval')
def approval(rid:int,x:Approval):
 db=SessionLocal();r=db.get(Run,rid)
 if not r:db.close();raise HTTPException(404,'Run not found')
 r.status='approved' if x.approved else 'rejected';r.approval_note=x.note
 db.commit()
 notification={'status':'not_requested'}
 if x.approved:
  hook=os.getenv('N8N_APPROVAL_WEBHOOK_URL','').strip()
  if hook and x.teacher_email.strip():
   try:
    payload={'run_id':r.id,'topic':r.topic,'status':r.status,'teacher_note':x.note,'teacher_email':x.teacher_email,'result':json.loads(r.result_json)}
    resp=requests.post(hook,json=payload,timeout=20);resp.raise_for_status()
    notification={'status':'triggered','http_status':resp.status_code}
   except Exception as exc: notification={'status':'failed','error':str(exc)}
  else: notification={'status':'not_configured','message':'Set N8N_APPROVAL_WEBHOOK_URL and enter a teacher/test inbox email to trigger the n8n email workflow.'}
 status=r.status
 db.close()
 return {'run_id':rid,'status':status,'notification':notification}
