import argparse
import hashlib
import json
import time
from datetime import date, datetime, time as clock, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup

IST = ZoneInfo("Asia/Kolkata")
SOURCES = {
    "newsonair.gov.in": {"base": "https://www.newsonair.gov.in", "sports": [11], "current_affairs": [41706, 33, 39]},
    "siasat.com": {"base": "https://www.siasat.com", "sports": [16], "entertainment": [9, 37, 36, 740458, 360267], "current_affairs": [14, 2, 45, 18]},
    "www.koimoi.com": {"base": "https://www.koimoi.com", "entertainment": []},
}
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "PressgridStudentProject/1.0 (dated article retrieval; contact: local research)"

def plain(html):
    return " ".join(BeautifulSoup(html or "", "html.parser").stripped_strings)

def fetch_day(day, publisher, config, topic, categories):
    start = datetime.combine(day, clock.min, IST).astimezone(ZoneInfo("UTC")).isoformat()
    end = datetime.combine(day + timedelta(days=1), clock.min, IST).astimezone(ZoneInfo("UTC")).isoformat()
    params = {"after": start, "before": end, "per_page": 16, "_fields": "id,title,date_gmt,content,link,categories"}
    if categories:
        params["categories"] = ",".join(map(str, categories))
    try:
        response = SESSION.get(config["base"] + "/wp-json/wp/v2/posts", params=params, timeout=18)
        response.raise_for_status()
        items = response.json()
    except (requests.RequestException, ValueError) as exc:
        return [], {"publisher": publisher, "topic": topic, "error": str(exc)}
    records = []
    for item in items:
        try:
            published = datetime.fromisoformat(item["date_gmt"] + "+00:00").astimezone(IST)
            title = plain(item["title"]["rendered"])
            body = plain(item["content"]["rendered"])
            if published.date() != day or len(body) < 120 or not title or len(title) > 180:
                continue
            records.append({"id": f"{publisher}:{item['id']}", "title": title, "url": item["link"], "publisher": publisher, "published_at": published.isoformat(), "published_date": day.isoformat(), "topic": topic, "body": body, "fingerprint": hashlib.sha256((title + body).encode()).hexdigest()})
        except (KeyError, TypeError, ValueError):
            continue
    return records, None


def download(day):
    cache = Path('.cache', day+'.json')
    if cache.exists():
        return
    rows, errors = [], []
    for topic, publisher in [('sports','newsonair.gov.in'), ('entertainment','www.koimoi.com'), ('current_affairs','newsonair.gov.in')]:
        for site in [publisher,'siasat.com']:
            config = SOURCES[site]
            batch, error = fetch_day(date.fromisoformat(day),site,config,topic,config[topic])
            time.sleep(.55)
            if error:
                errors.append(error)
            rows.extend(batch)
            if sum(r['topic']==topic for r in rows)>=5:
                break
    if not any(r['topic']=='sports' for r in rows):
        batch,error = fetch_day(date.fromisoformat(day),'www.sports247.ng',{'base':'https://www.sports247.ng'},'sports',[])
        if error:
            errors.append(error)
        rows.extend(batch)
    cache.write_text(json.dumps(dict(rows=rows, errors=errors, retrieved=datetime.now(IST).isoformat())))
    print(day,len(rows),flush=True)

if __name__=='__main__':
    Path('.cache').mkdir(exist_ok=True)
    days=sum(json.loads(Path('splits.json').read_text()).values(),[])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download,days))
