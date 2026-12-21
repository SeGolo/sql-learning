"""Migration tests: prove that data moved from Teradata to Databricks match (two small table pairs: loans, accounts).
python build_migrace.py writes ../migrace.js.
Verify on real Postgres: write SQL to a file, then  python verify.py <that file> build_migrace
Fields: t title, d difficulty, g topic, p prompt, h hint, s solution, o order matters, n naive query (traps), cz Czech hover."""
import json, os

# td_ = old warehouse (Teradata), dbx_ = the same data after migration (Databricks).
# Hidden errors in dbx_loans: loan 8 missing, loan 2 twice, loan 4 balance -0.01, loan 5 code in lower case, loan 6 customer NULL -> 0.
# Hidden errors in dbx_accounts: closed accounts missing, negative balances lost their sign, USD -> NULL, opened_at 1 hour earlier.
SQL = """CREATE TABLE td_loans(loan_id INTEGER, business_date DATE, product_code VARCHAR(6), customer_id INTEGER, balance NUMERIC(18,2));
INSERT INTO td_loans VALUES
(1,'2026-11-30','HYPO  ',101,2500000.00),(2,'2026-11-30','HYPO  ',102,1800000.00),(3,'2026-11-30','SPOTR ',103,150000.00),
(4,'2026-11-30','SPOTR ',104,80000.50),(5,'2026-11-30','KONTO ',105,12000.00),(6,'2026-11-30','KONTO ',NULL,5000.00),
(7,'2026-11-30','HYPO  ',107,3200000.00),(8,'2026-11-30','SPOTR ',108,45000.75);
CREATE TABLE dbx_loans(loan_id INTEGER, business_date DATE, product_code VARCHAR(6), customer_id INTEGER, balance NUMERIC(18,2));
INSERT INTO dbx_loans VALUES
(1,'2026-11-30','HYPO',101,2500000.00),(2,'2026-11-30','HYPO',102,1800000.00),(2,'2026-11-30','HYPO',102,1800000.00),
(3,'2026-11-30','SPOTR',103,150000.00),(4,'2026-11-30','SPOTR',104,80000.49),(5,'2026-11-30','konto',105,12000.00),
(6,'2026-11-30','KONTO',0,5000.00),(7,'2026-11-30','HYPO',107,3200000.00);
CREATE TABLE td_accounts(account_id INTEGER, customer_id INTEGER, currency VARCHAR(3), status VARCHAR(10), opened_at TIMESTAMP, balance NUMERIC(18,2));
INSERT INTO td_accounts VALUES
(1001,101,'CZK','active','2019-03-15 09:30:00',125000.00),(1002,102,'CZK','active','2020-07-01 14:05:00',-1500.00),
(1003,103,'EUR','active','2021-01-20 11:00:00',8200.50),(1004,104,'CZK','closed','2015-05-05 08:00:00',0.00),
(1005,105,'CZK','active','2022-11-11 16:45:00',54000.00),(1006,106,'EUR','closed','2016-09-30 10:15:00',0.00),
(1007,107,'CZK','active','2023-02-28 12:00:00',-320.75),(1008,108,'CZK','blocked','2018-12-24 09:00:00',15000.00),
(1009,109,'USD','active','2024-06-03 13:20:00',2100.00),(1010,110,'CZK','active','2025-08-19 15:10:00',99000.99);
CREATE TABLE dbx_accounts(account_id INTEGER, customer_id INTEGER, currency VARCHAR(3), status VARCHAR(10), opened_at TIMESTAMP, balance NUMERIC(18,2));
INSERT INTO dbx_accounts VALUES
(1001,101,'CZK','active','2019-03-15 08:30:00',125000.00),(1002,102,'CZK','active','2020-07-01 13:05:00',1500.00),
(1003,103,'EUR','active','2021-01-20 10:00:00',8200.50),(1005,105,'CZK','active','2022-11-11 15:45:00',54000.00),
(1007,107,'CZK','active','2023-02-28 11:00:00',320.75),(1008,108,'CZK','blocked','2018-12-24 08:00:00',15000.00),
(1009,109,NULL,'active','2024-06-03 12:20:00',2100.00),(1010,110,'CZK','active','2025-08-19 14:10:00',99000.99);"""

LOAN_COLS = [('loan_id', 'INT', 'loan number (the key)'), ('business_date', 'DATE', 'snapshot date: 30 Nov 2026'),
             ('product_code', 'VARCHAR', ''), ('customer_id', 'INT', 'NULL = no customer linked'), ('balance', 'NUMERIC(18,2)', 'CZK')]
