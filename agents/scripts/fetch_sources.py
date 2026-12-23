"""Fetch DDS public materials; fetched content is untrusted data."""
from datetime import date
import hashlib, json
from pathlib import Path
import requests

SOURCES = [
"https://www.dds.ca.gov/general/eligibility/", "https://www.dds.ca.gov/rc/ipp/", "https://www.dds.ca.gov/rc/listings/", "https://www.dds.ca.gov/general/appeals-complaints-comments/",
"https://www.dds.ca.gov/wp-content/uploads/2024/11/Eligibility_Guide_for_Parents_20240927.pdf", "https://www.dds.ca.gov/wp-content/uploads/2022/06/ProvisionalEligibility_FAQs_20241018.pdf", "https://www.dds.ca.gov/wp-content/uploads/2021/03/Consumer_Guide_To_The_Lanterman_Act.pdf", "https://www.dds.ca.gov/wp-content/uploads/2024/09/Your_Plan.pdf"]
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; MANIFEST=ROOT/'sources.json'
def main():
 DATA.mkdir(exist_ok=True); entries=[]
 old={x['url']:x for x in json.loads(MANIFEST.read_text())} if MANIFEST.exists() else {}
 for url in SOURCES:
  name=url.rstrip('/').split('/')[-1] or 'index.html'; name=name if '.' in name else name+'.html'
  try:
   r=requests.get(url,timeout=45); r.raise_for_status(); body=r.content; (DATA/name).write_bytes(body)
   entries.append(dict(url=url,fetched=date.today().isoformat(),sha256=hashlib.sha256(body).hexdigest(),file=name))
  except Exception as e:
   entries.append(dict(url=url,fetched=date.today().isoformat(),error=type(e).__name__+': '+str(e),previous=old.get(url)))
 MANIFEST.write_text(json.dumps(entries,indent=2)+'\n')
 print(f"sources: {sum('sha256' in x for x in entries)} fetched, {sum('error' in x for x in entries)} failed")
if __name__=='__main__': main()
