from pathlib import Path
import re,io
from pypdf import PdfReader
from docx import Document as DocxDocument
def extract_file(name,data):
 ext=Path(name).suffix.lower()
 if ext in {'.txt','.md'}: return data.decode('utf-8','ignore')
 if ext=='.pdf':
  r=PdfReader(io.BytesIO(data)); return '\n\n'.join(f'[Page {i}]\n{p.extract_text() or ""}' for i,p in enumerate(r.pages,1))
 if ext=='.docx':
  d=DocxDocument(io.BytesIO(data)); return '\n'.join(p.text for p in d.paragraphs)
 raise ValueError('Supported files: PDF, DOCX, TXT, MD')
def retrieve(content,name,query,k=6):
 parts=[x.strip() for x in re.split(r'\n\s*\n',content) if x.strip()]; qw=set(re.findall(r'\w+',query.lower())); scored=[]
 for i,p in enumerate(parts,1):
  score=len(qw & set(re.findall(r'\w+',p.lower()))); loc=re.search(r'\[Page\s+(\d+)\]',p); loc=f'Page {loc.group(1)}' if loc else f'Section {i}'; scored.append((score,p,loc))
 return [{'text':p,'source':name,'location':loc} for s,p,loc in sorted(scored,reverse=True)[:k]]
