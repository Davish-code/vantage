import os, psycopg
from dotenv import load_dotenv
load_dotenv()
c=psycopg.connect(host=os.getenv("POSTGRES_HOST","localhost"),port=os.getenv("POSTGRES_PORT","5432"),dbname=os.getenv("POSTGRES_DB"),user=os.getenv("POSTGRES_USER"),password=os.getenv("POSTGRES_PASSWORD"))
print(c.execute("select postgis_version()").fetchone())
