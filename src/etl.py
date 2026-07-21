import os
import pandas as pd
import mysql.connector


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


# ---------------------------
# 1. Connect to MySQL
# ---------------------------
try:
    conn = mysql.connector.connect(
        host=require_env("MYSQL_HOST"),   # Service name in docker-compose.yml
        user=require_env("MYSQL_USER"),
        password=require_env("MYSQL_PASSWORD"),
        database=require_env("MYSQL_DATABASE")
    )
    cursor = conn.cursor()
    print("Connected to MySQL ✅")
except mysql.connector.Error as e:
    print(f"Error connecting to MySQL: {e}")
    exit(1)

# ---------------------------
# 2. Create table if not exists
# ---------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS movies (
    tconst VARCHAR(20) PRIMARY KEY,
    titleType VARCHAR(50),
    primaryTitle TEXT,
    originalTitle TEXT,
    isAdult TINYINT(1) NULL,
    startYear INT NULL,
    endYear INT NULL,
    runtimeMinutes INT NULL,
    genres VARCHAR(200)
);
""")
conn.commit()

# ---------------------------
# 3. Data cleaning function
# ---------------------------
def clean_row(row):
    cleaned = []
    for i, x in enumerate(row):
        if pd.isna(x) or str(x) == "\\N":
            cleaned.append(None)
        else:
            if i == 4:  # Column 4 = isAdult
                try:
                    val = int(x)
                    cleaned.append(1 if val == 1 else 0)
                except:
                    cleaned.append(0)
            else:
                cleaned.append(x)
    return cleaned

# ---------------------------
# 4. Read data chunk by chunk
# ---------------------------
file_path = "/app/data/title.basics.tsv"
chunksize = 10000

for chunk in pd.read_csv(file_path, sep="\t", chunksize=chunksize, low_memory=False):
    rows = [clean_row(row) for row in chunk.values.tolist()]

    # INSERT IGNORE to ignore duplicate keys
    sql = """
    INSERT IGNORE INTO movies
    (tconst, titleType, primaryTitle, originalTitle, isAdult, startYear, endYear, runtimeMinutes, genres)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    try:
        cursor.executemany(sql, rows)
        conn.commit()
        print(f"Inserted {len(rows)} rows ✅")
    except Exception as e:
        print(f"Error inserting rows: {e}")
        conn.rollback()

# ---------------------------
# 5. Close connection
# ---------------------------
cursor.close()
conn.close()
print("ETL job finished 🚀")
