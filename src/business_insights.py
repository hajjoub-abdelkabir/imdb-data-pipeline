import os
import mysql.connector
import pandas as pd


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_business_insights():
    """Business analytics that answer important business questions"""
    conn = mysql.connector.connect(
        host=require_env("MYSQL_HOST"),
        user=require_env("MYSQL_USER"),
        password=require_env("MYSQL_PASSWORD"),
        database=require_env("MYSQL_DATABASE")
    )
    cursor = conn.cursor()
    
    print("🎬 Business Insights Analysis")
    print("="*50)
    
    # 1. What are the most common genres?
    print("\n1. 🎯 Most Popular Genres:")
    cursor.execute("""
        SELECT g.name, COUNT(*) as movie_count
        FROM genres g
        JOIN movie_genres mg ON g.genre_id = mg.genre_id
        GROUP BY g.name
        ORDER BY movie_count DESC
        LIMIT 10
    """)
    for i, (genre, count) in enumerate(cursor.fetchall(), 1):
        print(f"   {i}. {genre}: {count:,} movies")
    
    # 2. What are the best years for movies?
    print("\n2. 📅 Best Years for Movies (by rating):")
    cursor.execute("""
        SELECT m.startYear, ROUND(AVG(r.averageRating), 2) as avg_rating
        FROM movies m
        JOIN ratings r ON m.tconst = r.tconst
        WHERE m.startYear BETWEEN 2000 AND 2023
        GROUP BY m.startYear
        HAVING COUNT(*) > 1000
        ORDER BY avg_rating DESC
        LIMIT 5
    """)
    for year, rating in cursor.fetchall():
        print(f"   {year}: {rating}/10 average rating")
    
    # 3. Is there a relationship between movie duration and rating?
    print("\n3. ⏱️ Runtime vs Rating Analysis:")
    cursor.execute("""
        SELECT 
            CASE 
                WHEN runtimeMinutes < 60 THEN 'Short (<1h)'
                WHEN runtimeMinutes < 120 THEN 'Medium (1-2h)'
                WHEN runtimeMinutes < 180 THEN 'Long (2-3h)'
                ELSE 'Very Long (>3h)'
            END as runtime_category,
            ROUND(AVG(averageRating), 2) as avg_rating,
            COUNT(*) as movie_count
        FROM movies m
        JOIN ratings r ON m.tconst = r.tconst
        WHERE runtimeMinutes IS NOT NULL AND averageRating IS NOT NULL
        GROUP BY runtime_category
        ORDER BY avg_rating DESC
    """)
    for category, rating, count in cursor.fetchall():
        print(f"   {category}: {rating}/10 ({count:,} movies)")
    
    # 4. What are the best genre combinations?
    print("\n4. 🔥 Top Genre Combinations:")
    cursor.execute("""
        SELECT g1.name, g2.name, COUNT(*) as combination_count
        FROM movie_genres mg1
        JOIN movie_genres mg2 ON mg1.movie_id = mg2.movie_id AND mg1.genre_id < mg2.genre_id
        JOIN genres g1 ON mg1.genre_id = g1.genre_id
        JOIN genres g2 ON mg2.genre_id = g2.genre_id
        GROUP BY g1.name, g2.name
        ORDER BY combination_count DESC
        LIMIT 5
    """)
    for genre1, genre2, count in cursor.fetchall():
        print(f"   {genre1} + {genre2}: {count:,} movies")
    
    # 5. Which genres have the highest ratings?
    print("\n5. ⭐ Highest Rated Genres:")
    cursor.execute("""
        SELECT g.name, ROUND(AVG(r.averageRating), 2) as avg_rating
        FROM genres g
        JOIN movie_genres mg ON g.genre_id = mg.genre_id
        JOIN movies m ON mg.movie_id = m.tconst
        JOIN ratings r ON m.tconst = r.tconst
        GROUP BY g.name
        HAVING COUNT(*) > 1000
        ORDER BY avg_rating DESC
        LIMIT 5
    """)
    for genre, rating in cursor.fetchall():
        print(f"   {genre}: {rating}/10 average rating")
    
    conn.close()
    print("\n" + "="*50)
    print("✅ Business insights completed!")
    print("="*50)

if __name__ == "__main__":
    get_business_insights()
