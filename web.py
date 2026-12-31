from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
import argparse
import os
import threading
from datetime import date, datetime, timedelta, timezone
import base64
import io
import zipfile
import json
import webbrowser
import check_puzzle

ROOT = Path(__file__).resolve().parent

def build(source, output):
    submitted = (ROOT/'submission/evidence.json').exists() and source == ROOT/'reports/official'
    folder = ROOT/'submission' if submitted else source
    puzzles = []
    for i in range(1,4):
        name = f'final-{i}.json'
        path = folder/name
        puzzle = json.loads(path.read_text(encoding='utf8'))
        errors = check_puzzle.check(puzzle)
        if errors or puzzle['puzzle_id']!=name[:-5]:
            raise ValueError((name, errors))
        puzzles.append(puzzle)
    bundle = io.BytesIO()
    with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as archive:
        for puzzle in puzzles:
            name = puzzle['puzzle_id']+'.json'
            archive.writestr(name, (folder/name).read_bytes())
    data = dict(puzzles=puzzles, archive=base64.b64encode(bundle.getvalue()).decode('ascii'))
    data['freeze'] = json.loads((ROOT/'freeze.json').read_text())
    if submitted:
        data['evidence'] = json.loads((folder/'evidence.json').read_text())
    for key in ('evaluation','improvement_log'):
        data[key] = json.loads((source/(key+'.json')).read_text(encoding='utf8'))
    if output.name == 'docs':
        calendar = {}
        for stage in ['october','official']:
            for group in ['rounds','trained']:
                for path in sorted((ROOT/'reports'/stage/group).glob('*.json')):
                    entry = json.loads(path.read_text(encoding='utf8'))
                    entry['puzzle_id'] = 'archive-'+entry['news_date']
                    calendar[entry['news_date']] = entry
        for path in sorted((ROOT/'reports/official').glob('final-*.json')):
            entry = json.loads(path.read_text())
            calendar[entry['news_date']] = entry
        if len(calendar)!=91 or max(calendar)!='2026-12-30':
            raise ValueError('Unexpected archive dates')
        data['calendar'] = calendar
    page = (ROOT/'interface.html').read_text(encoding='utf8')
    output.mkdir(exist_ok=True,parents=True)
    html = page.replace('__PRESSGRID_DATA__',json.dumps(data).replace('<',r'\u003c'))
    (output/'index.html').write_text(html,encoding='utf8')
    print((output/'index.html').resolve(),flush=True)

IST = timezone(timedelta(hours=5, minutes=30))
generation_lock = threading.Lock()


def generate(day, source):
    import run
    try:
        selected = date.fromisoformat(day)
    except ValueError:
        raise ValueError("Choose a valid calendar date.") from None
    if '2026-12-31' <= day <= '2027-01-02':
        raise ValueError('Reserved for the January 3 evaluation. Choose a different date.')
    if selected.isoformat() != day or selected > datetime.now(IST).date():
        raise ValueError("Choose today or an earlier date in India.")
    cache = ROOT/'.cache'/(day+'.json')
    cached = cache.exists()
    if not cached:
        import collect_news
        cache.parent.mkdir(exist_ok=True)
        collect_news.download(day)
    try:
        news = run.articles(day)
    except (ValueError, KeyError, TypeError):
        if not cached:
            cache.unlink(missing_ok=True)
        raise ValueError("Insufficient verified news across all three subjects. Try again later or choose another date.") from None
    model = json.loads((source/'frozen_creator.json').read_text(encoding='utf8'))
    try:
        pool = run.candidates(news,day)
    except (ValueError,IndexError):
        raise ValueError("No connected eight-word grid could be made from this date's news.") from None
    run.out = ROOT/'replay'/'explore'
    label = 'explore-'+day
    run.game(day,news,pool,model,label)
    puzzle = json.loads((run.out/(label+'.json')).read_text(encoding='utf8'))
    return dict(puzzle=puzzle,articles=len(news),layouts=len(pool),cached=cached)


class Handler(SimpleHTTPRequestHandler):
    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != '/generate':
            return self.send_error(404)
        port = self.server.server_port
        if (self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}')
                or self.headers.get('X-Pressgrid') != 'generate'):
            return self.reply(403,dict(error='Open the local Pressgrid address.'))
        if not generation_lock.acquire(blocking=False):
            return self.reply(409,dict(error='Another puzzle is being generated. Retry shortly.'))
        try:
            length = int(self.headers.get('Content-Length','0'))
            if length != 10:
                raise ValueError('Choose a date in YYYY-MM-DD format.')
            day = self.rfile.read(length).decode('ascii')
            result = generate(day,self.server.source)
        except ValueError as exc:
            return self.reply(422,dict(error=str(exc)))
        except ImportError:
            return self.reply(503,dict(error='Install the news dependencies with python -m pip install -r requirements.txt'))
        except Exception as exc:
            self.log_error('Generation failed: %r',exc)
            return self.reply(500,dict(error='Generation failed. Check the local terminal and retry.'))
        finally:
            generation_lock.release()
        self.reply(200,result)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=ROOT/'reports/official')
    parser.add_argument('--pages',action='store_true')
    parser.add_argument('--build',action='store_true')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--date', help='Generate one YYYY-MM-DD puzzle and exit')
    parser.add_argument('--no-browser',action='store_true')
    args = parser.parse_args()
    parser_source = args.source.resolve()
    os.chdir(ROOT)
    args.source = parser_source
    site = ROOT/('docs' if args.pages else 'site')
    if args.date:
        try:
            result = generate(args.date,args.source)
        except ValueError as exc:
            parser.error(str(exc))
        print('Scores:', [t['words_solved'] for t in result['puzzle']['plays']])
        print(ROOT/'replay'/'explore'/('explore-'+args.date+'.json'))
        raise SystemExit
    build(args.source,site)
    if not args.build and not args.pages:
        with ThreadingHTTPServer(('127.0.0.1',args.port),partial(Handler,directory=str(site))) as server:
            server.source = args.source
            address = f'http://127.0.0.1:{server.server_port}/'
            print(address,'Stop with Ctrl+C',flush=True)
            if not args.no_browser:
                webbrowser.open(address)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
