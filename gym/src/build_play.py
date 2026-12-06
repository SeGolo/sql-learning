"""Playground: the sample tables of the field guide, free SQL, no grading.
python build_play.py writes ../play.js. The tables must stay equal to the guide's samples: the guide's examples run on them as printed."""
import json, os, re

# (section of the guide, tables)
SECTIONS = [
    ('00 Execution order', ['staff']),
    ('01 Data types', ['products', 'shipments']),
    ('02 Clauses', ['scores']),
    ('03 Filtering', ['sales']),
    ('05 Joins', ['customers', 'orders', 'workers', 'team', 'sizes', 'colors', 'nums', 'order_items', 'payments', 'cust_orders']),
    ('06 Subqueries', ['clients', 'purchases', 'addresses', 'pay']),
    ('07 Stacking rows', ['orders_2023', 'orders_2024']),
    ('08 Row functions', ['emps', 'contacts']),
    ('09 Dates', ['deliveries']),
]

TABLES = {
'staff': """CREATE TABLE staff(id INTEGER, name TEXT, dept TEXT, salary INTEGER, phone TEXT);
INSERT INTO staff VALUES (1,'Anna','HR',50000,'777 111'),(2,'Petr','HR',60000,NULL),(3,'Eva','IT',80000,'777 333'),(4,'Jan','IT',NULL,'777 444'),(5,'Lucie','Sales',70000,NULL);""",
'products': """CREATE TABLE products(id INTEGER, name TEXT, code CHAR(2), price NUMERIC(10,2), weight DOUBLE PRECISION, in_stock BOOLEAN);
INSERT INTO products VALUES (1,'Mug','CZ',0.10,0.1,true),(2,'Pen','DE',0.20,0.2,NULL),(3,'Cap','CZ',12.50,0.3,false);""",
'shipments': """CREATE TABLE shipments(id INTEGER, qty INTEGER, boxes INTEGER, shipped DATE, delivered DATE, ordered_at TIMESTAMP);
INSERT INTO shipments VALUES (1,7,2,'2024-03-01','2024-03-04','2024-03-01 00:00:00'),(2,9,3,'2024-03-01','2024-03-08','2024-03-01 14:30:00'),(3,5,2,'2024-03-02',NULL,'2024-03-02 09:15:00');""",
'scores': """CREATE TABLE scores(player TEXT, points INTEGER);
INSERT INTO scores VALUES ('Anna',90),('Petr',90),('Eva',70);""",
'sales': """CREATE TABLE sales(id INTEGER, product TEXT, status TEXT, amount INTEGER, ordered_at TIMESTAMP, coupon TEXT);
INSERT INTO sales VALUES (1,'Blue mug','paid',120,'2024-03-01 09:00','SPRING'),(2,'blue cap','paid',80,'2024-03-31 18:30',NULL),(3,'Red pen','new',200,'2024-04-01 10:00',NULL),(4,'Red cup','cancelled',50,'2024-04-02 11:00','SPRING');""",
'customers': """CREATE TABLE customers(id INTEGER, name TEXT);
INSERT INTO customers VALUES (1,'Anna'),(2,'Petr'),(3,'Eva');""",
'orders': """CREATE TABLE orders(order_id INTEGER, cust_id INTEGER, status TEXT);
INSERT INTO orders VALUES (10,1,'paid'),(11,1,'new'),(12,2,'new'),(13,9,'paid');""",
'workers': """CREATE TABLE workers(id INTEGER, name TEXT, dept TEXT, salary INTEGER);
INSERT INTO workers VALUES (1,'Anna','HR',50000),(2,'Petr','HR',60000),(3,'Eva','IT',80000),(4,'Jan','IT',60000),(5,'Tom','IT',40000);""",
'team': """CREATE TABLE team(id INTEGER, name TEXT, dept TEXT, salary INTEGER);
INSERT INTO team VALUES (1,'Anna','HR',50000),(2,'Petr','HR',60000),(3,'Eva','IT',80000),(4,'Jan','IT',60000),(5,'Tom','IT',60000);""",
'sizes': """CREATE TABLE sizes(size TEXT);
INSERT INTO sizes VALUES ('S'),('M');""",
'colors': """CREATE TABLE colors(color TEXT);
INSERT INTO colors VALUES ('red'),('blue');""",
'nums': """CREATE TABLE nums(id INTEGER, number INTEGER);
INSERT INTO nums VALUES (1,2),(2,7),(3,3);""",
'order_items': """CREATE TABLE order_items(order_id INTEGER, product TEXT);
INSERT INTO order_items VALUES (1,'Mug'),(1,'Pen');""",
'payments': """CREATE TABLE payments(order_id INTEGER, amount INTEGER);
INSERT INTO payments VALUES (1,100),(1,50);""",
'clients': """CREATE TABLE clients(id INTEGER, name TEXT, referred_by INTEGER);
INSERT INTO clients VALUES (1,'Anna',NULL),(2,'Petr',1),(3,'Eva',1),(4,'Jan',NULL);""",
'purchases': """CREATE TABLE purchases(order_id INTEGER, client_id INTEGER, amount INTEGER);
INSERT INTO purchases VALUES (10,1,120),(11,1,80),(12,2,200);""",
'addresses': """CREATE TABLE addresses(name TEXT, old_city TEXT, new_city TEXT);
INSERT INTO addresses VALUES ('Anna','Praha','Brno'),('Petr','Brno','Brno'),('Eva',NULL,'Brno'),('Jan',NULL,NULL);""",
'pay': """CREATE TABLE pay(name TEXT, salary INTEGER, bonus INTEGER);
INSERT INTO pay VALUES ('Anna',100,10),('Petr',200,NULL);""",
'orders_2023': """CREATE TABLE orders_2023(cust_id INTEGER);
INSERT INTO orders_2023 VALUES (1),(2),(2),(3);""",
'orders_2024': """CREATE TABLE orders_2024(cust_id INTEGER);
INSERT INTO orders_2024 VALUES (2),(3),(4);""",
'emps': """CREATE TABLE emps(id INTEGER, name TEXT, salary INTEGER, bonus INTEGER, age TEXT);
INSERT INTO emps VALUES (1,'Anna',50000,5000,'9'),(2,'Petr',80000,NULL,'40'),(3,'Eva',120000,0,'52');""",
'contacts': """CREATE TABLE contacts(id INTEGER, first_name TEXT, last_name TEXT, email TEXT, phone TEXT, device TEXT);
INSERT INTO contacts VALUES (1,'Anna','Novak','anna@mail.cz','777111222','Smart Phone'),(2,'Petr',NULL,'petr@firma.cz','602333444','smart phone'),(3,'  Eva ','Dvorak','eva.mail',NULL,'Tablet');""",
'deliveries': """CREATE TABLE deliveries(id INTEGER, order_date TIMESTAMP, shipped DATE, delivered DATE);
INSERT INTO deliveries VALUES (1,'2024-01-31 10:00','2024-02-01','2024-02-03'),(2,'2024-01-15 16:45','2024-01-16','2024-01-23'),(3,'2024-03-03 08:30','2024-03-04','2024-03-05');""",
'cust_orders': """CREATE TABLE cust_orders(cust_id INTEGER, order_date DATE);
INSERT INTO cust_orders VALUES (1,'2024-01-05'),(1,'2024-02-10'),(1,'2024-02-20'),(2,'2024-03-01');""",
}

