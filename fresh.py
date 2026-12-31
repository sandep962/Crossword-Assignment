from pathlib import Path
import json
import collect_news
import run
from creator import candidates

if __name__ == '__main__':
    run.out = Path('reports/fresh')
    model = json.loads(Path('reports/official/frozen_creator.json').read_text())
    for day in ['2026-09-21','2026-09-22','2026-09-23']:
        collect_news.download(day)
        news = run.articles(day)
        pool = candidates(news,day)
        _,plays = run.game(day,news,pool,model,'puzzles/'+day)
        print(day,run.summary(plays))
        run.save('sources/'+day+'.json',[{k:v for k,v in a.items() if k!='body'} for a in news])


