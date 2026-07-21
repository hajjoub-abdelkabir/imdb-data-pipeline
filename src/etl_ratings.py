import os
import pandas as pd
import mysql.connector


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


# --- 1) Connect to MySQL ---
try:
    conn = mysql.connector.connect(
        host=require_env("MYSQL_HOST"),   # service name from docker-compose.yml
        user=require_env("MYSQL_USER"),
        password=require_env("MYSQL_PASSWORD"),
        database=require_env("MYSQL_DATABASE")
    )
    cursor = conn.cursor()
    print("Connected to MySQL ✅")
except mysql.connector.Error as e:
    print(f"Error connecting to MySQL: {e}")
    raise SystemExit(1)

# --- 2) Create ratings table if missing ---
cursor.execute("""
CREATE TABLE IF NOT EXISTS ratings (
    tconst VARCHAR(20) PRIMARY KEY,
    averageRating DECIMAL(3,1) NULL,
    numVotes INT NULL
);
""")
conn.commit()

# --- 3) Read & load in chunks ---
file_path = "/app/data/title.ratings.tsv"
chunksize = 50000

# Treat "\N" as missing automatically
reader = pd.read_csv(
    file_path,
    sep="\t",
    chunksize=chunksize,
    low_memory=False,
    na_values="\\N",
    dtype={"tconst": "string"}
)

insert_sql = """
INSERT INTO ratings (tconst, averageRating, numVotes)
VALUES (%s, %s, %s)
ON DUPLICATE KEY UPDATE
  averageRating = VALUES(averageRating),
  numVotes = VALUES(numVotes)
"""

total = 0
for chunk in reader:
    # ensure columns exist
    chunk = chunk[["tconst", "averageRating", "numVotes"]]

    # Convert NaN to None and cast types safely
    def to_row(r):
        t = None if pd.isna(r["tconst"]) else str(r["tconst"])
        ar = None if pd.isna(r["averageRating"]) else float(r["averageRating"])
        nv = None if pd.isna(r["numVotes"]) else int(r["numVotes"])
        return (t, ar, nv)

    rows = [to_row(r) for _, r in chunk.iterrows()]
    try:
        cursor.executemany(insert_sql, rows)
        conn.commit()
        total += len(rows)
        print(f"Inserted/updated {len(rows)} rows ✅ (total={total})")
    except Exception as e:
        print(f"Error inserting rows: {e}")
        conn.rollback()

cursor.close()
conn.close()
print("Ratings ETL finished 🚀")
