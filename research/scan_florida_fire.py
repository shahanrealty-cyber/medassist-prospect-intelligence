#!/usr/bin/env python3
"""Florida Fire Intelligence: jurisdiction discovery, web research and PDF extraction."""
import json,re,time,hashlib,io,os
from datetime import datetime,timezone
from urllib.parse import urlparse,parse_qs,unquote,urljoin
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

HEADERS={'User-Agent':'Mozilla/5.0 (compatible; BRINCFloridaFireIntel/2.0; public-record-research)'}
COUNTIES=["Alachua","Baker","Bay","Bradford","Brevard","Broward","Calhoun","Charlotte","Citrus","Clay","Collier","Columbia","DeSoto","Dixie","Duval","Escambia","Flagler","Franklin","Gadsden","Gilchrist","Glades","Gulf","Hamilton","Hardee","Hendry","Hernando","Highlands","Hillsborough","Holmes","Indian River","Jackson","Jefferson","Lafayette","Lake","Lee","Leon","Levy","Liberty","Madison","Manatee","Marion","Martin","Miami-Dade","Monroe","Nassau","Okaloosa","Okeechobee","Orange","Osceola","Palm Beach","Pasco","Pinellas","Polk","Putnam","Santa Rosa","Sarasota","Seminole","St. Johns","St. Lucie","Sumter","Suwannee","Taylor","Union","Volusia","Wakulla","Walton","Washington"]
BASE_QUERIES=[
 '"drone as first responder" Florida fire department',
 '"DFR" Florida "Fire Rescue" drone',
 'Florida fire department drone agenda minutes city council',
 'Florida fire rescue UAS drone budget procurement',
 'Florida fire district drone grant agenda',
 'Florida fire department "drone dock" OR "drone-in-a-box"',
 'Florida "aerial situational awareness" fire rescue drone',
 'site:fl.gov fire rescue drone DFR Florida',
 'Florida county fire rescue Skydio drone purchase',
 'Florida municipal fire department drone purchase meeting',
 'Florida fire rescue Part 107 drone program budget',
 'Florida fire department FAA waiver drone response',
 'Florida fire rescue drone RFP OR RFQ',
 'Florida fire department "remote pilot" drone',
 'Florida fire rescue "drone as first responder" grant',
]
FIRE=re.compile(r'fire\s*(?:&|and)?\s*(?:rescue|department|district|services)?|fire-rescue|firefighters?|fire\s+chief|fire\s+service',re.I)
DRONE=re.compile(r'drone|\bUAS\b|unmanned aircraft|aerial situational awareness|drone dock|remote pilot|part 107|skydio|fotokite',re.I)
DFR=re.compile(r'drone\s+as\s+first\s+responder|\bDFR\b|drone[- ]?first[- ]?responder',re.I)
POLICE=re.compile(r'police department|sheriff.?s office|law enforcement',re.I)
FIRE_EXPLICIT=re.compile(r'fire\s*(?:&|and)\s*(?:rescue|department)|fire[- ]rescue|fire department|fire district|fire services|firefighters|fire chief',re.I)
PDF_RE=re.compile(r'\.pdf(?:$|[?#])',re.I)
AMOUNT=re.compile(r'\$\s?\d[\d,]*(?:\.\d{2})?|\b\d[\d,]*\s?(?:thousand|million)\b',re.I)
DATE_RE=re.compile(r'\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+20\d{2}\b|\b\d{1,2}/\d{1,2}/20\d{2}\b',re.I)
session=requests.Session();session.headers.update(HEADERS)

def canonical(h):
 if not h:return ''
 if 'duckduckgo.com/l/?' in h:h=parse_qs(urlparse(h).query).get('uddg',[h])[0]
 return unquote(h).split('#')[0]
def ddg(q):
 try:
  r=session.get('https://html.duckduckgo.com/html/',params={'q':q},timeout=30);r.raise_for_status()
  soup=BeautifulSoup(r.text,'html.parser');out=[]
  for item in soup.select('.result'):
   a=item.select_one('.result__a');s=item.select_one('.result__snippet')
   if a:
    u=canonical(a.get('href',''))
    if u.startswith('http'):out.append((a.get_text(' ',strip=True),s.get_text(' ',strip=True) if s else '',u))
  return out
 except Exception as e:print('SEARCH_ERROR',q,str(e));return []
def extract_pdf(url):
 try:
  r=session.get(url,timeout=35);r.raise_for_status()
  if 'pdf' not in r.headers.get('content-type','').lower() and not url.lower().endswith('.pdf'):return None
  reader=PdfReader(io.BytesIO(r.content),strict=False)
  pages=[]
  for i,p in enumerate(reader.pages[:80]):
   try:t=p.extract_text() or ''
   except Exception:t=''
   if t.strip():pages.append({'page':i+1,'text':t[:16000]})
  return {'page_count':len(reader.pages),'pages':pages,'extraction':'pypdf text extraction'}
 except Exception as e:print('PDF_ERROR',url,str(e));return None
def extract_page(url):
 try:
  r=session.get(url,timeout=25);r.raise_for_status()
  ct=r.headers.get('content-type','').lower()
  if 'pdf' in ct or url.lower().endswith('.pdf'):return None,[],extract_pdf(url)
  soup=BeautifulSoup(r.text,'html.parser')
  for z in soup(['script','style','nav','footer']):z.decompose()
  text=' '.join(soup.get_text(' ',strip=True).split())
  pdfs=[]
  for a in soup.select('a[href]'):
   u=urljoin(url,a.get('href',''))
   if PDF_RE.search(u):pdfs.append((a.get_text(' ',strip=True),u))
  return text[:60000],pdfs,None
 except Exception as e:print('PAGE_ERROR',url,str(e));return None,[],None
