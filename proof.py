import hashlib
import json
from pathlib import Path
import check_puzzle

def read(path):
    return Path(path).read_bytes()

def digest(path):
    return hashlib.sha256(read(path)).hexdigest()

def verify():
    plan = json.loads(read('freeze.json'))
    for name, expected in plan['files'].items():
        if digest(name) != expected:
            raise ValueError(name)
    print('Frozen code, settings and learned counts match.')
    folder = Path('submission')
    if not folder.exists():
        print('Final run pending.')
        return
    evidence = json.loads(read(folder/'evidence.json'))
    if len(evidence)!=3:
        raise ValueError('Expected three dated records')
    for i,day in enumerate(plan['dates']):
        record = evidence[i]
        path = folder/f'final-{i+1}.json'
        puzzle = json.loads(read(path))
        if digest(path)!=record['sha256'] or record['day']!=day or puzzle['news_date']!=day:
            raise ValueError(day)
        errors = check_puzzle.check(puzzle)
        if errors or puzzle['puzzle_id']!=path.stem:
            raise ValueError((path,errors))
        sources = {a['url']:a for a in record['sources']}
        for word in puzzle['words']:
            article = sources[word['source']['url']]
            if any(article[k]!=v for k,v in word['source'].items()) or article['topic']!=word['topic']:
                raise ValueError(word['id'])
        scores = {play['persona']:play['words_solved'] for play in puzzle['plays']}
        if scores!=record['scores']:
            raise ValueError(scores)
        print(day,scores)

if __name__=='__main__':
    verify()