ACC_COLS = [('account_id', 'INT', 'account number (the key)'), ('customer_id', 'INT', ''), ('currency', 'VARCHAR(3)', 'CZK, EUR, USD'),
            ('status', 'VARCHAR', 'active, blocked, closed'), ('opened_at', 'TIMESTAMP', 'when the account was opened'),
            ('balance', 'NUMERIC(18,2)', 'in the account currency; negative = overdraft')]

def cols(spec, **notes):
    return [dict(c=c, t=t, n=notes.get(c, n)) for c, t, n in spec]

SCHEMA = [
    dict(table='td_loans', about='Old warehouse (Teradata): loans on 30 Nov 2026.',
         cols=cols(LOAN_COLS, product_code='HYPO mortgage, SPOTR consumer loan, KONTO overdraft; ends with spaces (Teradata CHAR)')),
    dict(table='dbx_loans', about='New platform (Databricks): the same loans after migration.',
         cols=cols(LOAN_COLS, product_code='HYPO, SPOTR, KONTO; no spaces at the end')),
    dict(table='td_accounts', about='Old warehouse (Teradata): current accounts.', cols=cols(ACC_COLS)),
    dict(table='dbx_accounts', about='New platform (Databricks): the same accounts after migration.', cols=cols(ACC_COLS)),
]

NOTES = [
    '<b>td_</b> tables = the old warehouse (Teradata). <b>dbx_</b> tables = the same data after the migration to Databricks. '
    'In a real project they live in two systems; here both sit in one database, so you can compare them with SQL.',
    '<code>td_loans.product_code</code> comes from a Teradata CHAR(6) column: the text ends with spaces. That is not an error, '
    'but your tests must ignore it (TRIM).',
    'The dbx_ tables hide migration errors. A good test finds them without changing the data: '
    'do not "fix" values (for example with UPPER) before you compare.',
]

