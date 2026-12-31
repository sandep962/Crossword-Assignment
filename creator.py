import random
import re
from collections import Counter, defaultdict
from referee import LIMITS

BOARD = {11*r+c for r in range(1,10) for c in range(1,10)}
STOP = set("""
RANK CROSS EPISODE NOTED ANNOUNCED PLANS CHART TOPS CLASH NOTE MILLION SOURCE UPDATED STARS BREAKS TRAILER BIGGER
ABOUT ABOVE ACCORDING ACROSS ACTION ACTOR ACTORS ACTRESS ADDED ADVANCE AFFAIRS AFTER AGAIN
AGAINST AHEAD AIMS ALL ALMOST ALONE ALONG ALSO AMID AMONG AND ANNOUNCES ANOTHER APART ARE
AROUND BACK BAGS BEATS BECAUSE BECOMES BEEN BEFORE BEHIND BEING BEST BETWEEN BIG BIGGEST
BILLION BOOKING BOTH BOX BRINGS BUT CALLS CAN CAPITAL CAPTAIN CHAIRMAN CHAMPIONSHIP CHECK
CHIEF CITY CLAIMS COLLECTION COLLECTIONS COMING COULD COUNTRY CREDIT CRORE CROSSES DAILY
DATE DAY DAYS DEBUT DECEMBER DEPARTMENT DETAIL DETAILS DID DIRECTOR DOES DOWN DURING EACH
EARLIER EARNINGS END ENDING ENOUGH ENTERS EVEN EVERY EVERYONE EXPECTED EXPLAINED EXTERNAL
FIFTH FILM FILMS FINAL FIRST FOLLOW FOR FOREIGN FORMER FOURTH FRIDAY FROM FULL FURTHER GAMES
GENERAL GET GETS GETTING GIVES GLOBAL GOES GOVERNMENT GOVT GROSS GROSSING HAD HALF HAS HAVE
HELD HER HERE HERSELF HIGH HIGHEST HIM HIMSELF HIS HIT HITS HOME HOSTS HOUSE HOW HOWEVER
INCLUDING INDIA INDIAN INDUSTRY INTERNATIONAL INTO ITS JOINING JOINS JUST KEEP KNOW KOIMOI
LAKH LAST LATEST LAUNCHES LEAD LEADS LIKE LIVE LOOK LOOKING LOSES LOWER MADE MAJOR MAKE
MAKES MAKING MANY MARK MARKET MARKS MATCH MAY MEANWHILE MEDIA MEETING MEETS MEMBER MEN MIGHT
MILLION MINISTER MINISTRY MONDAY MONTH MONTHS MORE MORNING MOST MOVIE MUCH MUSIC MUST
NATIONAL NEARLY NEED NET NEW NEWS NEXT NIGHT NOT NOVEMBER NOW NUMBER OCTOBER OFFICE OFFICIAL
OLD ONE ONGOING ONLY OPENING OTHER OUR OUT OVER PART PAST PER PHOTO POINTS PRESIDENT PRICE
PRIME PROJECT PUBLIC RANKS READ RECENT RECENTLY RECORD REGION RELEASE RELEASED REPORT RETURN
RETURNS REVEALS REVIEW RISE ROLE SAID SATURDAY SAYING SAYS SEASON SECOND SECRETARY SEE
SERIES SET SETS SEVERAL SHARE SHE SHOW SHRI SINCE SINGER SOCIAL SOME SOON SPEAKING SPORTS
STAR START STARTS STATE STATED STILL STORY STRONG SUCH SUNDAY SURPASS SURPASSES TAKE TAKES
TEAM TELLS THAN THAT THE THEIR THEM THERE THESE THEY THIRD THIS THOSE THREE THROUGH THURSDAY
TICKETS TIME TIMES TITLE TODAY TOMORROW TOOK TOP TOTAL TUESDAY TWO UNDER UNION UPDATE
VERDICT VERY VICE VISIT WAS WATCH WEDNESDAY WEEK WEEKEND WERE WHAT WHEN WHERE WHETHER WHICH
WHILE WHO WHY WILL WIN WINS WITH WITHIN WOMEN WORLD WORLDWIDE WOULD YEAR YEARS YESTERDAY YET
YOU YOUR
""".split())

