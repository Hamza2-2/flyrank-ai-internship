# The Prompt Ladder (Machine Learning track)

Hamza Afzal. 29 November 2026.

**How the runs were made:** each prompt was run once in a separate, empty session of Claude (model alias `haiku`) through Claude Code, with no tools, no project files and the system prompt `You are a helpful assistant.` Outputs below are complete and unedited. One run per version means differences may partly be run-to-run variation.

Task: explain a model comparison from my capstone (public aggregate numbers only). Each version keeps the previous text and adds exactly one layer.

## V0 - Weak baseline

**Layer added:** none

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540
````

**Output** (356 words)

````text
This table compares three scorers (models or rules that assign a score to each item to rank them) on how well they separate positive from negative cases. Higher is better for every column.

- **average_precision (AP):** The average precision across all recall levels. It summarizes how well the positives are ranked near the top of the list. It is sensitive to class imbalance, so its value depends on how common positives are. Without the base rate, 0.577 can't be judged in isolation.
- **roc_auc:** The probability that a randomly chosen positive is scored higher than a randomly chosen negative. 0.5 is random guessing and 1.0 is perfect. It is less sensitive to imbalance than AP.
- **precision_at_50 / precision_at_250:** Among the top 50 (or 250) highest-scored items, the fraction that are actually positive. These matter when you only act on a small top slice, such as reviewing a fixed number of cases.

**Comparing the scorers:**

- **hand_rule** is the strongest overall. It has the highest AP (0.577) and ROC AUC (0.610), so it ranks positives above negatives most consistently across the whole list.
- **logistic_regression** is in the middle on the overall metrics (AP 0.487, AUC 0.535) and falls behind at the top of the list.
- **random_forest** has the highest precision@50 (0.78), but the lowest AP (0.427) and AUC (0.453). It ranks a few items very well but mixes up many positives and negatives further down. Its AUC is near 0.5, which is close to chance.

**Things to check:**

- The ROC AUC values are modest overall (0.45–0.61), so none of these scorers separates the classes strongly.
- For hand_rule, precision rises from 0.76 at top-50 to 0.808 at top-250. Usually precision falls as k grows, so this is unusual. It could mean the very top of the ranking is noisy, or the sample is small. For logistic_regression and random_forest, precision drops as expected.
- I don't know the number of items, the positive rate, or whether these were computed on a held-out test set. Those details determine how much weight to give the differences, and small gaps may not be meaningful without confidence intervals.
````

- **What changed in the prompt:** Starting point: one vague line plus a pasted table.
- **What improved in the output:** Not applicable (baseline). The output explained each metric correctly and listed what it could not know (item count, base rate, whether the test was held out). It was less weak than I expected.
- **What still failed:** No decision. It cannot say whether any score is good, and it guesses at why precision rises with list size.
- **Try next:** Give it the real context.

## V1 - Context

**Layer added:** real context

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540

Context: each row ranks web pages by risk of losing search impressions in the next 30 days. A "positive" is a page that did decline. Test month: June 2026, 12,308 pages from 9 clients that were never used in training; two clients hold 87% of the pages. 43.8% of pages declined. random_forest was chosen before the test, using only 10 validation pages. The 95% client-bootstrap interval for AP(random_forest) minus AP(hand_rule) is -0.244 to +0.024.
````

**Output** (537 words)

````text
This table compares three ways of ranking 12,308 web pages by their risk of losing search impressions in the next 30 days. A "positive" is a page that actually declined, and 43.8% of pages did. Higher is better for every column.

**What each metric measures**

- **Average precision (AP):** Summarizes how well the ranking puts declining pages near the top, across all cutoffs. A random ranking scores about the base rate, here 0.438. Higher is better.
- **ROC AUC:** The chance that a randomly chosen declining page is ranked above a randomly chosen non-declining page. 0.5 means no better than random.
- **Precision@50 and @250:** Of the top 50 (or 250) pages in the ranking, the share that actually declined. These matter when only a small set of pages can be reviewed.

**Reading the results**

| Scorer | AP | vs. 0.438 baseline | ROC AUC | P@50 | P@250 |
|---|---|---|---|---|---|
| hand_rule | 0.577 | +0.14 | 0.610 | 0.76 | 0.808 |
| logistic_regression | 0.487 | +0.05 | 0.535 | 0.74 | 0.652 |
| random_forest | 0.427 | about 0 | 0.453 | 0.78 | 0.540 |

