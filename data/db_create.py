import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv()

SCHEMA = Path(__file__).with_name('schema.sql')

connection = psycopg2.connect(os.getenv("DATABASE_URL"))
cursor = connection.cursor()

cursor.execute(SCHEMA.read_text(encoding='utf-8'))

connection.commit()
cursor.close()
connection.close()
