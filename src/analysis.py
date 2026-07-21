import os
import mysql.connector
import matplotlib.pyplot as plt
import pandas as pd
from collections import Counter


def require_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def create_connection():
    """Create a database connection"""
    return mysql.connector.connect(
        host=require_env("MYSQL_HOST"),
        user=require_env("MYSQL_USER"),
        password=require_env("MYSQL_PASSWORD"),
        database=require_env("MYSQL_DATABASE")
    )

def plot_genre_distribution():
    """Plot genre distribution chart"""
    conn = create_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT g.name, COUNT(mg.movie_id) as movie_count 
        FROM genres g 
        LEFT JOIN movie_genres mg ON g.genre_id = mg.genre_id 
        GROUP BY g.name 
        ORDER BY movie_count DESC
    """)
    
    data = cursor.fetchall()
    genres = [item[0] for item in data]
    counts = [item[1] for item in data]
    
    plt.figure(figsize=(12, 8))
    plt.barh(genres, counts)
    plt.xlabel('Number of Movies')
    plt.title('Movie Distribution by Genre')
    plt.tight_layout()
    plt.savefig('/app/src/genre_distribution.png')
    plt.close()
    
    print("✅ Genre distribution chart saved!")
    conn.close()

def plot_top_rated_movies():
    """Plot chart for top rated movies"""
    conn = create_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT m.primaryTitle, r.averageRating, r.numVotes
        FROM movies m
        JOIN ratings r ON m.tconst = r.tconst
        WHERE r.numVotes > 10000
        ORDER BY r.averageRating DESC
        LIMIT 10
    """)
    
    data = cursor.fetchall()
    movies = [item[0][:20] + '...' if len(item[0]) > 20 else item[0] for item in data]
    ratings = [item[1] for item in data]
    
    plt.figure(figsize=(12, 8))
    plt.barh(movies, ratings)
    plt.xlabel('Rating')
    plt.title('Top 10 Highest Rated Movies (min. 10k votes)')
    plt.tight_layout()
    plt.savefig('/app/src/top_rated_movies.png')
    plt.close()
    
    print("✅ Top rated movies chart saved!")
    conn.close()

def get_basic_statistics():
    """Get basic data statistics"""
    conn = create_connection()
    cursor = conn.cursor()
    
    statistics = {}
    
    # Number of movies
    cursor.execute("SELECT COUNT(*) FROM movies")
    statistics['total_movies'] = cursor.fetchone()[0]
    
    # Number of ratings
    cursor.execute("SELECT COUNT(*) FROM ratings")
    statistics['total_ratings'] = cursor.fetchone()[0]
    
    # Average rating
    cursor.execute("SELECT AVG(averageRating) FROM ratings")
    statistics['avg_rating'] = round(cursor.fetchone()[0], 2)
    
    # Number of genres
    cursor.execute("SELECT COUNT(*) FROM genres")
    statistics['total_genres'] = cursor.fetchone()[0]
    
    conn.close()
    return statistics

def main():
    """Main function"""
    print("🎬 Starting Movie Data Analysis...")
    
    # Create charts
    plot_genre_distribution()
    plot_top_rated_movies()
    
    # Get statistics
    stats = get_basic_statistics()
    
    print("\n📊 Basic Statistics:")
    print(f"   Total Movies: {stats['total_movies']:,}")
    print(f"   Total Ratings: {stats['total_ratings']:,}")
    print(f"   Average Rating: {stats['avg_rating']}/10")
    print(f"   Total Genres: {stats['total_genres']}")
    
    print("\n✅ Analysis completed! Check the generated charts.")

if __name__ == "__main__":
    main()
