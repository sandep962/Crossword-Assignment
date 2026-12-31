# Pressgrid

[Open the interactive demo](https://sandep962.github.io/Crossword-Assignment/) · [Source code](https://github.com/sandep962/Crossword-Assignment)

The public demo replays 91 recorded games from 1 October through 30 December 2026. Use **Explore by date** and **Open puzzle**. The Python app below generates new games. December 31 through January 2 are locked for the January 3 evaluation.

A news crossword engine that learns how much a reader can solve. It builds a **9 × 9 grid with eight connected answers** from one day of news. Three simulated readers tackle the same clues. The creator uses their guesses to choose the next puzzle.

The goal is **five or six correct answers per reader**. The player keeps trying until it exhausts the clues or reaches its consecutive miss limit.

[One-page pitch (PDF)](Pressgrid_Pitch_Sandeep_Bhajantri.pdf) · [Improvement log](reports/official/improvement_log.json) · [Historical results](reports/official/evaluation.json)

## Project pitch

[Read the one-page Pressgrid pitch](Pressgrid_Pitch_Sandeep_Bhajantri.pdf) for the real clue example, reader behaviour, five learning rounds, design choices, historical evidence and limitations. The pitch labels the December games as retests and the separate final run as pending at the time it was written.

## Run the app

Use Python 3.12. From Windows Command Prompt, run the following commands. If you downloaded the repository as a ZIP, open the extracted folder and start at the virtual environment step.

~~~bat
git clone https://github.com/sandep962/Crossword-Assignment.git
cd Crossword-Assignment
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python web.py --port 0
~~~

On Linux or macOS, create the environment with `python3 -m venv .venv` and activate it with `source .venv/bin/activate`. The server opens a local browser tab. Keep the terminal open and press Ctrl+C to stop. No API key is required.

### December retest

Select **28, 29 or 30 December 2026**. Use **Step** for one guess, **Replay** for one reader or **Watch all 3** for the full sequence. Only correct guesses fill the board. **Save selected JSON** exports the puzzle and its three play histories. **Save all 3 JSONs** bundles the three files in a ZIP.

| News date (IST) | Sports | Entertainment | Current affairs | Puzzle |
| --- | ---: | ---: | ---: | --- |
| 28 December 2026 | 6 | 6 | 6 | [final-1.json](reports/official/final-1.json) |
| 29 December 2026 | 6 | 6 | 6 | [final-2.json](reports/official/final-2.json) |
| 30 December 2026 | 6 | 6 | 6 | [final-3.json](reports/official/final-3.json) |

These dates include 30 December, the day before the original 31 December target. They were used during earlier iterations. The scores above are a **retest**. A separate check on [21–23 September](reports/fresh/puzzles) used dates held back until the current creator was frozen. All nine of those plays reached the target.

![Final puzzles with the three December dates and the 9 by 9 crossword](assets/final-puzzles.png)

### Explore by date

Try **25 November 2026**, the example below. In the local app, choose an unreserved date up to today in India, then select **Generate crossword**. The server loads cached news or requests published articles, builds candidate layouts, picks one and runs all three readers. **Save generated JSON** exports that day's result. The generated files live under `replay/explore/`, separate from the three saved puzzles.

![Explore by date showing the November 25 example and reader controls](assets/explore.png)

The screenshots show an earlier run. Layouts and clues can change with source updates and extraction rules. A new date needs internet access and enough usable coverage across all three subjects. If coverage is insufficient, generation stops with an explanation.

## Run from the terminal

Generate one puzzle and check the output.

~~~bat
python web.py --date 2026-11-25
python check_puzzle.py replay/explore/explore-2026-11-25.json
~~~

For the full experiment, collect the archive once and check its coverage.

~~~bat
python collect_news.py
python audit.py
~~~

Run all five automatic training rounds with one command. The creator starts with empty counts, records what each reader attempted, updates its estimates and selects the next day's puzzle without intervention.

~~~bat
python run.py train replay/training
~~~

The [training log](reports/official/improvement_log.json) records scores, candidate counts and before/after parameters. Each pair stores correct guesses followed by attempts. Scores appear in sports, entertainment and current affairs order.

| December 2026 | Sports | Entertainment | Current affairs |
| --- | ---: | ---: | ---: |
| 23 | 4 | 4 | 4 |
| 24 | 6 | 6 | 6 |
| 25 | 6 | 6 | 6 |
| 26 | 6 | 6 | 6 |
| 27 | 6 | 6 | 6 |

To rerun training, the 52 paired comparisons and the three December puzzles together, use the following commands. The second opens the new results in the browser.

~~~bat
python run.py all replay/experiment
python web.py --source replay/experiment --port 0
~~~

## How the agents work

**News.** [The collector](collect_news.py) reads public publisher feeds, converts publication timestamps to IST and extracts text. [The runner](run.py) checks dates and selects up to six records per subject after title and content deduplication. The [source manifest](reports/official/manifest.json) stores article IDs, headlines, URLs and fingerprints. Some sources use the publisher's JSON endpoint with the original article link retained. Full article text stays in the local cache. Publisher edits and outages can affect reproduction.

**Creator.** [The constructor](creator.py) finds capitalized words, filters filler and repeated five-word passages in article details, and masks one answer per clue. It indexes candidate words by letter, samples across headline and subject groups, and grows up to 220 layouts with a date-based seed. Each added answer crosses an existing entry. The search rejects conflicting letters, unintended adjacent words and repeated sources. Explicit placement rules make every intersection checkable.

**Player.** [The player](player.py) ranks candidate words by matching context around the gap, answer length and confirmed letters. It chooses confident guesses first. [The referee](referee.py) holds the answers and projects only public clues, positions, lengths and permitted reading into the solver. Each game starts fresh.

| Reader | Full articles | Other topics | Consecutive misses to stop |
| --- | --- | --- | ---: |
| Sports | Sports | Headlines | 3 |
| Entertainment | Films, music and celebrities | Headlines | 4 |
| Current affairs | Politics, business and technology | Headlines | 6 |

An empty guess counts as a miss. Correct guesses reset the streak. Unattempted clues contribute no training examples.

**Learning.** The creator pools attempts by what the reader could see. A Beta(1,1) prior gives an estimated success probability of `(correct + 1) / (attempted + 2)`. The [frozen counts](reports/official/frozen_creator.json) were 66/66 for headlines, 18/18 for details in a reader's subject and 0/35 for other details. For example, smoothing gives an outside-detail estimate of 1/37. Five rounds provide limited evidence for a more complex model.

For each candidate, the creator combines eight Bernoulli probabilities to estimate each reader's chance of solving five or six. The layout score rewards their joint probability and the weakest reader's probability, with smaller terms for subject balance, occupied cells and clipped clues. Selection happens before the player sees the grid.

## Evaluation

[Date partitions](splits.json) use October for development, 23–27 December for training and 1 November–22 December for retrospective comparison. The same daily candidates and fixed reader implementation serve both policies. The baseline uses the initial prior. The trained policy uses the five completed updates.

| Policy | Sports | Entertainment | Current affairs | Total within target |
| --- | ---: | ---: | ---: | ---: |
| Initial | 31/52 | 36/52 | 25/52 | 92/156 (59.0%) |
| Trained | 52/52 | 52/52 | 51/52 | 155/156 (99.4%) |

The gain was **40.4 percentage points** (95% paired bootstrap interval 32.7 to 48.1 points). On [5 November](reports/official/trained/2026-11-05.json), the current affairs reader solved seven, one above the target. The earlier December runs scored 7/9, 8/9 and 9/9. The current version filters repeated passages after an audit found embedded story recommendations in two earlier clues.

The historical dates have been used during development. The paired interval resamples whole days to keep the three readers together. It describes variation across these dates. Real people can use outside knowledge, forget details and solve paraphrases. Literal excerpts favor this player. Shared letters and early quitting also weaken the independent-word approximation.

## Verify the saved results offline

From the repository root, these checks use the Python standard library.

~~~bat
python -m unittest -v
python verify.py
python check_puzzle.py reports/official/final-1.json reports/official/final-2.json reports/official/final-3.json
~~~

With the original cache, `python verify.py --live` also matches source excerpts and replays all archived October and December experiment guesses. The supplied sample is fictional and used only as a format fixture.

## Verify the run

[Open the evidence panel](https://sandep962.github.io/Crossword-Assignment/#proof). Run **python proof.py** to compare the repository with [the frozen hashes](freeze.json). After publication the same command checks the final JSON files, scores and source metadata. The freeze history records the declared dates and file identities before the run.
