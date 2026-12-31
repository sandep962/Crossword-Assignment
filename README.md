# Pressgrid
 
**A news crossword engine that learns how much a reader can solve.**
 
[Open the interactive demo](https://sandep962.github.io/Crossword-Assignment/) · [One-page pitch (PDF)](Pressgrid_Pitch_Sandeep_Bhajantri.pdf) · [Evidence panel](https://sandep962.github.io/Crossword-Assignment/#proof)
 
Pressgrid builds a **9 × 9 grid with eight connected answers** from one day of news. Three simulated readers tackle the same clues, and the creator learns from their guesses before choosing the next puzzle. The goal is **five or six correct answers per reader**.
 
![Final puzzles with the three December dates and the 9 by 9 crossword](assets/final-puzzles.png)
 
## Results at a glance
 
Across 52 news days (1 November to 22 December 2026), each played by three readers:
 
| Policy | Sports | Entertainment | Current affairs | Plays within target |
| --- | ---: | ---: | ---: | ---: |
| Initial | 31/52 | 36/52 | 25/52 | 92/156 (59.0%) |
| Trained | 52/52 | 52/52 | 51/52 | 155/156 (99.4%) |
 
The gain is **40.4 percentage points** (95% paired bootstrap interval: 32.7 to 48.1). These dates were also used during development, so read this as a retrospective comparison, not a held-out test. See [Evaluation](#evaluation).
 
## Quick start
 
You need Python 3.12. No API key is required.
 
**Windows (Command Prompt)**
 
~~~bat
git clone https://github.com/sandep962/Crossword-Assignment.git
cd Crossword-Assignment
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python web.py --port 0
~~~
 
**Linux or macOS**
 
~~~bash
git clone https://github.com/sandep962/Crossword-Assignment.git
cd Crossword-Assignment
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python web.py --port 0
~~~
 
The server opens a browser tab. Keep the terminal open and press Ctrl+C to stop. If you downloaded a ZIP, extract it, open the folder and skip the clone commands.
 
## Using the app
 
### Replay saved puzzles
 
Select **28, 29 or 30 December 2026**.
 
- **Step** plays one guess, **Replay** plays one reader and **Watch all 3** plays the full sequence.
- Only correct guesses fill the board.
- **Save selected JSON** exports the puzzle and its three play histories. **Save all 3 JSONs** downloads a ZIP.
 
The public demo replays 91 recorded games from 1 October to 30 December 2026. Use **Explore by date** and **Open puzzle**.
 
### Generate a new puzzle
 
This works in the local app only. Choose a date up to today (India time) and select **Generate crossword**. Try **25 November 2026**. **Save generated JSON** exports the result to keep.
 
![Explore by date showing the 25 November example and reader controls](assets/explore.png)
 
Or use the terminal:
 
~~~bash
python web.py --date 2026-11-25
python check_puzzle.py replay/explore/explore-2026-11-25.json
~~~
 
A new date needs internet access and enough news in all three subjects. Otherwise generation stops with an explanation. Layouts and clues can differ from the screenshots when sources or extraction rules change.
 
> **Reserved dates:** 31 December 2026 to 2 January 2027 are locked for the 3 January 2027 evaluation.
 
## How it works
 
1. **Collect.** [`collect_news.py`](collect_news.py) reads public publisher feeds, converts timestamps to IST and extracts text. [`run.py`](run.py) checks dates, removes duplicates and keeps up to six articles per subject.
2. **Create.** [`creator.py`](creator.py) picks answer words, masks one per clue and grows up to 220 layouts with a date-based seed. Each new answer crosses an existing one. Conflicting letters, accidental words and repeated sources are rejected.
3. **Solve.** [`player.py`](player.py) ranks candidate words by context, length and confirmed letters, and tries the most confident first. [`referee.py`](referee.py) holds the answers and shows the player only public information.
4. **Learn.** The creator records which guesses succeeded and uses those counts to choose the next layout.
 
### The three readers
 
| Reader | Reads full articles on | Other subjects | Stops after consecutive misses |
| --- | --- | --- | ---: |
| Sports | Sports | Headlines only | 3 |
| Entertainment | Films, music and celebrities | Headlines only | 4 |
| Current affairs | Politics, business and technology | Headlines only | 6 |
 
An empty guess counts as a miss, and a correct guess resets the count. Unattempted clues add no training data. Each game starts fresh.
 
### Learning
 
Attempts are grouped by what the reader could see. With a Beta(1,1) prior, the estimated chance of success is `(correct + 1) / (attempted + 2)`.
 
| What the reader could see | Correct / attempted | Estimate |
| --- | ---: | ---: |
| Headline | 66/66 | 67/68 |
| Details in own subject | 18/18 | 19/20 |
| Details outside own subject | 0/35 | 1/37 |
 
These are the [frozen counts](reports/official/frozen_creator.json) after five training rounds. For each candidate layout, the creator treats the eight clues as independent and estimates each reader's chance of solving five or six. It favours layouts that suit all three readers, especially the weakest, with small adjustments for subject balance, filled cells and clipped clues. The layout is chosen before the player sees it.
 
## Evaluation
 
[Date splits](splits.json):
 
| Purpose | Dates (2026) |
| --- | --- |
| Development | 1–31 October |
| Retrospective comparison | 1 November – 22 December |
| Training | 23–27 December |
| December retest | 28–30 December |
 
Both policies use the same daily candidates and player. The initial policy uses only the prior; the trained policy adds the five training rounds.
 
### Training rounds
 
| Date (December) | Sports | Entertainment | Current affairs |
| --- | ---: | ---: | ---: |
| 23 | 4 | 4 | 4 |
| 24 | 6 | 6 | 6 |
| 25 | 6 | 6 | 6 |
| 26 | 6 | 6 | 6 |
| 27 | 6 | 6 | 6 |
 
The [improvement log](reports/official/improvement_log.json) records scores, candidate counts and parameters before and after each round.
 
### December retest
 
| News date (IST) | Sports | Entertainment | Current affairs | Puzzle |
| --- | ---: | ---: | ---: | --- |
| 28 December | 6 | 6 | 6 | [final-1.json](reports/official/final-1.json) |
| 29 December | 6 | 6 | 6 | [final-2.json](reports/official/final-2.json) |
| 30 December | 6 | 6 | 6 | [final-3.json](reports/official/final-3.json) |
 
These dates were used in earlier iterations, so this is a **retest**.
 
### Held-back check
 
[21–23 September](reports/fresh/puzzles) was held back until the current creator was frozen. All nine plays scored six.
 
### Final run
 
**Pending.** The code, learned counts and dates (31 December 2026 to 2 January 2027) were [frozen](freeze.json) before the run: one selection and one play per reader per date, with no score-dependent changes.
 
### Limitations
 
- The readers are programs, not people. Real solvers can use outside knowledge, forget details and understand paraphrases.
- Clues are literal excerpts, which favours this player.
- Shared letters and early quitting weaken the assumption that clues are independent.
- Five training rounds are limited evidence for a more complex model.
- The bootstrap interval resamples whole days and describes variation across these dates only.
- On [5 November](reports/official/trained/2026-11-05.json), the current affairs reader solved seven, one above target.
 
## Reproduce and verify
 
These checks work offline:
 
~~~bash
python -m unittest -v
python verify.py
python proof.py
python check_puzzle.py reports/official/final-1.json reports/official/final-2.json reports/official/final-3.json
~~~
 
`proof.py` compares the code and learned counts with the frozen hashes. After the final run is published, it also checks the final puzzles, scores and source metadata.
 
To rerun the experiment, collect the news first (needs internet):
 
~~~bash
python collect_news.py
python audit.py
python run.py train replay/training                # five training rounds only
python run.py all replay/experiment                # training, comparisons and retest
python web.py --source replay/experiment --port 0  # view the new results
~~~
 
The [source manifest](reports/official/manifest.json) lists article IDs, headlines, URLs and fingerprints. Full article text stays in a local cache, so publisher edits or outages can change a rerun. With the original cache, `python verify.py --live` also matches source excerpts and replays the archived October and December guesses.
 
`sample_puzzle.json` is fictional and only shows the format.
 
