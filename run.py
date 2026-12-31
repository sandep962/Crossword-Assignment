import json
import random
import sys
import hashlib
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean
from time import perf_counter
import check_puzzle
from creator import build, candidates, score, group
from referee import play, LIMITS

splits = json.loads(Path('splits.json').read_text())
dev, historical, extended, train, final, submission = splits.values()
out = Path(sys.argv[2] if len(sys.argv)>2 else 'replay')

def save(name,value):
    path = out/name
    path.parent.mkdir(exist_ok=True,parents=True)
    path.with_suffix('.tmp').write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
    path.with_suffix('.tmp').replace(path)

def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()

def articles(day):
    batch = json.loads(Path('.cache',day+'.json').read_text())
    seen, counts, selected = set(),Counter(),[]
    for a in batch['rows']:
        key = a['title'].lower()
        if key in seen or a['fingerprint'] in seen or counts[a['topic']]>=6:
            continue
        if datetime.fromisoformat(a['published_at']).date().isoformat()!=day or a['published_date']!=day:
            raise ValueError(a['id'])
        seen.update([key,a['fingerprint']])
        counts[a['topic']]+=1
        if a['publisher']=='www.koimoi.com':
            a['original_url']=a['url']
            a['url']='https://www.koimoi.com/wp-json/wp/v2/posts/'+a['id'].split(':')[-1]
        selected.append(a)
    if len(selected)<8 or len(counts)!=3:
        raise ValueError((day,counts))
    return selected

def update(model, features, plays):
    for trace in plays:
        reader = trace['persona'][:-4]
        for a in trace['attempts']:
            word = features[a['word']]
            key = group(word,reader)
            hits,n = model.get(key,[0,0])
            model[key] = [hits+int(a['guess']==word['answer']),n+1]

def game(day,news,pool,model,label):
    grid,words,features = build(max(pool,key=lambda layout:score(layout,model)))
    plays = [play(words,news,t) for t in LIMITS]
    puzzle = dict(puzzle_id=label,news_date=day,grid=grid,words=words,plays=plays)
    problems = check_puzzle.check(puzzle)
    if problems:
        raise ValueError(problems)
    save(label+'.json',puzzle)
    return features,plays

def summary(plays):
    scores = [p['words_solved'] for p in plays]
    return dict(scores=scores,target=mean(5<=s<=6 for s in scores),
                distance=mean(max(5-s,s-6,0) for s in scores),
                quits=mean(p['gave_up'] for p in plays),
                early=mean(p['gave_up'] and len(p['attempts'])<8 for p in plays))

def compare(rows):
    report = {}
    for arm in ['baseline','trained']:
        games = [r[arm] for r in rows]
        report[arm] = {k:mean(g[k] for g in games) for k in ['target','distance','quits','early']}
        report[arm]['hits'] = [sum(5<=g['scores'][i]<=6 for g in games) for i in range(3)]
    rng = random.Random(123)
    for metric in ['target','distance']:
        diff = [r['trained'][metric]-r['baseline'][metric] for r in rows]
        samples = sorted(sum(rng.choices(diff,k=len(rows)))/len(rows) for _ in range(5000))
        report[metric+'_difference'] = [mean(diff),samples[125],samples[4874]]
    return report

def main(mode):
    model,log,rows = {},[],[]
    files = ['player.py','referee.py','creator.py','run.py','splits.json','check_puzzle.py']
    frozen = {p:digest(p) for p in files}
    save('versions.json',frozen)
    days = dev if mode=='dev' else train if mode=='train' else train+historical+extended+final
    manifest, identities = {},set()
    for i,day in enumerate(days):
        if any(digest(p)!=h for p,h in frozen.items()):
            raise RuntimeError('Code changed during run')
        news = articles(day)
        for a in news:
            if a['fingerprint'] in identities or a['url'] in identities:
                raise ValueError(a['url'])
            identities.update([a['fingerprint'],a['url']])
        manifest[day] = [{k:v for k,v in a.items() if k!='body'} for a in news]
        start = perf_counter()
        pool = candidates(news,day)
        meta = dict(day=day,candidates=len(pool),seconds=round(perf_counter()-start,3))
        if day in train or mode=='dev' and i<5:
            before = model.copy()
            features,plays = game(day,news,pool,model,'rounds/'+day)
            update(model,features,plays)
            log.append(dict(**meta,before=before,after=model.copy(),**summary(plays),
                            by_persona={p['persona']:p['words_solved'] for p in plays},
                            reason='Add correct and attempted counts by headline, own detail and outside detail. Recompute smoothed probabilities for the next layout.'))
            save('improvement_log.json',log)
            save('frozen_creator.json',model)
        elif day in final:
            _,plays = game(day,news,pool,model,'final-'+str(final.index(day)+1))
            print(day,summary(plays),flush=True)
        else:
            for arm,policy in [('baseline',{}),('trained',model)]:
                _,plays = game(day,news,pool,policy,arm+'/'+day)
                meta[arm] = summary(plays)
            rows.append(meta)
        save('manifest.json',manifest)
    if rows:
        result = dict(overall=compare(rows),days=rows)
        if mode=='all':
            result.update(november=compare(rows[:30]),december=compare(rows[30:]))
        save('evaluation.json',result)
        print(result['overall'])

if __name__=='__main__':
    mode = sys.argv[1] if len(sys.argv)>1 else 'all'
    if mode not in ('dev','train','all'):
        raise SystemExit('Use dev, train or all')
    main(mode)