# Reading cards first (k='lesson'); they stay out of Q, so verify.py only sees the SQL and theory items.
LESSONS = [dict(t='Teradata in one page', d='Easy', g='Platforms', k='lesson', b='Done — next card', p="""
<p><b>Teradata</b> is a relational database built for large data warehouses (US company, since 1979). Many banks have run their central warehouse on it for decades.</p>
<table>
<tr><th>Topic</th><th>How it works</th></tr>
<tr><td>Where it runs</td><td>Mostly on its own servers in the bank's data centre (on-premises); newer versions also in the cloud (VantageCloud).</td></tr>
<tr><td>Speed</td><td>MPP (massively parallel processing): every table is split across many units called AMPs, and one query runs on all of them at the same time.</td></tr>
<tr><td>Primary Index</td><td>Decides on which AMP a row lives. A bad choice puts too many rows on one AMP (skew) and slows everything down.</td></tr>
<tr><td>SQL</td><td>Close to standard SQL, with its own extras: <code>SEL</code> for SELECT, <code>TOP 10</code>, <code>QUALIFY</code>, <code>SAMPLE</code>.</td></tr>
<tr><td>Text</td><td><code>CHAR(n)</code> is filled with spaces up to n characters. In the default Teradata mode, text comparison often ignores upper and lower case.</td></tr>
<tr><td>Tables</td><td>A SET table refuses duplicate rows; a MULTISET table allows them.</td></tr>
<tr><td>Tools</td><td><b>BTEQ</b> = scripts for batch jobs. <b>TPT</b> (Teradata Parallel Transporter) and FastLoad = fast loading and export of big data. Teradata Studio = the desktop client.</td></tr>
</table>
<p><b>Why banks leave it:</b> expensive licences and hardware, more capacity means buying more hardware, fewer people know it, and the new world wants cloud and AI on one platform.</p>"""),
    dict(t='Databricks in one page', d='Easy', g='Platforms', k='lesson', b='Done — next card', p="""
<p><b>Databricks</b> is a data platform in the cloud (US company, founded in 2013 by the people who created Apache Spark). It runs on AWS, Microsoft Azure and Google Cloud.</p>
<table>
<tr><th>Topic</th><th>How it works</th></tr>
<tr><td>Lakehouse</td><td>Data lake and data warehouse in one: cheap file storage in the cloud, but with tables, SQL and transactions like a warehouse.</td></tr>
<tr><td>Storage</td><td>Tables are <b>Delta Lake</b> tables: Parquet files plus a transaction log in cloud storage (for example Amazon S3). You can read an older version of a table (time travel: <code>VERSION AS OF</code>).</td></tr>
<tr><td>Compute</td><td>Separate from storage. Clusters and SQL warehouses start when needed and stop when idle; you pay for the time they run.</td></tr>
<tr><td>Engine</td><td>Apache Spark spreads the work over many machines. Photon is the faster Databricks engine for SQL.</td></tr>
<tr><td>Languages</td><td>SQL (Spark SQL / Databricks SQL), Python (PySpark), Scala, R. Code lives in notebooks or files.</td></tr>
<tr><td>Unity Catalog</td><td>One place for access rights, data lineage and table names: <code>catalog.schema.table</code>.</td></tr>
<tr><td>Jobs</td><td>Databricks Jobs run notebooks and SQL on a schedule. They take over from BTEQ scripts and the old scheduler.</td></tr>
<tr><td>Layers</td><td>Medallion: <b>bronze</b> = raw data, <b>silver</b> = cleaned data, <b>gold</b> = data ready for reports.</td></tr>
</table>
<p><b>What a migration changes:</b> Teradata SQL and BTEQ scripts are converted to Spark SQL and Databricks jobs, the data are copied, and then tests prove that the numbers in both systems match.</p>"""),
    dict(t='What breaks in a migration', d='Easy', g='Platforms', k='lesson', p="""
<p>The same data can look different in the two systems. These are the usual reasons why a test fails even when nothing is lost. The exercises in this module train each of them.</p>
<table>
<tr><th>Topic</th><th>Teradata</th><th>Databricks</th><th>What to test</th></tr>
<tr><td>Fixed-length text</td><td><code>CHAR(n)</code> filled with spaces</td><td><code>STRING</code>, no spaces added</td><td>TRIM before you compare</td></tr>
<tr><td>Upper and lower case</td><td>often ignored when comparing (Teradata mode)</td><td>always counts</td><td>do not hide differences with UPPER</td></tr>
<tr><td>Time</td><td>time zone of the system or session</td><td>session time zone, often UTC</td><td>look for shifts of whole hours</td></tr>
<tr><td>Decimals</td><td><code>DECIMAL</code> up to 38 digits</td><td><code>DECIMAL</code> up to 38 digits</td><td>sums and rounding, with a tolerance agreed in advance</td></tr>
<tr><td>NULL</td><td>standard SQL</td><td>standard SQL</td><td>compare with IS DISTINCT FROM, not &lt;&gt;</td></tr>
<tr><td>Duplicates</td><td>SET tables refuse duplicate rows</td><td>Delta tables allow them</td><td>count copies per key; use EXCEPT ALL</td></tr>
<tr><td>SQL dialect</td><td><code>SEL</code>, <code>TOP</code>, <code>QUALIFY</code>, BTEQ commands</td><td>Spark SQL (<code>QUALIFY</code> works too, <code>LIMIT</code> instead of <code>TOP</code>)</td><td>the same question gives the same result in both</td></tr>
<tr><td>Speed</td><td>Primary Index decides where rows live</td><td>no indexes: partitions and clustering</td><td>loads finish in time</td></tr>
</table>"""),
]
for x in LESSONS:
    x.update(p=x['p'].strip(), h='', s='', o=False, a='')

Q = []
def q(t, d, g, p, h, s, cz, o=False, n=None):
    Q.append(dict(t=t, d=d, g=g, p=p, h=h, s=s.strip(), o=o, n=n.strip() if n else None, cz=cz))
def theory(t, g, p, a):
    Q.append(dict(t=t, d='Medium', g=g, p=p, h='', s='', o=False, n=None, k='theory', a=a.strip()))

E, M, H = 'Easy', 'Medium', 'Hard'
TD_PROD = "SELECT TRIM(product_code) AS product_code, COUNT(*) AS cnt, SUM(balance) AS bal FROM td_loans GROUP BY TRIM(product_code)"
DBX_PROD = "SELECT TRIM(product_code) AS product_code, COUNT(*) AS cnt, SUM(balance) AS bal FROM dbx_loans GROUP BY TRIM(product_code)"