- **hand_rule is the strongest overall.** It has the highest AP, the highest AUC, and the best precision at 250. Its ranking is useful across the whole list.
- **logistic_regression is weaker but still above chance,** with a modest AP gain and AUC just above 0.5.
- **random_forest is no better than chance on the full ranking.** Its AP is at the base rate and its AUC is below 0.5, meaning it tends to rank declining pages slightly lower than non-declining ones.
- **Its top-50 precision looks best, but that's a small signal.** 50 pages is about 0.4% of the test set, so the 0.78 is noisy. The same model drops to 0.54 at 250, which suggests it sorts the very top well but not the broader list.

**Caveats on the comparison**

1. **The random_forest choice is weakly supported.** It was picked using only 10 validation pages, which is too few to justify a choice. The test results don't support it.
2. **The confidence interval includes zero.** The AP difference (random_forest minus hand_rule) is −0.15 in point estimate, with a 95% interval of −0.244 to +0.024. The data is consistent with hand_rule being better, but it doesn't rule out a small advantage for random_forest.
3. **The interval may be unreliable.** It resamples by client, and there are only 9 clients, with two holding 87% of pages. With so few clusters, bootstrap intervals can be too narrow or too wide, and results may depend heavily on those two clients. Per-client results would show whether the ranking holds across clients or is driven by one or two.
4. **The test was held out.** Pages from clients not used in training is a good design, since it tests generalization to new sites.

**Bottom line:** On this test, the simple hand-written rule outperformed both fitted models on the metrics that describe the full ranking. The random forest was selected on very thin evidence and performed at about chance overall. Before relying on any of these, check the results per client and consider a larger validation set for model selection.
````

- **What changed in the prompt:** Added what a row and a positive mean, the test month, sample and client counts, base rate, the 10-page validation set and the interval.
- **What improved in the output:** The output now compares every score with the 43.8% base rate, flags the 10-page selection and the two dominant clients, and sees that the random forest's top-50 lead is small.
- **What still failed:** Long and full of jargon. It calls the forest's 0.427 'about' the base rate although it is below it. Nobody is told what to do.
- **Try next:** Say who is reading.

## V2 - Audience

**Layer added:** a defined audience

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540

Context: each row ranks web pages by risk of losing search impressions in the next 30 days. A "positive" is a page that did decline. Test month: June 2026, 12,308 pages from 9 clients that were never used in training; two clients hold 87% of the pages. 43.8% of pages declined. random_forest was chosen before the test, using only 10 validation pages. The 95% client-bootstrap interval for AP(random_forest) minus AP(hand_rule) is -0.244 to +0.024.

Audience: a content editor who does not know machine learning and has to decide which method to use to pick pages for review next week.
````

**Output** (486 words)

````text
## What the table says

Each row is a method that sorts the 12,308 pages from most to least likely to lose search impressions. The numbers show how well each sorted list puts pages that actually declined near the top.

**Baseline:** 43.8% of pages declined. If you picked pages at random, about 44% of your picks would decline. Any method should beat that.

| Method | Overall ranking quality (AP) | Top 50 pages: share that declined | Top 250 pages: share that declined | Overall ranking quality (AUC) |
|---|---|---|---|---|
| hand_rule | **0.577** (best) | 76% (38 of 50) | **81%** (202 of 250) | **0.610** (best) |
| logistic_regression | 0.487 | 74% (37 of 50) | 65% (163 of 250) | 0.535 |
| random_forest | 0.427 (below random) | **78%** (39 of 50) | 54% (135 of 250) | 0.453 (below random) |

**What the columns mean:**
- **AP (average precision)** and **AUC** summarize the whole ranking. Higher is better. AUC of 0.5 means random guessing. Random_forest's AUC of 0.453 is worse than a coin flip. AP has a random baseline of about 0.44 here.
- **Precision at 50 / 250** asks: if I review only the top N pages, what share actually declined?

## How to read it

1. **hand_rule is the strongest method overall.** It has the best score on both whole-ranking measures, and its top 250 pages are the most reliable, with 81% declining.

2. **random_forest looks best only at the very top, and that gap is tiny.** Its top 50 is 78% versus 76% for hand_rule. That is one page out of 50. It falls to the weakest result by the top 250, where only 54% declined, barely better than chance.

3. **The choice of random_forest rested on very little evidence.** It was picked using only 10 validation pages, which is too few to trust.

4. **The uncertainty is large.** The test covered only 9 clients, and two of them account for 87% of the pages, so the results are based on few independent groups. The range for random_forest's AP minus hand_rule's AP is −0.244 to +0.024. Most of that range favors hand_rule, but it includes zero, so the test can't fully rule out that they perform about the same. The most likely outcome is that hand_rule is better.

