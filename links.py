import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from time import sleep

import requests
from collect_news import plain, IST

def link(a):
    if a['publisher']=='www.koimoi.com':
        return 'https://www.koimoi.com/wp-json/wp/v2/posts/'+a['id'].split(':')[-1]
    return a['url']

def probe(pair):
    a,clue = pair
    url = link(a)
    result = dict(original=a['url'],url=url,day=a['published_date'],title=a['title'])
    for attempt in range(3):
        try:
            r = requests.get(url,timeout=18)
            result['status'] = r.status_code
            r.raise_for_status()
            if url!=a['url']:
                post = r.json()
                stamp = datetime.fromisoformat(post['date_gmt']+'+00:00').astimezone(IST)
                assert stamp.date().isoformat()==a['published_date']
                assert plain(post['title']['rendered'])==a['title']
                assert post['link']==a['url']
                text = a['title']+' '+plain(post['content']['rendered'])
            else:
                text = plain(r.content)
            result['evidence'] = ' '.join(clue.upper().split()) in ' '.join(text.upper().split())
            result.pop('error',None)
            return result
        except (requests.RequestException,ValueError,AssertionError) as exc:
            result['error'] = str(exc) or 'metadata mismatch'
            sleep(1+attempt)
    return result

def check(root):
    pairs = []
    for path in sorted(root.glob('final-*.json')):
        puzzle = json.loads(path.read_text())
        rows = json.loads(Path('.cache',puzzle['news_date']+'.json').read_text())['rows']
        for w in puzzle['words']:
            a = next(a for a in rows if w['source']['url'] in (a['url'],link(a)))
            pairs.append((a,w['clue'].strip('… ').replace('___',w['answer'])))
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(probe,pairs))
    dest = 'links'
    Path('reports',dest+'.json').write_text(json.dumps(results,indent=2))
    print(len(results),[(r['url'],r.get('status'),r.get('error')) for r in results if not r.get('evidence')])

if __name__=='__main__':
    check(Path('reports/official'))