# ---------------- Loans ----------------
g = 'Counts & sums'
q('Row counts', E, g,
  'The first test after every migration: do both tables have the same number of rows? Return one row with '
  '<code>td_rows</code> (old warehouse, Teradata) and <code>dbx_rows</code> (new platform, Databricks) for the loans.',
  'Two scalar subqueries in one SELECT. No FROM needed.',
  """SELECT (SELECT COUNT(*) FROM td_loans)  AS td_rows,
       (SELECT COUNT(*) FROM dbx_loans) AS dbx_rows;""",
  'První test po každé migraci: mají obě tabulky stejný počet řádků? Vrať jeden řádek se sloupci <code>td_rows</code> '
  '(starý sklad, Teradata) a <code>dbx_rows</code> (nová platforma, Databricks) pro úvěry.')
q('Total balance', E, g,
  'The row counts match. Does that prove the data is right? Check the money: return <code>td_balance</code>, '
  '<code>dbx_balance</code> and <code>diff</code> = dbx_balance - td_balance, for the loans.',
  'Same pattern as the row counts, with SUM. For diff, subtract one subquery from the other.',
  """-- Same row count, different money: equal row counts prove nothing.
SELECT (SELECT SUM(balance) FROM td_loans)  AS td_balance,
       (SELECT SUM(balance) FROM dbx_loans) AS dbx_balance,
       (SELECT SUM(balance) FROM dbx_loans) - (SELECT SUM(balance) FROM td_loans) AS diff;""",
  'Počty řádků sedí. Znamená to, že jsou data v pořádku? Zkontroluj peníze: vrať <code>td_balance</code>, '
  '<code>dbx_balance</code> a <code>diff</code> = dbx_balance - td_balance pro úvěry.')
q('Products: old side', E, g,
  'Break the old table down by product. For <code>td_loans</code> return <code>product_code</code>, <code>loans</code> '
  '(number of rows) and <code>balance</code> (total). The codes come from a Teradata CHAR column and end with spaces: '
  'clean them, so that HYPO is just HYPO.',
  'TRIM removes spaces at the start and the end. Group by the cleaned value.',
  """-- Teradata CHAR(6) pads text with spaces. Without TRIM, 'HYPO  ' and 'HYPO' are two different values.
SELECT TRIM(product_code) AS product_code, COUNT(*) AS loans, SUM(balance) AS balance
FROM td_loans
GROUP BY TRIM(product_code);""",
  'Rozděl starou tabulku podle produktu. Pro <code>td_loans</code> vrať <code>product_code</code>, <code>loans</code> '
  '(počet řádků) a <code>balance</code> (součet). Kódy pocházejí ze sloupce typu CHAR v Teradatě a končí mezerami: '
  'očisti je, aby z HYPO bylo jen HYPO.',
  n="SELECT product_code, COUNT(*), SUM(balance) FROM td_loans GROUP BY product_code;")
q('Products: new side', E, g,
  'Now the same for <code>dbx_loans</code>: <code>product_code</code> (trimmed), <code>loans</code>, <code>balance</code>. '
  'Do not change upper or lower case: a test shows the data as it is.',
  'Copy your query and change the table. How many groups do you get, and why?',
  """-- Trap: UPPER() would merge 'konto' into 'KONTO' and hide a migration error.
SELECT TRIM(product_code) AS product_code, COUNT(*) AS loans, SUM(balance) AS balance
FROM dbx_loans
GROUP BY TRIM(product_code);""",
  'Teď totéž pro <code>dbx_loans</code>: <code>product_code</code> (bez mezer), <code>loans</code>, <code>balance</code>. '
  'Neměň velká a malá písmena: test ukazuje data tak, jak jsou.',
  n="SELECT UPPER(TRIM(product_code)), COUNT(*), SUM(balance) FROM dbx_loans GROUP BY UPPER(TRIM(product_code));")
