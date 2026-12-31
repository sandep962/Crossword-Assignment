import json
from pathlib import Path
import subprocess
import sys
from run import digest, final, historical, extended, train, dev, articles, summary
from referee import play, LIMITS

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def verify(root, dates, live):
    manifest = read(root/'manifest.json')
    assert set(manifest)==set(dates)
    assert all(digest(k)==v for k,v in read(root/'versions.json').items())
    assert len(read(root/'improvement_log.json'))==5
    paths = sorted(root.glob('*/*.json'))+sorted(root.glob('final-*.json'))
    assert len(paths)==5+2*(len(dates)-5-len(set(dates)&set(final)))+len(set(dates)&set(final))
    for path in paths:
        puzzle = read(path)
        day = puzzle['news_date']
        sources = {a['url']:a for a in manifest[day]}
        for word in puzzle['words']:
            record = sources[word['source']['url']]
            assert all(record[k]==v for k,v in word['source'].items())
            assert word['topic']==record['topic']
        if live:
            news = articles(day)
            assert [a['fingerprint'] for a in news]==[a['fingerprint'] for a in manifest[day]]
            assert [play(puzzle['words'],news,t) for t in LIMITS]==puzzle['plays']
            for w in puzzle['words']:
                source = next(a for a in news if a['url']==w['source']['url'])
                phrase = w['clue'].strip('… ').replace('___',w['answer']).upper()
                assert any(phrase in ' '.join(source[k].split()).upper() for k in ('title','body')),w
    subprocess.run([sys.executable,'check_puzzle.py',*map(str,paths)],check=True)
    for row in read(root/'evaluation.json')['days']:
        for arm in ['baseline','trained']:
            assert summary(read(root/arm/(row['day']+'.json'))['plays'])==row[arm]

if __name__=='__main__':
    verify(Path('reports/october'),dev,'--live' in sys.argv)
    verify(Path('reports/official'),train+historical+extended+final,'--live' in sys.argv)
    print('Verified archived puzzles and scores.')
