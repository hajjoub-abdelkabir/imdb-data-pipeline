import os
import mysql.connector
from collections import defaultdict


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def etl_genres():
    # 1. Connect to the database
    conn = mysql.connector.connect(
        host=require_env("MYSQL_HOST"),
        user=require_env("MYSQL_USER"),
        password=require_env("MYSQL_PASSWORD"),
        database=require_env("MYSQL_DATABASE"),
        buffered=True
    )
    cursor = conn.cursor()

    print("🚀 ETL job started for genres")

    # ✅ Performance optimization: Disable temporary checks
    cursor.execute("SET autocommit = 0;")
    cursor.execute("SET unique_checks = 0;")
    cursor.execute("SET foreign_key_checks = 0;")

    # ✅ Create tables if they don't exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS genres (
            genre_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) UNIQUE NOT NULL
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movie_genres (
            movie_id VARCHAR(20),
            genre_id INT,
            PRIMARY KEY (movie_id, genre_id),
            FOREIGN KEY (movie_id) REFERENCES movies(tconst),
            FOREIGN KEY (genre_id) REFERENCES genres(genre_id)
        )
    """)
    conn.commit()
    print("✅ Created genres tables if not exists")

    # 2. Fetch all movies at once
    cursor.execute("SELECT tconst, genres FROM movies WHERE genres IS NOT NULL AND genres != '\\\\N'")
    movies = cursor.fetchall()
    print(f"🎬 Retrieved {len(movies)} movies with genres")

    # 3. Fetch all existing genres
    cursor.execute("SELECT genre_id, name FROM genres")
    genre_map = {name: genre_id for genre_id, name in cursor.fetchall()}
    print(f"📊 Found {len(genre_map)} genres in database")

    # 4. Process each movie and add relationships
    batch_size = 50000
    processed = 0
    relations = []
    new_genres = set()

    # First: Collect all unique genres
    print("🔍 Collecting unique genres...")
    for movie_id, genres_str in movies:
        if genres_str and genres_str != "\\\\N":
            for genre in genres_str.split(","):
                genre = genre.strip()
                if genre and genre != "\\\\N":
                    if genre not in genre_map:
                        new_genres.add(genre)

    # Insert new genres
    if new_genres:
        print(f"➕ Adding {len(new_genres)} new genres")
        cursor.executemany(
            "INSERT IGNORE INTO genres (name) VALUES (%s)",
            [(genre,) for genre in new_genres]
        )
        conn.commit()
        
        # Update genre_map
        cursor.execute("SELECT genre_id, name FROM genres")
        genre_map = {name: genre_id for genre_id, name in cursor.fetchall()}

    # Second: Create relationships
    print("🔗 Creating movie-genre relations...")
    for i, (movie_id, genres_str) in enumerate(movies):
        if genres_str and genres_str != "\\\\N":
            for genre in genres_str.split(","):
                genre = genre.strip()
                if genre and genre != "\\\\N" and genre in genre_map:
                    relations.append((movie_id, genre_map[genre]))
        
        if (i + 1) % batch_size == 0 or (i + 1) == len(movies):
            if relations:
                try:
                    cursor.executemany(
                        "INSERT IGNORE INTO movie_genres (movie_id, genre_id) VALUES (%s, %s)",
                        relations
                    )
                    processed += len(relations)
                    print(f"🔗 Inserted {len(relations)} relations (Total: {processed})")
                    relations = []
                    if (i + 1) % 200000 == 0:  # Commit every 200000 rows
                        conn.commit()
                except Exception as e:
                    print(f"❌ Error inserting batch: {e}")
                    conn.rollback()

    # ✅ Final commit and re-enable checks
    conn.commit()
    cursor.execute("SET unique_checks = 1;")
    cursor.execute("SET foreign_key_checks = 1;")
    cursor.execute("SET autocommit = 1;")

    # 5. Final statistics
    cursor.execute("SELECT COUNT(*) FROM movie_genres")
    total_relations = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM genres")
    total_genres = cursor.fetchone()[0]
    
    print(f"📊 Total genres: {total_genres}")
    print(f"📊 Total relations created: {total_relations}")
    print("✅ ETL job finished successfully!")

    cursor.close()
    conn.close()

if __name__ == "__main__":
    etl_genres()