5. **The test covers one month (June 2026).** Search behavior changes over time, so the ranking may be less accurate now. It is worth checking how the top picks perform on recent data.

## Recommendation for next week

Use **hand_rule**. It ranks pages most reliably across the full list, and its top picks are the most likely to have declined. If you only review about 50 pages, the methods are essentially tied, so the choice won't matter much at that size. Plan to check its picks against actual results so you can see whether it still holds up.
````

- **What changed in the prompt:** Added a content editor with no machine-learning background who must pick a method for next week.
- **What improved in the output:** Percentages became page counts (for example 202 of 250), and a 'Recommendation for next week' section appeared.
- **What still failed:** Nearly 500 words, still two whole-list metrics the editor cannot act on, and an added claim about search behaviour changing that the data does not show.
- **Try next:** Fix the output shape.

## V3 - Format

**Layer added:** a specified output format

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540

Context: each row ranks web pages by risk of losing search impressions in the next 30 days. A "positive" is a page that did decline. Test month: June 2026, 12,308 pages from 9 clients that were never used in training; two clients hold 87% of the pages. 43.8% of pages declined. random_forest was chosen before the test, using only 10 validation pages. The 95% client-bootstrap interval for AP(random_forest) minus AP(hand_rule) is -0.244 to +0.024.

Audience: a content editor who does not know machine learning and has to decide which method to use to pick pages for review next week.

Format your answer as exactly three parts: (1) 'Use:' followed by one method name, (2) three bullet points saying why, (3) 'Be careful:' followed by the single biggest caveat.
````

**Output** (174 words)

````text
**Use:** hand_rule

- **It ranks decliners better overall.** Its score (0.577) is well above the 0.438 you'd get by ordering pages at random, since 43.8% of pages declined. random_forest scored 0.427, slightly below that baseline.
- **Its top picks are more often right.** Of the 250 pages it ranks highest, 81% declined. random_forest's top 250 were only 54% declines. At the top 50 the two are about even (76% vs. 78%), so the gap shows up once you review more pages.
- **The choice of random_forest was weakly supported.** It was picked using only 10 validation pages. On the June 2026 test, it trailed hand_rule by about 0.15 points, and the plausible range (-0.244 to +0.024) sits mostly on the negative side.

**Be careful:** The test covers only 9 clients, and two of them hold 87% of the pages, so the results mostly reflect those two clients. If your site's pages look different from theirs, the ranking may not hold, so check a sample of hand_rule's picks before trusting it for next week's review.
````

- **What changed in the prompt:** Added three fixed parts: Use, three reasons, one caveat.
- **What improved in the output:** The decision is the first line and the answer can be scanned. It became much shorter.
- **What still failed:** Raw decimals such as 0.577 and the range -0.244 to +0.024 remain, which mean nothing to the editor.
- **Try next:** Limit length and jargon.

## V4 - Constraints (this one made it worse)

**Layer added:** constraints

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540

Context: each row ranks web pages by risk of losing search impressions in the next 30 days. A "positive" is a page that did decline. Test month: June 2026, 12,308 pages from 9 clients that were never used in training; two clients hold 87% of the pages. 43.8% of pages declined. random_forest was chosen before the test, using only 10 validation pages. The 95% client-bootstrap interval for AP(random_forest) minus AP(hand_rule) is -0.244 to +0.024.

Audience: a content editor who does not know machine learning and has to decide which method to use to pick pages for review next week.

Format your answer as exactly three parts: (1) 'Use:' followed by one method name, (2) three bullet points saying why, (3) 'Be careful:' followed by the single biggest caveat.

Constraints: at most 90 words. Do not use the terms AP, AUC, ROC, bootstrap or confidence interval. Do not claim more certainty than the interval supports.
````

**Output** (70 words)

````text
**Use:** hand_rule

- It ranks pages best overall in the June test (0.577, versus 0.427 for random_forest).
- Its top-50 picks are about as accurate as random_forest's (0.76 versus 0.78).
- random_forest's score could be anywhere from 0.244 lower to 0.024 higher, so it isn't shown to be better.

**Be careful:** Two clients make up 87% of the test pages, so these results may not hold for your other sites.
````

