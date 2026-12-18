CREATE TABLE events (
 id TEXT PRIMARY KEY, visitor TEXT NOT NULL, at TEXT NOT NULL,
 family TEXT NOT NULL, level TEXT NOT NULL, confidence REAL NOT NULL,
 pay REAL NOT NULL, version TEXT NOT NULL, label_level TEXT, label_salary REAL, label_time TEXT
);