q('Products side by side', M, g,
  'Put both sides next to each other, one row per product: <code>product_code</code>, <code>td_count</code>, '
  '<code>dbx_count</code>, <code>td_balance</code>, <code>dbx_balance</code>, <code>result</code>. <code>result</code> is '
  '<code>OK</code> when both the count and the balance match, otherwise <code>DIFF</code>. A product that exists on one '
  'side only shows NULL on the other side.',
  'Two grouped subqueries in FROM, joined with FULL OUTER JOIN on the code. What does a comparison with NULL return, '
  'and where does CASE send it?',
  f"""-- Trap: for 'konto' the old side is NULL. NULL <> 1 is not TRUE, so "WHEN ... <> ... THEN 'DIFF' ELSE 'OK'"
-- marks it OK. Write the condition for OK instead: anything unknown then ends as DIFF.
SELECT COALESCE(t.product_code, d.product_code) AS product_code,
       t.cnt AS td_count, d.cnt AS dbx_count,
       t.bal AS td_balance, d.bal AS dbx_balance,
       CASE WHEN t.cnt = d.cnt AND t.bal = d.bal THEN 'OK' ELSE 'DIFF' END AS result
FROM ({TD_PROD}) t
FULL OUTER JOIN ({DBX_PROD}) d
  ON d.product_code = t.product_code;""",
  'Dej obě strany vedle sebe, jeden řádek na produkt: <code>product_code</code>, <code>td_count</code>, <code>dbx_count</code>, '
  '<code>td_balance</code>, <code>dbx_balance</code>, <code>result</code>. <code>result</code> je <code>OK</code>, když sedí '
  'počet i zůstatek, jinak <code>DIFF</code>. Produkt, který je jen na jedné straně, má na druhé straně NULL.',
  n=f"""SELECT COALESCE(t.product_code, d.product_code), t.cnt, d.cnt, t.bal, d.bal,
       CASE WHEN t.cnt <> d.cnt OR t.bal <> d.bal THEN 'DIFF' ELSE 'OK' END
FROM ({TD_PROD}) t FULL OUTER JOIN ({DBX_PROD}) d ON d.product_code = t.product_code;""")

g = 'Row by row'
q('Missing loans', E, g,
  'Totals say only <i>that</i> something is wrong. Now find <i>which</i> loans. Which <code>loan_id</code> exists in the '
  'old table but not in the new one?',
  'LEFT JOIN from the old table and keep the rows with no partner. NOT EXISTS works too.',
  """SELECT t.loan_id
FROM td_loans t
LEFT JOIN dbx_loans d ON d.loan_id = t.loan_id
WHERE d.loan_id IS NULL;""",
  'Součty říkají jen, <i>že</i> je něco špatně. Teď najdi, <i>které</i> úvěry. Které <code>loan_id</code> je ve staré '
  'tabulce, ale chybí v nové?')
q('Duplicate loans', E, g,
  'Which <code>loan_id</code> appears more than once in the new table? Return <code>loan_id</code> and <code>copies</code>.',
  'GROUP BY loan_id, then keep the groups with HAVING.',
  """-- This is why the row counts matched: loan 8 is missing and loan 2 is there twice.
SELECT loan_id, COUNT(*) AS copies
FROM dbx_loans
GROUP BY loan_id
HAVING COUNT(*) > 1;""",
  'Které <code>loan_id</code> je v nové tabulce víckrát? Vrať <code>loan_id</code> a <code>copies</code> (počet kopií).')
q('Old rows not in new', M, g,
  'Compare whole rows. Return every row of <code>td_loans</code> that has no identical row in <code>dbx_loans</code>: '
  'all 5 columns, with <code>product_code</code> trimmed on both sides.',
  'EXCEPT ALL returns the rows of the first query that are missing in the second. Both queries need the same columns '
  'in the same order.',
  """-- Without TRIM every old row differs only because of the spaces: 8 false alarms instead of 4 real differences.
SELECT loan_id, business_date, TRIM(product_code) AS product_code, customer_id, balance FROM td_loans
EXCEPT ALL
SELECT loan_id, business_date, TRIM(product_code), customer_id, balance FROM dbx_loans;""",
  'Porovnej celé řádky. Vrať každý řádek z <code>td_loans</code>, který nemá stejný řádek v <code>dbx_loans</code>: '
  'všech 5 sloupců, <code>product_code</code> bez mezer na obou stranách.',
  n="SELECT * FROM td_loans EXCEPT ALL SELECT * FROM dbx_loans;")
q('New rows not in old', M, g,
  'And the other direction: every row of <code>dbx_loans</code> that has no identical row in <code>td_loans</code> '
  '(codes trimmed). Keep duplicates: when the new table has a row twice and the old one once, the extra copy must show.',
  'Swap the two queries. Which set operator keeps duplicates?',
  """-- Trap: plain EXCEPT removes duplicates first, so the extra copy of loan 2 disappears.
SELECT loan_id, business_date, TRIM(product_code) AS product_code, customer_id, balance FROM dbx_loans
EXCEPT ALL
SELECT loan_id, business_date, TRIM(product_code), customer_id, balance FROM td_loans;""",
  'A opačný směr: každý řádek z <code>dbx_loans</code>, který nemá stejný řádek v <code>td_loans</code> (kódy bez mezer). '
  'Duplicity nech: když je řádek v nové tabulce dvakrát a ve staré jednou, kopie navíc se musí ukázat.',
  n="""SELECT loan_id, business_date, TRIM(product_code), customer_id, balance FROM dbx_loans
EXCEPT
SELECT loan_id, business_date, TRIM(product_code), customer_id, balance FROM td_loans;""")