- **What changed in the prompt:** Added a 90-word limit, banned metric names and forbade extra certainty.
- **What improved in the output:** It got shorter. It did NOT get better: the strongest reason (top 250: 81% against 54%) disappeared, the 10-page caveat disappeared, and the numbers stayed as unexplained decimals. 'score could be anywhere from 0.244 lower to 0.024 higher' misreads a range for a difference as a range for a score.
- **What still failed:** Banning the names of metrics does not make their values meaningful, and the word limit pushed out evidence.
- **Try next:** State what a usable number looks like.

## V5 - Quality criteria

**Layer added:** quality criteria

**Prompt**

````text
Explain this data.

scorer,average_precision,roc_auc,precision_at_50,precision_at_250
hand_rule,0.577,0.610,0.76,0.808
logistic_regression,0.487,0.535,0.74,0.652
random_forest,0.427,0.453,0.78,0.540

Context: each row ranks web pages by risk of losing search impressions in the next 30 days. A "positive" is a page that did decline. Test month: June 2026, 12,308 pages from 9 clients that were never used in training; two clients hold 87% of the pages. 43.8% of pages declined. random_forest was chosen before the test, using only 10 validation pages. The 95% client-bootstrap interval for AP(random_forest) minus AP(hand_rule) is -0.244 to +0.024.

Audience: a content editor who does not know machine learning and has to decide which method to use to pick pages for review next week.

Format your answer as exactly three parts: (1) 'Use:' followed by one method name, (2) three bullet points saying why, (3) 'Be careful:' followed by the single biggest caveat.

Constraints: at most 90 words. Do not use the terms AP, AUC, ROC, bootstrap or confidence interval. Do not claim more certainty than the interval supports.

Quality bar: every number you use must be a share of pages the editor would actually review, written as 'N out of 100', with the review size (top 50 or top 250). If a number cannot be said that way, leave it out.
````

**Output** (86 words)

````text
**Use:** hand_rule

- Top 50: hand_rule gets 76 out of 100 right; random_forest gets 78 out of 100, too close to call.
- Top 250: hand_rule gets 81 out of 100 right; random_forest gets only 54 out of 100.
- Picking pages at random would get about 44 out of 100 right, so both methods beat chance.

**Be careful:** random_forest was chosen using only 10 validation pages, and two clients supply 87% of the test pages, so these results may not hold for your other sites.
````

- **What changed in the prompt:** Required every number as 'N out of 100' with its review size, or left out.
- **What improved in the output:** The top-50 and top-250 comparison came back in a form an editor can act on, and the 10-page caveat returned.
- **What still failed:** 'Right' is never defined, and 'both methods beat chance' hides that the forest is worse than chance across the whole ranking.
- **Try next:** Require a definition of 'correct' and a statement of where a method fails.

## Final reusable prompt

Replace everything in braces.

````text
Help me choose between methods for picking items to review.

Results (CSV):
{PASTE ONE ROW PER METHOD, WITH THE SHARE CORRECT AT EACH REVIEW SIZE}

Context: {WHAT ONE ITEM IS}. A "correct" pick means {WHAT ACTUALLY HAPPENED TO IT}. Test period: {DATES}. Items tested: {NUMBER}, from {NUMBER} groups not used to build the methods. Share correct when picking at random: {PERCENT}. Main weaknesses of the test: {LIST THEM}.

Audience: {ROLE}, who does not know machine learning and must decide which method to use for {TIME FRAME}.

Format: exactly three parts: (1) "Use:" followed by one method name, or "Not enough evidence"; (2) three bullet points saying why; (3) "Be careful:" followed by the single biggest caveat.

Constraints: at most 100 words. Plain words only. Do not claim more certainty than the results support.

Quality bar: write every result as "N out of 100" with its review size. Say what "correct" means. If any method does no better than random at some review size, say so.
````

### One check run of the template, filled with the same numbers

````text
**Use: hand_rule**

- A correct pick means the page lost search impressions in the next 30 days. In a review of the top 50 picks, hand_rule was correct 76 out of 100 times, and random forest 78 out of 100.
- In a review of the top 250 picks, hand_rule was correct 81 out of 100 times, versus 65 out of 100 for logistic regression and 54 out of 100 for random forest.
- Random picks were correct 44 out of 100 times, so all three methods beat chance at both sizes.

**Be careful:** Two of the nine client groups hold 87% of the pages, so these results may not hold for next week's pages.
````

**Honest result:** the answer is 115 words by whitespace count, over the 100-word limit, so check length yourself. It defines 'correct' and its top-50 and top-250 figures match the input. It still cannot reveal a weakness that only a whole-list measure shows, so give it a review size large enough to expose one.
