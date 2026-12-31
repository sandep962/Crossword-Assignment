import re
from collections import defaultdict

def tokens(text):
    return re.findall(r'[A-Z0-9]+|___', text.upper())

def plan(slots, reading):
    index = defaultdict(list)
    for text in reading:
        words = tokens(text)
        for i, word in enumerate(words):
            if word.isalpha() and 3 <= len(word) <= 9:
                index[len(word)].append((word, words[max(i-6,0):i][::-1], words[i+1:i+7]))
    choices = {}
    for key, clue, cells in slots:
        query = tokens(clue)
        gap = query.index('___')
        sides = query[:gap][::-1], query[gap+1:]
        ranks = defaultdict(float)
        for word, left, right in index[len(cells)]:
            score = 0
            for expected, actual in zip(sides,(left,right)):
                for a,b in zip(expected,actual):
                    if a != b:
                        break
                    score += 1 + .1*len(a)
            if score:
                ranks[word] = max(ranks[word],score)
        choices[key] = cells, sorted(ranks.items(), key=lambda pair:-pair[1])
    return choices

def choose(choices, confirmed):
    moves = []
    for key,(cells, ranks) in choices.items():
        known = [(i,confirmed[c]) for i,c in enumerate(cells) if c in confirmed]
        matches = [(w,s) for w,s in ranks if all(w[i]==v for i,v in known)]
        word, score = matches[0] if matches else ('',0)
        rival = matches[1][1] if len(matches)>1 else 0
        moves.append((score-.6*rival+.5*len(known) if word else 0,key,word))
    return max(moves)[1:]
