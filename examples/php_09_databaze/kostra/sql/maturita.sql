-- Databáze aplikace Maturita (cvičení PHP 09).
-- Spuštění databázi smaže a založí znovu i s ukázkovými daty.
--   mysql -u root -p -e "source sql/maturita.sql"
-- Soubor neměňte, automatická kontrola z něj zakládá svou databázi.

-- Čeština se uloží správně, i když má klient jinou výchozí znakovou sadu.
SET NAMES utf8mb4;

DROP DATABASE IF EXISTS maturita;
CREATE DATABASE maturita CHARACTER SET utf8mb4 COLLATE utf8mb4_czech_ci;
USE maturita;

CREATE TABLE topics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    author VARCHAR(50) NOT NULL,
    year INT NOT NULL,
    grade INT NOT NULL
);

INSERT INTO topics (title, author, year, grade) VALUES
('Rezervační systém pro autoškolu', 'Jan Dvořák', 2023, 1),
('Webová galerie školních akcí', 'Eva Malá', 2024, 2),
('Evidence výpůjček ve školní knihovně', 'Petr Šťastný', 2025, 1),
('Online objednávky školní jídelny', 'Lucie Krátká', 2023, 3),
('Kvízová aplikace pro výuku zeměpisu', 'Tomáš Beneš', 2024, 2),
('Správa sportovního klubu', 'Martin Kolář', 2025, 4),
('Plánovač školních rozvrhů', 'Klára Veselá', 2024, 1),
('E-shop s výrobky studentské firmy', 'David Novotný', 2025, 4),
('Mobilní aplikace pro školní jídelníček', 'Ondřej Marek', 2025, 3);

-- state: 'done' = absolvovaná, 'planned' = naplánovaná, 'cancelled' = zrušená
CREATE TABLE consultations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    date DATE NOT NULL,
    topic VARCHAR(100) NOT NULL,
    state VARCHAR(20) NOT NULL
);

INSERT INTO consultations (date, topic, state) VALUES
('2026-09-24', 'Výběr tématu', 'done'),
('2026-10-08', 'Osnova práce', 'done'),
('2026-10-22', 'Analýza zadání', 'cancelled'),
('2026-11-05', 'Návrh databáze', 'planned'),
('2026-11-19', 'Prototyp aplikace', 'planned'),
('2026-12-03', 'Testování aplikace', 'planned');

-- type: 'tema', 'konzultace' nebo 'odevzdani' (stejně jako ve formuláři)
CREATE TABLE messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO messages (name, email, type, message, created_at) VALUES
('Kristýna Veselá', 'kristyna@skola.cz', 'tema', 'Mohu si vybrat téma z jiného oboru?', '2026-10-01 08:15:00'),
('Vojtěch Dvořák', 'vojtech@skola.cz', 'konzultace', 'Kdy je nejbližší volný termín konzultace?', '2026-10-05 12:40:00'),
('Adéla Kučerová', 'adela@skola.cz', 'odevzdani', 'Stačí odevzdat přílohy v PDF?', '2026-10-08 09:05:00'),
('Lukáš Procházka', 'lukas@skola.cz', 'tema', 'Je možné téma rezervačního systému rozšířit o platby?', '2026-10-12 14:20:00'),
('Tereza Nováková', 'tereza@skola.cz', 'tema', '<script>alert(''xss'')</script> Zkouším, jestli se zpráva escapuje.', '2026-10-15 10:00:00'),
('Jakub Černý', 'jakub@skola.cz', 'konzultace', 'Můžeme konzultaci přesunout na čtvrtek?', '2026-10-18 16:30:00'),
('Petra Svobodová', 'petra@skola.cz', 'odevzdani', 'Do kdy je nutné odevzdat tištěnou verzi práce?', '2026-10-20 11:45:00');

-- Aplikace se nepřipojuje jako root, ale jako uživatel jen s nutnými právy.
CREATE USER IF NOT EXISTS 'maturita'@'localhost' IDENTIFIED BY 'maturita';
GRANT SELECT, INSERT, UPDATE, DELETE ON maturita.* TO 'maturita'@'localhost';