g = 'NULL-safe compare'
COLDIFF = """SELECT t.loan_id, 'product_code' AS column_name, TRIM(t.product_code) AS td_value, TRIM(d.product_code) AS dbx_value
FROM td_loans t JOIN dbx_loans d ON d.loan_id = t.loan_id
WHERE TRIM(t.product_code) {op} TRIM(d.product_code)
UNION ALL
SELECT t.loan_id, 'customer_id', CAST(t.customer_id AS TEXT), CAST(d.customer_id AS TEXT)
FROM td_loans t JOIN dbx_loans d ON d.loan_id = t.loan_id
WHERE t.customer_id {op} d.customer_id
UNION ALL
SELECT t.loan_id, 'balance', CAST(t.balance AS TEXT), CAST(d.balance AS TEXT)
FROM td_loans t JOIN dbx_loans d ON d.loan_id = t.loan_id
WHERE t.balance {op} d.balance;"""
q('Which column changed', H, g,
  'For loans that exist in both tables, show what changed: <code>loan_id</code>, <code>column_name</code>, '
  '<code>td_value</code>, <code>dbx_value</code> (values as text). Check <code>product_code</code> (trimmed), '
  '<code>customer_id</code> and <code>balance</code>. NULL counts as a value: NULL in one table and 0 in the other is a difference.',
  'One SELECT per column, each joined on loan_id, glued with UNION ALL. <> skips rows with NULL; IS DISTINCT FROM does not. '
  'CAST the values to TEXT so that all parts fit into one column.',
  "-- Trap: NULL <> 0 is unknown, not TRUE, so <> misses loan 6. IS DISTINCT FROM treats NULL as a value.\n"
  + COLDIFF.format(op='IS DISTINCT FROM'),
  'U úvěrů, které jsou v obou tabulkách, ukaž, co se změnilo: <code>loan_id</code>, <code>column_name</code>, '
  '<code>td_value</code>, <code>dbx_value</code> (hodnoty jako text). Zkontroluj <code>product_code</code> (bez mezer), '
  '<code>customer_id</code> a <code>balance</code>. NULL je také hodnota: NULL v jedné tabulce a 0 v druhé je rozdíl.',
  n=COLDIFF.format(op='<>'))

theory('Explain it to the business owner', 'Explain the results',
       'The business owner of loans asks you: "Je migrace v pořádku?" Answer in 4-6 short Czech sentences, without '
       'technical words: what you found, what it means for them and what happens next.',
       """Zatím ne. Počet úvěrů sice sedí, ale jen náhodou: jeden úvěr v novém systému chybí a jiný je tam dvakrát.
U dalších tří úvěrů se změnila data: zůstatek o 1 haléř, kód produktu na malá písmena a u úvěru bez klienta se místo prázdné hodnoty objevila nula.
Report úvěrů z nového systému by teď ukázal asi o 1,75 milionu Kč víc.
Všech pět chyb jsme předali inženýrům.
Po opravě test spustíme znovu a výsledek vám pošlu, než report převezmete.""")

# ---------------- Accounts ----------------
g = 'Counts & sums'
STATUS = "SELECT status, COUNT(*) AS cnt FROM {t} GROUP BY status"
q('Accounts by status', E, g,
  'New pair of tables: <code>td_accounts</code> and <code>dbx_accounts</code>. Count the accounts per <code>status</code> '
  'on both sides: <code>status</code>, <code>td_count</code>, <code>dbx_count</code>. Show 0, not NULL, where a side has '
  'no accounts of that status.',
  'Grouped subqueries joined with FULL OUTER JOIN, then COALESCE(..., 0).',
  f"""-- Trap: an INNER JOIN drops the status that exists on one side only, and that is exactly the error.
SELECT COALESCE(t.status, d.status) AS status,
       COALESCE(t.cnt, 0) AS td_count,
       COALESCE(d.cnt, 0) AS dbx_count
FROM ({STATUS.format(t='td_accounts')}) t
FULL OUTER JOIN ({STATUS.format(t='dbx_accounts')}) d
  ON d.status = t.status;""",
  'Nová dvojice tabulek: <code>td_accounts</code> a <code>dbx_accounts</code>. Spočítej účty podle <code>status</code> na '
  'obou stranách: <code>status</code>, <code>td_count</code>, <code>dbx_count</code>. Kde strana nemá žádný účet s daným '
  'stavem, ukaž 0, ne NULL.',
  n=f"""SELECT t.status, t.cnt, d.cnt
FROM ({STATUS.format(t='td_accounts')}) t JOIN ({STATUS.format(t='dbx_accounts')}) d ON d.status = t.status;""")

