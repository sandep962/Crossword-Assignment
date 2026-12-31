import player

LIMITS = dict(sports=3, entertainment=4, current_affairs=6)

def reading(news, topic):
    return [a[field] for a in news for field in ('title','body')
            if field=='title' or a['topic']==topic]

def play(words,news,topic):
    answers = {w['id']:w['answer'] for w in words}
    slots = []
    for w in words:
        step = 1 if w['direction']=='across' else 11
        cells = [w['row']*11+w['col']+step*i for i in range(len(w['answer']))]
        slots.append((w['id'],w['clue'],cells))
    choices = player.plan(slots,reading(news,topic))
    attempts, confirmed = [], {}
    misses = solved = 0
    while choices and misses < LIMITS[topic]:
        key, guess = player.choose(choices,confirmed)
        cells,_ = choices.pop(key)
        attempts.append(dict(word=key,guess=guess))
        if answers[key]==guess:
            confirmed.update(zip(cells,guess))
            solved += 1
            misses = 0
        else:
            misses += 1
    return dict(persona=topic+'_fan',attempts=attempts,words_solved=solved,gave_up=misses==LIMITS[topic])
