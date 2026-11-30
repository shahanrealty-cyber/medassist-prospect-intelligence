#!/usr/bin/env python3
"""Discover Florida fire-service drone/DFR public-record leads.
Search snippets are leads, not proof. Every result retains its source URL and excerpt.
"""
import json, re, time, hashlib
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs, unquote
import requests
from bs4 import BeautifulSoup

QUERIES = [
 '"drone as first responder" Florida fire department',
 '"DFR" Florida "Fire Rescue" drone',
 'Florida fire department drone agenda OR minutes OR "city council"',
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
FIRE = re.compile(r'fire\s*(?:&|and)?\s*(?:rescue|department|district|services)?|fire-rescue|firefighters?|fire\s+chief|fire\s+service', re.I)
DRONE = re.compile(r'drone|uas|u\.a\.s\.|unmanned aircraft|aerial situational awareness|drone dock|remote pilot|part 107', re.I)
DFR = re.compile(r'drone\s+as\s+first\s+responder|\bDFR\b|drone[- ]?first[- ]?responder', re.I)
POLICE_ONLY = re.compile(r'police department|sheriff.?s office|law enforcement', re.I)
HEADERS = {'User-Agent':'Mozilla/5.0 (compatible; FloridaFireIntelResearch/1.0; +https://github.com/shahanrealty-cyber/medassist-prospect-intelligence)'}

def canonical(href):
    if not href: return ''
    if 'duckduckgo.com/l/?' in href:
        href = parse_qs(urlparse(href).query).get('uddg',[href])[0]
    return unquote(href).split('#')[0]

def search(q):
    url='https://html.duckduckgo.com/html/'
    try:
        r=requests.get(url,params={'q':q},headers=HEADERS,timeout=25)
        r.raise_for_status()
        soup=BeautifulSoup(r.text,'html.parser')
        out=[]
        for item in soup.select('.result'):
            a=item.select_one('.result__a')
            sn=item.select_one('.result__snippet')
            if not a: continue
            link=canonical(a.get('href',''))
            if not link.startswith('http'): continue
            title=a.get_text(' ',strip=True)
            snippet=sn.get_text(' ',strip=True) if sn else ''
            out.append((title,snippet,link))
        return out
    except Exception as e:
        print('Search failed:',q,repr(e))
        return []

def main():
    path='data/research-findings.json'
    try:
        old=json.load(open(path,encoding='utf-8'))
    except Exception: old={'generated_at':None,'findings':[],'scan_status':'not yet run'}
    known={x.get('source_url') for x in old.get('findings',[])}
    found=[]
    for q in QUERIES:
        for title,snippet,url in search(q):
            text=title+' '+snippet+' '+url
            if not FIRE.search(text) or not DRONE.search(text): continue
            # Reject clearly police-only results unless fire participation is explicitly evidenced.
            fire_explicit=bool(re.search(r'fire\s*(?:&|and)\s*(?:rescue|department)|fire[- ]rescue|fire department|fire district|fire services|firefighters|fire chief',text,re.I))
            if POLICE_ONLY.search(text) and not fire_explicit: continue
            is_dfr=bool(DFR.search(text))
            key=hashlib.sha256(url.encode()).hexdigest()[:16]
            if url in known: continue
            found.append({
                'id':key,'agency_hint':'Agency requires verification','county':'',
                'title':title,'meeting_date':'','publication_date':'',
                'signal_type':'DFR mention' if is_dfr else 'Fire-service drone / UAS mention',
                'pipeline_stage':'Early discussion' if is_dfr else 'Exploring / contextual signal',
                'urgency':'URGENT REVIEW' if is_dfr else 'RESEARCH LEAD',
                'confidence':'Search-result lead; primary-source verification required',
                'source_url':url,'evidence_excerpt':snippet or title,
                'search_query':q,'fire_agency_explicit':fire_explicit,
                'police_only_excluded':False,
                'vendor':'','funding_amount':'',
                'sales_guidance':'Open the source, confirm the named fire agency and exact evidence, then identify the fire-side program owner. Do not treat a generic UAS team as an operational DFR deployment.'
            })
            known.add(url)
        time.sleep(1)
    # newest leads first; retain prior research history
    combined=found+old.get('findings',[])
    unique={}
    for x in combined: unique.setdefault(x.get('source_url') or x.get('id'),x)
    result={'generated_at':datetime.now(timezone.utc).isoformat(),'scan_status':'completed','search_provider':'DuckDuckGo HTML search results','coverage_note':'Search-engine discovery across targeted Florida fire-service queries. This is not exhaustive coverage of every municipal portal. Treat snippets as leads and verify primary records before CRM entry or outreach.','new_findings_count':len(found),'findings':list(unique.values())[:500]}
    with open(path,'w',encoding='utf-8') as f: json.dump(result,f,indent=2,ensure_ascii=False)
    print('New leads:',len(found),'Total retained:',len(result['findings']))
if __name__=='__main__': main()