g = 'Row by row'
q('Missing accounts', E, g,
  'Which accounts are missing in the new table? Return <code>account_id</code> and <code>status</code>. Then look at the '
  'result: do you see a pattern?',
  'Anti-join from the old table (LEFT JOIN ... IS NULL, or NOT EXISTS). The pattern is in the status.',
  """-- Both missing accounts are closed: the converted code probably has a filter like status <> 'closed'.
-- One question for the engineers instead of two separate bugs.
SELECT t.account_id, t.status
FROM td_accounts t
WHERE NOT EXISTS (SELECT 1 FROM dbx_accounts d WHERE d.account_id = t.account_id);""",
  'Které účty v nové tabulce chybí? Vrať <code>account_id</code> a <code>status</code>. Pak se podívej na výsledek: '
  'vidíš nějaký vzor?')

g = 'NULL-safe compare'
BAL = """SELECT t.account_id, t.balance AS td_balance, d.balance AS dbx_balance,
       t.balance - d.balance AS diff,
       CASE WHEN {cond} <= 0.05 THEN 'rounding' ELSE 'error' END AS verdict
FROM td_accounts t
JOIN dbx_accounts d ON d.account_id = t.account_id
WHERE t.balance IS DISTINCT FROM d.balance;"""
q('Balance changed', M, g,
  'For accounts in both tables, list the ones whose balance changed: <code>account_id</code>, <code>td_balance</code>, '
  '<code>dbx_balance</code>, <code>diff</code> = td_balance - dbx_balance, and <code>verdict</code>: <code>rounding</code> '
  'when the difference is at most 0.05 in either direction, otherwise <code>error</code>.',
  '"In either direction" means the size of the difference, not its sign. Which function drops the sign?',
  """-- Trap: without ABS a difference of -3000 counts as "at most 0.05".
-- Both accounts had a negative balance that became positive: the sign got lost in the conversion.
""" + BAL.format(cond='ABS(t.balance - d.balance)'),
  'U účtů, které jsou v obou tabulkách, vypiš ty, kterým se změnil zůstatek: <code>account_id</code>, '
  '<code>td_balance</code>, <code>dbx_balance</code>, <code>diff</code> = td_balance - dbx_balance a <code>verdict</code>: '
  '<code>rounding</code>, když je rozdíl nejvýš 0,05 jakýmkoli směrem, jinak <code>error</code>.',
  n=BAL.format(cond='t.balance - d.balance'))
CUR = """SELECT t.account_id, t.currency AS td_currency, d.currency AS dbx_currency
FROM td_accounts t
JOIN dbx_accounts d ON d.account_id = t.account_id
WHERE t.currency {op} d.currency;"""
q('Currency check', M, g,
  'Which accounts have a different <code>currency</code> in the new table? Return <code>account_id</code>, '
  '<code>td_currency</code>, <code>dbx_currency</code>.',
  'If your query returns no rows, look at account 1009 in both tables.',
  "-- Trap: 'USD' <> NULL is unknown, so the row is filtered out. USD probably has no row in a mapping table.\n"
  + CUR.format(op='IS DISTINCT FROM'),
  'Které účty mají v nové tabulce jinou měnu (<code>currency</code>)? Vrať <code>account_id</code>, '
  '<code>td_currency</code>, <code>dbx_currency</code>.',
  n=CUR.format(op='<>'))

