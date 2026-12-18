# PayScope | Machine learning final report
Azimjon • Central Asian University • Project 5 • 18 December 2026

## 1. Client question
Students and a campus career centre need to compare roles when an employer omits seniority or salary. The classification target is Junior, Middle or Senior. The regression target is the advertised salary in millions of UZS. An inflated estimate can discourage a suitable application or create unrealistic expectations. A low estimate can hide an opportunity. We give the classes equal weight through macro F1 and report mean absolute error in the same units as the offer.

## 2. Data and ethics
Javohir Eshonov’s [Tashkent Job Market Analysis](https://www.kaggle.com/datasets/javohireshonov/tashkent-job-market-analysis) supplies 1,740 listings from February 23 to March 25, 2026. It is a third-party HH.uz archive. The source CSV and adapted data retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include role selection, deduplication, masking and currency normalization. The archive covers several locations and adjacent roles. It cannot establish a national average.

A keyword filter kept 612 candidate titles. Grouping by normalized title, skills and derived level removed 40 possible repeats. This conservative rule can merge distinct vacancies or miss edited reposts. Titles with a single identifiable level supplied 116 labels. Intern and trainee count as Junior, lead as Senior. Mixed or unspecified levels stay unknown. We mask level markers before vectorization. The role category comes from the title. The pipeline learns vocabulary only on the current training fold.

Of the remaining 572 rows, 149 have usable salaries. Take a range midpoint or the only reported amount, even when it represents a bound. Convert at the [Central Bank of Uzbekistan snapshot](https://cbu.uz/uz/arkhiv-kursov-valyut/json/all/2026-03-25/) of March 25, 2026. The fixed convention uses 12,196 UZS per USD. Keep amounts in the 0.5–150 million range and exclude missing values. This common retrospective unit is not a historical forecast of exchange rates. The source does not reliably distinguish take-home pay, gross pay or the meaning of one-sided amounts. Only 25 rows have both targets. Skill lists are present in 77.9% of salary rows versus 58.6% of the remainder. This difference suggests possible selection bias.

## 3. Models
The dummy methods use the most common level or the overall salary median. The role rules repeat that calculation inside each job family, falling back to the global statistic for a new role. Each course pipeline uses a binary CountVectorizer on title and skills plus a role token.

Multinomial Naive Bayes combines class priors with word likelihoods. Balanced logistic regression learns a linear boundary with more weight on uncommon classes. Linear regression estimates log salary, then exponentiates to return to UZS. Seven-neighbour regression averages seven nearby word vectors’ salaries. A depth-four regression tree splits on word presence and uses a median at each leaf, with at least six examples per leaf.

## 4. Results
Training used listings through March 18. Forward validation predicted March 3–7, 8–12 and 13–18 using all earlier days. Pooled validation contained 59 level and 62 salary examples. The frozen week March 19–25 contained 42 and 59, respectively. The score comparison below uses the saved single test pass.

| Method | CV | Test |
|---|---:|---:|
| Majority level | 0.225 | 0.272 |
| Role mode | 0.359 | 0.400 |
| Naive Bayes | 0.515 | 0.395 |
| Logistic regression | 0.375 | 0.289 |
| Overall salary median | 7.59 | 8.27 |
| Role median | 8.25 | 8.84 |
| Log linear regression | 11.01 | 19.14 |
| Seven neighbours | 9.46 | 10.02 |
| Decision tree | 8.34 | 9.76 |

The first four rows show macro F1, higher is better. Remaining rows show MAE in millions of UZS, lower is better. The tree had the lowest validation MAE among course regressors. The overall median beat it in validation and on test. Both appear in the demo. The role rule narrowly outscored Naive Bayes on test.

## 5. Errors and decision
The two error worksheets retain twenty validation mistakes per target. Cause tags are diagnostic hypotheses. Ten of twenty level mistakes lack a skills list. A Middle Data Analyst became Senior at a class score of 0.971. Only six Junior examples were in training. For salary, five cases were in sparse validation families. A senior AI architect listing with a 75 million midpoint produced a 17.5 million prediction. Its absolute error was 57.5 million.

Filtering one-off vocabulary instead of retaining it improved Naive Bayes from 0.382 to 0.515. The tree stayed at 8.34 MAE. Switching from log-linear regression to the tree reduced CV error by 2.68 million before rounding. At 50%, 75% and 100% training shares, macro F1 was 0.467, 0.432 and 0.515. The equivalent MAEs were 7.55, 8.05 and 8.34 million. These noisy curves do not demonstrate steady improvement with size. Collect better experience and pay-basis labels. For exploration v1 shows Naive Bayes and the tree, with a clear median comparison. The range applies the 80th percentile of validation absolute errors (12.392 million) above and below the estimate, floored at zero. Coverage is unverified.

## 6. System
![Architecture](architecture.png)

The [public deployment](Trial.md) runs a standalone Worker with the exported model and a D1 database. It serves the estimator and browser counts at /stats.

The SQLite source feeds training and versioned joblib and JSON files. The Python service loads both pipelines and stores estimates, role category, model score, time, version and optional labels. The browser-only version uses exported weights and tree nodes and stores history locally. The static dashboard groups historical vacancies by week, including a partial final week. SQL appears in 97 skill lists and Python in 62.

## 7. Monitoring and v2
The test above is historical. There is no verified outside-user count, fresh-week MAE or live macro F1. The Python monitor reports anonymous browser counts and error on user-reviewed predictions. Browser counts include test actions. Actual v2 selection requires a fresh week shared by both models, lower salary MAE and higher level macro F1. The gate deferred because fresh data were absent. No v2 was promoted.

## 8. Reliability checks
Local automated tests checked duplicate IDs, label masking, malformed inputs, prediction and feedback persistence. A blank entry and a chef title returned input errors. A repeated correction returned a conflict. An independent pair has not yet performed the swap-and-break exercise.

## 9. Limitations
One source, short date coverage, ambiguous labels and very small salary samples restrict generalization. Four Junior listings had both labels. Counts refer only to selected keywords. A new collection should align skill extraction with the archive, record gross versus net pay and cover more regions before making stronger claims.

## 10. Contributions
Azimjon is the named presenter. The prototype and supporting materials were prepared with AI assistance. No teammate history, course starter integration, teacher approval or user study is claimed.
