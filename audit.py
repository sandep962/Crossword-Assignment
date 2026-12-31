import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from run import articles, splits

def audit():
    topics, sources, dates = Counter(),Counter(),{}
    errors, duplicates, total = [],0,0
    urls, fingerprints = set(),set()
    for day in sum(splits.values(),[]):
        batch = json.loads(Path('.cache',day+'.json').read_text())
        rows = articles(day)
        counts = Counter(a['topic'] for a in rows)
        dates[day] = dict(topics=counts,retrieved=batch['retrieved'],available=len(batch['rows']))
        errors.extend(dict(day=day,**e) for e in batch['errors'])
        duplicates += len(batch['rows'])-len({a['fingerprint'] for a in batch['rows']})
        for a in rows:
            published = datetime.fromisoformat(a['published_at'])
            assert published.astimezone(timezone(timedelta(hours=5,minutes=30))).date().isoformat()==day
            assert len(a['body'])>=120 and a['url'].startswith('https://')
            assert a['url'] not in urls and a['fingerprint'] not in fingerprints
            urls.add(a['url'])
            fingerprints.add(a['fingerprint'])
            topics[a['topic']]+=1
            sources[a['publisher']]+=1
            total+=1
    report = dict(days=len(dates),selected=total,topics=topics,sources=sources,duplicates=duplicates,
                  failed_requests=len(errors),errors=errors,dates=dates)
    Path('data').mkdir(exist_ok=True)
    Path('data/collection_report.json').write_text(json.dumps(report,indent=2))
    print(total,topics,sources,len(errors))

if __name__=='__main__':
    audit()