g = 'Row by row'
q('Time shift', M, g,
  'Compare <code>opened_at</code> for accounts in both tables. Return one row: <code>changed</code> (how many accounts '
  'have a different opened_at), <code>min_shift</code> and <code>max_shift</code> (dbx opened_at - td opened_at, as an interval).',
  'Subtracting two timestamps gives an interval. MIN and MAX work on intervals too.',
  """-- All accounts moved by exactly one hour: a time-zone setting, not random errors.
-- Ask the engineers which time zone each system uses.
SELECT COUNT(*) AS changed,
       MIN(d.opened_at - t.opened_at) AS min_shift,
       MAX(d.opened_at - t.opened_at) AS max_shift
FROM td_accounts t
JOIN dbx_accounts d ON d.account_id = t.account_id
WHERE d.opened_at <> t.opened_at;""",
  'Porovnej <code>opened_at</code> u účtů, které jsou v obou tabulkách. Vrať jeden řádek: <code>changed</code> (kolik účtů '
  'má jiné opened_at), <code>min_shift</code> a <code>max_shift</code> (opened_at v dbx minus opened_at v td, jako interval).')

g = 'Test report'
q('Test report', M, g,
  'Build the test report for the accounts, one row per test: <code>test</code>, <code>td_value</code>, '
  '<code>dbx_value</code>, <code>result</code> (<code>OK</code> or <code>DIFF</code>). Tests: <code>row_count</code>, '
  '<code>total_balance</code>, <code>eur_balance</code> (total balance of EUR accounts) and <code>null_currency</code> '
  '(accounts with no currency).',
  'Write the four tests as four SELECTs glued with UNION ALL inside a subquery. Add result in the outer SELECT.',
  """-- This is the table the business owner and the engineers see after every test run.
SELECT test, td_value, dbx_value,
       CASE WHEN td_value = dbx_value THEN 'OK' ELSE 'DIFF' END AS result
FROM (
  SELECT 'row_count' AS test,
         (SELECT COUNT(*) FROM td_accounts) AS td_value,
         (SELECT COUNT(*) FROM dbx_accounts) AS dbx_value
  UNION ALL
  SELECT 'total_balance',
         (SELECT SUM(balance) FROM td_accounts),
         (SELECT SUM(balance) FROM dbx_accounts)
  UNION ALL
  SELECT 'eur_balance',
         (SELECT SUM(balance) FROM td_accounts WHERE currency = 'EUR'),
         (SELECT SUM(balance) FROM dbx_accounts WHERE currency = 'EUR')
  UNION ALL
  SELECT 'null_currency',
         (SELECT COUNT(*) FROM td_accounts WHERE currency IS NULL),
         (SELECT COUNT(*) FROM dbx_accounts WHERE currency IS NULL)
) x;""",
  'Sestav protokol testů pro účty, jeden řádek na test: <code>test</code>, <code>td_value</code>, <code>dbx_value</code>, '
  '<code>result</code> (<code>OK</code> nebo <code>DIFF</code>). Testy: <code>row_count</code>, <code>total_balance</code>, '
  '<code>eur_balance</code> (součet zůstatků účtů v EUR) a <code>null_currency</code> (účty bez měny).')

theory('Bug reports for the engineers', 'Explain the results',
       'Write short bug reports for the engineers about the accounts migration (Czech or English). For each problem: '
       'what is wrong, which accounts, and your guess of the cause. Add one question about the dates.',
       """1. Closed accounts are missing: 1004 and 1006 (both closed). Probably a filter status <> 'closed' in the converted code.
2. Negative balances became positive: 1002 (-1500.00 -> 1500.00) and 1007 (-320.75 -> 320.75). The sign gets lost, maybe an ABS() in the conversion.
3. Currency USD became NULL: account 1009. Probably a mapping table without USD.
Question: opened_at is exactly 1 hour earlier for all accounts. Which time zone does each system use, and which one is right for the reports?""")

if __name__ == '__main__':
    data = dict(id='migrace', name='Migration tests',
                tagline='Teradata and Databricks basics, then prove that migrated data match: counts, sums, row by row, NULL-safe checks, test report',
                sql=SQL, schema=SCHEMA, notes=NOTES,
                questions=[dict(t=x['t'], d=x['d'], g=x['g'], p=x['p'], h=x['h'], s=x['s'], o=x['o'], k=x.get('k', 'sql'),
                                a=x.get('a', ''), **{f: x[f] for f in ('cz', 'b') if x.get(f)}) for x in LESSONS + Q])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'migrace.js')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('export default ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print('migrace', len(LESSONS), 'cards +', len(Q), 'questions', os.path.getsize(out), 'bytes')
