-- BOXION SQLite schema is initialized by backend/main.py.
-- This file documents the core reference-data structure.
CREATE TABLE sectors (code TEXT PRIMARY KEY, name TEXT NOT NULL, industry_group TEXT);
CREATE TABLE categories (id TEXT PRIMARY KEY, sector_code TEXT NOT NULL REFERENCES sectors(code), name TEXT NOT NULL);
CREATE TABLE activities (id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id), name TEXT NOT NULL, status TEXT, notes TEXT);
CREATE TABLE provinces (name TEXT PRIMARY KEY);
