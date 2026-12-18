# PayScope v1 • model card

**Use.** Classroom exploration of IT vacancies. Never use the score to rank applicants, set salaries or decide hiring.

**Data.** Eshonov’s HH.uz archive, 23 February–25 March 2026, CC BY-SA 4.0. The title filter and deduplication retain 572 postings. Naive Bayes trains on 74 level labels. The decision tree trains on 90 salary labels. Both train through 18 March.

**Performance.** Level macro F1 is 0.515 in validation and 0.395 on the test week. Role mode scores 0.359 and 0.400. Salary MAE in million UZS is 8.34 and 9.76. Overall median scores 7.59 and 8.27. Full comparisons and the release decision appear in Report.md and model_v1.json.

**Weaknesses.** Few junior labels, missing pay, high-end errors and uncalibrated scores. Advertised figures can differ from received salaries. No live quality estimate exists.

**Logging.** Browser history stays on that device unless exported. The Python operator can read anonymized logs with random browser IDs, role groups, time, outputs, confidence, version and corrections. Raw pasted text is excluded from the application logs. Aggregate counts appear at /monitor.

The hosted Worker stores prediction events in D1 and publishes aggregate counts. See [Trial.md](Trial.md) for the data collected.
