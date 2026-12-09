import os, psycopg2

url = os.environ["DATABASE_URL"].replace("+psycopg2", "")
conn = psycopg2.connect(url)
cur = conn.cursor()
cur.execute("""
    SELECT column_name, data_type, is_nullable, column_default
    FROM information_schema.columns
    WHERE table_schema = 'public' AND table_name = 'recognition_results'
    ORDER BY ordinal_position
""")
for col in cur.fetchall():
    print(col)
cur.close()
conn.close()
