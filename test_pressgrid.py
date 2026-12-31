import json
import unittest
from pathlib import Path
from unittest.mock import patch

import check_puzzle
import player
import referee
import run
from creator import group

class Tests(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads(Path('sample_puzzle.json').read_text())

    def test_sample(self):
        self.assertEqual(check_puzzle.check(self.sample),[])

    def test_split(self):
        days = sum(run.splits.values(),[])
        self.assertEqual(len(set(days)),92)
        self.assertEqual(days,sorted(days))
        self.assertEqual(run.final[-1],'2026-12-30')
        self.assertEqual(len(run.train),5)

    def test_permissions(self):
        news = [dict(topic=t,title='public',body=t) for t in referee.LIMITS]
        for topic in referee.LIMITS:
            self.assertCountEqual(referee.reading(news,topic),['public']*3+[topic])

    def test_quitting_and_redaction(self):
        def inspect(slots,reading):
            self.assertFalse(reading)
            for key,clue,cells in slots:
                self.assertIsInstance(cells[0],int)
                self.assertNotIn('TRAILER',clue.upper())
            return {k:(c,[]) for k,_,c in slots}
        with patch.object(player,'plan',inspect):
            for topic,limit in referee.LIMITS.items():
                trace = referee.play(self.sample['words'],[],topic)
                self.assertTrue(trace['gave_up'])
                self.assertEqual(len(trace['attempts']),limit)
                self.assertEqual(trace['words_solved'],0)

    def test_reset(self):
        words = self.sample['words']
        with patch.object(player,'plan',return_value={w['id']:([1],[]) for w in words}), patch.object(
                player,'choose',side_effect=[(w['id'],w['answer'] if i==2 else '') for i,w in enumerate(words)]):
            result = referee.play(words,[],'sports')
            self.assertEqual(len(result['attempts']),6)
            self.assertEqual(result['words_solved'],1)

    def test_crossing(self):
        self.assertEqual(player.choose({'A':([1,2,3],[('CAT',4),('BAT',3)])},{1:'B'}),('A','BAT'))

    def test_censoring(self):
        model = {}
        item = dict(kind='body',topic='sports',answer='BAT')
        run.update(model,{'A':item,'B':item},[dict(persona='sports_fan',attempts=[dict(word='A',guess='BAT')])])
        self.assertEqual(model,{'own':[1,1]})
        self.assertEqual(group(item,'entertainment'),'outside')

    def test_evidence(self):
        seen = set()
        for manifest in Path('reports').glob('*/manifest.json'):
            for day,articles in json.loads(manifest.read_text()).items():
                for article in articles:
                    self.assertEqual(day,article['published_date'])
                    self.assertNotIn(article['fingerprint'],seen)
                    seen.add(article['fingerprint'])
        for path in Path('reports').glob('*/*/*.json'):
            if path.parent.name=='sources':
                for article in json.loads(path.read_text()):
                    self.assertNotIn(article['fingerprint'],seen)
                    seen.add(article['fingerprint'])
                continue
            puzzle = json.loads(path.read_text())
            self.assertEqual(check_puzzle.check(puzzle),[],path)
        for path in Path('reports/official').glob('final-*.json'):
            self.assertEqual(check_puzzle.check(json.loads(path.read_text())),[])

if __name__=='__main__':
    unittest.main()
