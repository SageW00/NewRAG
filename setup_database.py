"""
Database Setup Script for RAG System
Creates PostgreSQL database and tables with pgvector extension
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import yaml
import sys
from colorama import init, Fore, Style

# Initialize colorama for Windows
init()

def load_config():
    """Load configuration from config.yaml"""
    try:
        with open('config.yaml', 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"{Fore.RED}Error: config.yaml not found!{Style.RESET_ALL}")
        sys.exit(1)

def create_database(config):
    """Create the RAG database if it doesn't exist"""
    db_config = config['database']

    # Connect to default 'postgres' database to create new database
    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_config['database'],)
        )

        if cursor.fetchone():
            print(f"{Fore.YELLOW}Database '{db_config['database']}' already exists.{Style.RESET_ALL}")
        else:
            cursor.execute(f"CREATE DATABASE {db_config['database']}")
            print(f"{Fore.GREEN}✓ Database '{db_config['database']}' created successfully.{Style.RESET_ALL}")

        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"{Fore.RED}Error creating database: {e}{Style.RESET_ALL}")
        sys.exit(1)

def setup_pgvector(config):
    """Enable pgvector extension and create tables"""
    db_config = config['database']

    try:
        # Connect to the RAG database
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database']
        )
        cursor = conn.cursor()

        # Enable pgvector extension
        print(f"{Fore.CYAN}Enabling pgvector extension...{Style.RESET_ALL}")
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.commit()
        print(f"{Fore.GREEN}✓ pgvector extension enabled.{Style.RESET_ALL}")

        # Create documents table
        print(f"{Fore.CYAN}Creating documents table...{Style.RESET_ALL}")
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {db_config['tables']['documents']} (
                id SERIAL PRIMARY KEY,
                filename VARCHAR(500) NOT NULL,
                filepath VARCHAR(1000) NOT NULL,
                course VARCHAR(200),
                content TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                total_chunks INTEGER NOT NULL,
                file_type VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata JSONB
            )
        """)
        conn.commit()
        print(f"{Fore.GREEN}✓ Documents table created.{Style.RESET_ALL}")

        # Create embeddings table with vector column
        embedding_dim = config['models']['embedding']['dimension']
        print(f"{Fore.CYAN}Creating embeddings table (dimension: {embedding_dim})...{Style.RESET_ALL}")
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {db_config['tables']['embeddings']} (
                id SERIAL PRIMARY KEY,
                document_id INTEGER REFERENCES {db_config['tables']['documents']}(id) ON DELETE CASCADE,
                embedding vector({embedding_dim}) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        print(f"{Fore.GREEN}✓ Embeddings table created.{Style.RESET_ALL}")

        # Create index for faster similarity search
        print(f"{Fore.CYAN}Creating vector index for similarity search...{Style.RESET_ALL}")
        try:
            cursor.execute(f"""
                CREATE INDEX IF NOT EXISTS embeddings_vector_idx
                ON {db_config['tables']['embeddings']}
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            """)
            conn.commit()
            print(f"{Fore.GREEN}✓ Vector index created.{Style.RESET_ALL}")
        except psycopg2.Error as e:
            # If not enough data for IVFFlat, skip index creation
            print(f"{Fore.YELLOW}Note: Vector index will be created automatically after enough data is inserted.{Style.RESET_ALL}")
            conn.rollback()

        # Create additional indexes for faster queries
        print(f"{Fore.CYAN}Creating additional indexes...{Style.RESET_ALL}")
        cursor.execute(f"""
            CREATE INDEX IF NOT EXISTS documents_course_idx
            ON {db_config['tables']['documents']}(course)
        """)
        cursor.execute(f"""
            CREATE INDEX IF NOT EXISTS documents_filepath_idx
            ON {db_config['tables']['documents']}(filepath)
        """)
        conn.commit()
        print(f"{Fore.GREEN}✓ Additional indexes created.{Style.RESET_ALL}")

        cursor.close()
        conn.close()

        print(f"\n{Fore.GREEN}{'='*50}")
        print(f"✓ Database setup completed successfully!")
        print(f"{'='*50}{Style.RESET_ALL}\n")

    except psycopg2.Error as e:
        print(f"{Fore.RED}Error setting up database: {e}{Style.RESET_ALL}")
        sys.exit(1)

def verify_setup(config):
    """Verify that tables were created successfully"""
    db_config = config['database']

    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database']
        )
        cursor = conn.cursor()

        print(f"{Fore.CYAN}Verifying database setup...{Style.RESET_ALL}")

        # Check if tables exist
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_name IN (%s, %s)
        """, (db_config['tables']['documents'], db_config['tables']['embeddings']))

        tables = cursor.fetchall()

        if len(tables) == 2:
            print(f"{Fore.GREEN}✓ All tables verified successfully.{Style.RESET_ALL}")

            # Get row counts
            cursor.execute(f"SELECT COUNT(*) FROM {db_config['tables']['documents']}")
            doc_count = cursor.fetchone()[0]

            cursor.execute(f"SELECT COUNT(*) FROM {db_config['tables']['embeddings']}")
            emb_count = cursor.fetchone()[0]

            print(f"\n{Fore.CYAN}Current database status:{Style.RESET_ALL}")
            print(f"  Documents: {doc_count}")
            print(f"  Embeddings: {emb_count}")
        else:
            print(f"{Fore.RED}Error: Not all tables were created.{Style.RESET_ALL}")

        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"{Fore.RED}Error verifying setup: {e}{Style.RESET_ALL}")

def main():
    print(f"\n{Fore.CYAN}{'='*50}")
    print("RAG System - Database Setup")
    print(f"{'='*50}{Style.RESET_ALL}\n")

    # Load configuration
    config = load_config()

    # Create database
    create_database(config)

    # Setup pgvector and tables
    setup_pgvector(config)

    # Verify setup
    verify_setup(config)

    print(f"\n{Fore.GREEN}Setup complete! You can now run embed_courses.py to generate embeddings.{Style.RESET_ALL}\n")

if __name__ == "__main__":
    main()
