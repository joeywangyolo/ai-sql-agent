import sqlite3

conn = sqlite3.connect("test.db")
cur = conn.cursor()

# cur.execute("DROP TABLE IF EXISTS customers")
# # 建立新表格
# cur.execute("""
#     CREATE TABLE customers (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         name TEXT,
#         email TEXT,
#         age INTEGER,
#         gender INTEGER
#     )
# """)

# test_data = [
#     ('Alice', 'alice@example.com', 25, 2),
#     ('Bob', None, 30, 1),
#     ('Coco', 'alice@example.com', 22, 2),
#     ('Robrt', None, 45, 1),
# ]

# cur.executemany("INSERT INTO customers (name, email, age, gender) VALUES (?, ?, ?, ?)", test_data)

cur.execute("SELECT * FROM customers")
rows = cur.fetchall()
conn.commit()
print("📊 Customers 表內容：")
for row in rows:
    print(row)

conn.close()