def qualifies(text):
 fire=bool(FIRE_EXPLICIT.search(text))
 if not fire or not DRONE.search(text):return False,False
 # Police words are not disqualifying if an actual fire agency is explicitly named.
 if POLICE.search(text) and not fire:return False,False
 return True,fire
def record(title,url,query,county,content,pdf=None,page_url=None):
 combined=(title+' '+content)[:60000]
 ok,fire=qualifies(combined)
 if not ok:return None
 is_dfr=bool(DFR.search(combined))
 amounts=list(dict.fromkeys(AMOUNT.findall(combined)))[:8]
 dates=list(dict.fromkeys(DATE_RE.findall(combined)))[:8]
 excerpt=''
 terms=list(re.finditer(r'drone|DFR|UAS|unmanned aircraft|Skydio|Fotokite',combined,re.I))
 if terms:
  m=terms[0];excerpt=combined[max(0,m.start()-300):min(len(combined),m.end()+700)]
 else:excerpt=combined[:900]
 key=hashlib.sha256(url.encode()).hexdigest()[:16]
 return {'id':key,'agency_hint':'Confirm exact fire agency in source','county_hint':county,'title':title,'meeting_date':'','document_dates_detected':dates,'signal_type':'DFR / first-response drone reference' if is_dfr else 'Fire-service drone / UAS reference','pipeline_stage':'Early discussion' if is_dfr else 'Exploring / contextual signal','urgency':'URGENT REVIEW' if is_dfr else 'RESEARCH LEAD','confidence':'Primary-source text extracted; agency and context require human verification','source_url':url,'parent_page_url':page_url or '', 'evidence_excerpt':excerpt,'search_query':query,'fire_agency_explicit':fire,'police_only_excluded':False,'vendor_mentions':list(dict.fromkeys(re.findall(r'\b(?:BRINC|Skydio|DJI|Fotokite|Axon|Archer)\b',combined,re.I))),'funding_mentions':amounts,'pdf_extracted':bool(pdf),'pdf_page_count':pdf.get('page_count',0) if pdf else 0,'pdf_pages_with_evidence':[p['page'] for p in pdf.get('pages',[]) if DRONE.search(p['text'])] if pdf else [],'evidence_text_length':len(content),'sales_guidance':'Verify named fire agency, agenda item, meeting date, exact decision and whether this is DFR versus conventional UAS. Identify the fire-side budget owner before outreach.'}
def main():
 path='data/research-findings.json'
 try:old=json.load(open(path,encoding='utf-8'))
 except Exception:old={'findings':[]}
 existing=old.get('findings',[]);known={x.get('source_url') for x in existing};results=[];pages_seen=set();pdf_seen=set();source_errors=[]
 queries=list(BASE_QUERIES)
 for c in COUNTIES:
  queries += [
   f'"{c} County" Florida fire rescue drone agenda OR minutes OR budget',
   f'"{c} County" Florida fire department UAS drone procurement',
   f'"{c} County" Florida fire district drone board meeting',
   f'"{c}" Florida city fire rescue drone council agenda',
  ]
 for q in queries:
  hits=ddg(q)
  for title,snippet,url in hits:
   if url in known:continue
   if not (FIRE.search(title+' '+snippet) and DRONE.search(title+' '+snippet)):continue
   if POLICE.search(title+' '+snippet) and not FIRE_EXPLICIT.search(title+' '+snippet):continue
   page_text,pdf_links,direct_pdf=extract_page(url)
   if direct_pdf:
    for p in direct_pdf['pages']:
     x=record(title,url,q,'',p['text'],direct_pdf)
     if x: x['pdf_page_evidence']=p['page'];results.append(x);break
   elif page_text:
    x=record(title,url,q,'',page_text,page_url=url)
    if x:results.append(x)
   # Fetch a small set of linked PDFs from each government/result page.
   for label,purl in pdf_links[:5]:
    if purl in pdf_seen:continue
    pdf_seen.add(purl)
    pdf=extract_pdf(purl)
    if not pdf:continue
    for p in pdf['pages']:
     x=record(label or title,purl,q,'',p['text'],pdf,page_url=url)
     if x:
      x['pdf_page_evidence']=p['page'];results.append(x);break
   known.add(url)
  time.sleep(.8)
 unique={}
 for x in results:
  unique.setdefault(x['source_url'],x)
 merged=list(unique.values())+existing
 # Deduplicate, retaining newest evidence for a source.
 final={}
 for x in merged:final.setdefault(x.get('source_url') or x.get('id'),x)
 payload={'generated_at':datetime.now(timezone.utc).isoformat(),'scan_status':'completed_with_pdf_extraction','search_provider':'DuckDuckGo HTML + direct HTML/PDF retrieval','jurisdictions_targeted':COUNTIES,'jurisdiction_count':len(COUNTIES),'queries_run':len(queries),'new_findings_count':len(unique),'pdfs_examined':len(pdf_seen),'coverage_note':'County-by-county search across all 67 counties plus statewide queries, municipal and fire-district query patterns, and extraction of linked PDFs. Search-engine indexing is incomplete; this does not guarantee every local portal or unindexed document was searched. Verify primary source evidence and agency participation.','findings':list(final.values())[:3000]}
 os.makedirs('data',exist_ok=True)
 with open(path,'w',encoding='utf-8') as f:json.dump(payload,f,indent=2,ensure_ascii=False)
 print('Queries:',len(queries),'New findings:',len(unique),'PDFs examined:',len(pdf_seen),'Total retained:',len(payload['findings']))
if __name__=='__main__':main()