# foreign keys, for the Schema panel and the Diagram
REFS = {('orders', 'cust_id'): '→ customers.id', ('purchases', 'client_id'): '→ clients.id', ('clients', 'referred_by'): '→ clients.id'}

NOTES = [
    'The sample tables of the Guide. Any example from the Guide runs here as printed.',
    'Nothing is saved: the tables are back to normal after every Run. To test a change, run it together with a SELECT, e.g. <code>UPDATE staff SET salary = 0; SELECT * FROM staff;</code>',
]

def columns(table):
    body = re.match(r'CREATE TABLE \w+\((.*?)\);', TABLES[table]).group(1)
    return [dict(zip(('c', 't'), re.split(r' ', c.strip(), maxsplit=1))) for c in re.split(r',\s*(?![^(]*\))', body)]

def schema():
    out = []
    for section, tables in SECTIONS:
        for t in tables:
            out.append(dict(table=t, about=section, cols=[dict(col, n=REFS.get((t, col['c']), '')) for col in columns(t)]))
    return out

listed = [t for _, ts in SECTIONS for t in ts]
assert sorted(listed) == sorted(TABLES), set(listed) ^ set(TABLES)

data = dict(id='play', name='Playground', play=True, tagline='The sample tables of the Guide, free SQL, no grading',
            sql='\n'.join(TABLES[t] for t in listed), schema=schema(), notes=NOTES,
            questions=[dict(t='Free SQL', d='Easy', g='Playground', k='play', p='Try your own SQL on the sample tables of the Guide. Nothing is saved or graded.',
                            s='SELECT * FROM staff;', h='', o=False)])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'play.js')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('export default ' + json.dumps(data, ensure_ascii=False) + ';\n')
print('play', len(listed), 'tables', os.path.getsize(out), 'bytes')
