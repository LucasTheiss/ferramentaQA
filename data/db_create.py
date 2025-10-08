import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

connection = psycopg2.connect(os.getenv("DATABASE_URL"))

cursor = connection.cursor()

with open('schema.sql', 'r') as f:
    cursor.execute(f.read())

connection.commit()
cursor.close()
connection.close()