-- SQLite schema for expense tracker v2
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    amount REAL NOT NULL,
    date TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
);

-- Seed some categories (only if not present)
INSERT OR IGNORE INTO categories (id, name) VALUES (1, 'Food');
INSERT OR IGNORE INTO categories (id, name) VALUES (2, 'Travel');
INSERT OR IGNORE INTO categories (id, name) VALUES (3, 'Shopping');
INSERT OR IGNORE INTO categories (id, name) VALUES (4, 'Bills');
INSERT OR IGNORE INTO categories (id, name) VALUES (5, 'Medical');
INSERT OR IGNORE INTO categories (id, name) VALUES (6, 'Education');