def extract(news):
    headlines = set(re.findall('[A-Z]+',' '.join(a['title'] for a in news).upper()))
    repeated = Counter()
    for article in news:
        tokens = article['body'].lower().split()
        repeated.update({tuple(tokens[i:i+5]) for i in range(len(tokens)-4)})
    for a in news:
        source = {k:a[k] for k in ('title','url','published_date')}
        for field in ('title','body'):
            seen = set()
            for sentence in re.split(r'(?<=[.!?])\s+',a[field])[:16]:
                if re.search('photo credit|follow us|must read|also read|https|stay tuned|koimoi|instagram',sentence,re.I):
                    continue
                if re.search(r'million|crore|lakh|note:|click|photo|credit|report card|box office|predictions|[<>@#]',sentence,re.I):
                    continue
                parts = sentence.split()
                for i,raw in enumerate(parts):
                    token = raw.strip('.,:;!?()“”‘’"')
                    answer = token.upper()
                    if not re.fullmatch('[A-Z][a-z]{2,8}',token) or answer in STOP or answer in seen:
                        continue
                    if field=='body' and (answer in headlines or i==0):
                        continue
                    if field=='title' and not re.search(r'\b'+token+r'\b',a['body']):
                        continue
                    if len(token)<4:
                        continue
                    starts = [0]+[j+1 for j in range(i) if parts[j].endswith((',',':',';'))]
                    ends = [j+1 for j in range(i,len(parts)) if parts[j].endswith((',',':',';'))]+[len(parts)]
                    spans = [(l,r) for l in starts for r in ends if 6<=r-l<=16]
                    if spans:
                        start,end = min(spans,key=lambda x:(x[0]!=0,x[1]!=len(parts),x[1]-x[0]))
                    else:
                        start = max(0,min(i-5,len(parts)-12))
                        end = min(len(parts),start+12)
                    fragment = parts[start:end]
                    if len(fragment)<6 or (field=='body' and i==end-1):
                        continue
                    if field=='body':
                        tokens = [part.lower() for part in fragment]
                        if 'trending' in tokens or any(repeated[tuple(tokens[j:j+5])]>1 for j in range(len(tokens)-4)):
                            continue
                    fragment[i-start] = raw.replace(token,'___')
                    clue = ('… ' if not spans and start else '')+' '.join(fragment).rstrip(',:;')+(' …' if not spans and end<len(parts) else '')
                    if clue.count('…')>1 or re.search(r'[“”]',clue):
                        continue
                    if re.search(r'http|photo|credit:|@|click here|www\.|#|follow us|pic:|disclaimer',clue,re.I):
                        continue
                    if answer in re.sub('[^A-Z]','',clue.upper()) or len(clue)>108:
                        continue
                    seen.add(answer)
                    yield dict(answer=answer,clue=clue,topic=a['topic'],source=source,kind=field)

def candidates(news,day,count=220):
    rng = random.Random(day)
    bank = list(extract(news))


    index = defaultdict(lambda: defaultdict(list))
    for w in bank:
        category = 'title' if w['kind']=='title' else w['topic']
        for i,ch in enumerate(w['answer']):
            index[ch][category].append((w,i))
    buckets = {}
    for ch,groups in index.items():
        details = [items for key,items in groups.items() if key!='title']
        titles = groups.get('title')
        if titles:
            details.extend([titles]*max(1,len(details)))
        buckets[ch] = details
    pool = []
    for _ in range(count*10):
        if len(pool)>=count:
            break
        grid, placed, used, stories = {},[],set(),set()
        word = rng.choice(bank)
        pos,step = 45+rng.randrange(10-len(word['answer'])),1
        while True:
            placed.append((pos,step,word))
            used.add(word['answer'].rstrip('S'))
            stories.add(word['source']['url'])
            for i,ch in enumerate(word['answer']):
                cell = pos+i*step
                grid[cell] = (ch,0 if cell in grid else 12-step)
            if len(placed)==8:
                if len({w['topic'] for _,_,w in placed})==3:
                    pool.append((placed,grid))
                break
            anchors = [(c,ch,d) for c,(ch,d) in grid.items() if d]
            for trial in range(160):
                cell,ch,step = rng.choice(anchors)
                word,i = rng.choice(rng.choice(buckets[ch]))
                answer = word['answer']
                if answer.rstrip('S') in used or word['source']['url'] in stories:
                    continue
                pos = cell-i*step
                if pos-step in grid or pos+len(answer)*step in grid:
                    continue
                side = 12-step
                for j,letter in enumerate(answer):
                    at = pos+j*step
                    if at not in BOARD or (grid[at]!=(letter,step) if at in grid else
                                           at-side in grid or at+side in grid):
                        break
                else:
                    if any(answer in re.findall('[A-Z]+',v['clue'].upper()) or
                           v['answer'] in re.findall('[A-Z]+',word['clue'].upper()) for _,_,v in placed):
                        continue
                    break
            else:
                break
    if not pool:
        raise ValueError(day)
    return pool

def group(w,reader):
    return 'headline' if w['kind']=='title' else ('own' if w['topic']==reader else 'outside')

def score(layout,model):
    placed,grid = layout
    words = [w for _,_,w in placed]
    chances = []
    for reader in LIMITS:
        dist = [1.]
        for w in words:
            hits,total = model.get(group(w,reader),(0,0))
            p = (hits+1)/(total+2)
            dist = [x*(1-p)+y*p for x,y in zip(dist+[0],[0]+dist)]
        chances.append(sum(dist[5:7]))
    balance = min(Counter(w['topic'] for w in words).values())

    joint = chances[0]*chances[1]*chances[2]
    fragments = sum(w['clue'].count('…') for w in words)
    return 4*joint + min(chances) + .035*balance + .001*len(grid) - .055*fragments

def build(layout):
    placed,grid = layout
    rows = [''.join(grid.get(r*11+c,'#')[0] for c in range(1,10)) for r in range(1,10)]
    starts = sorted({p for p,_,_ in placed})
    words, features = [],{}
    for pos,d,w in sorted(placed):
        key = str(starts.index(pos)+1)+('A' if d==1 else 'D')
        features[key] = w
        words.append(dict(id=key,row=pos//11,col=pos%11,direction='across' if d==1 else 'down',
                          **{k:v for k,v in w.items() if k!='kind'}))
    return rows,words,features
