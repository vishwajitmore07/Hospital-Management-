import pymysql
import pymysql.cursors
from config import Config

def get_db_connection():
    """
    Creates and returns a PyMySQL database connection reading credentials from Config.
    Uses DictCursor so query results are returned as Python dictionaries.
    """
    return pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

def execute_query(sql, params=None, fetch_one=False, fetch_all=False, commit=False):
    """
    Helper function to safely execute parameterized SQL queries.
    Handles connection setup, execution, commit, rollback, and connection cleanup.
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(sql, params or ())
            result = None
            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            
            if commit:
                conn.commit()
                if not fetch_one and not fetch_all:
                    result = cursor.lastrowid
            return result
    except Exception as e:
        if conn and commit:
            conn.rollback()
        raise e
    finally:
        if conn:
            conn.close()
