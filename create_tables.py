# create_tables.py
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from database.postgres import db_manager
from database.models import Base
import os
from dotenv import load_dotenv

load_dotenv()

def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    try:
        # Get connection parameters
        host = os.getenv('POSTGRES_HOST', 'localhost')
        port = os.getenv('POSTGRES_PORT', '5432')
        user = os.getenv('POSTGRES_USER', 'admin')
        password = os.getenv('POSTGRES_PASSWORD', 'password')
        dbname = os.getenv('POSTGRES_DB', 'knowledge_db')
        
        # Connect to default postgres database
        conn = psycopg2.connect(
            host=host,
            port=port,
            dbname='postgres',
            user=user,
            password=password
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (dbname,))
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute(f"CREATE DATABASE {dbname}")
            print(f"✅ Database '{dbname}' created successfully!")
        else:
            print(f"✅ Database '{dbname}' already exists.")
        
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Failed to create database: {e}")
        return False

def create_tables():
    """Create all database tables"""
    try:
        # Connect to the database
        if not db_manager.engine:
            db_manager.connect()
        
        # Create all tables
        Base.metadata.create_all(bind=db_manager.engine)
        print("✅ All database tables created successfully!")
        
        # List all tables created
        from sqlalchemy import inspect
        inspector = inspect(db_manager.engine)
        tables = inspector.get_table_names()
        
        if tables:
            print(f"\n📋 Tables in database:")
            for table in sorted(tables):
                # Get row count
                from sqlalchemy import text
                with db_manager.engine.connect() as conn:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                print(f"   • {table}: {count} rows")
        else:
            print("\n⚠️ No tables created!")
            
    except Exception as e:
        print(f"❌ Failed to create tables: {e}")
        raise

def verify_tables():
    """Verify all required tables exist"""
    required_tables = [
        'documents', 
        'document_versions', 
        'topics', 
        'document_topics', 
        'search_history', 
        'knowledge_relationships'
    ]
    
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(db_manager.engine)
        existing_tables = inspector.get_table_names()
        
        print("\n🔍 Verifying tables...")
        all_exist = True
        
        for table in required_tables:
            if table in existing_tables:
                # Get row count
                with db_manager.engine.connect() as conn:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                print(f"   ✅ {table}: {count} rows")
            else:
                print(f"   ❌ {table}: MISSING")
                all_exist = False
        
        return all_exist
        
    except Exception as e:
        print(f"❌ Failed to verify tables: {e}")
        return False

def reset_database():
    """Reset database (drop all tables and recreate)"""
    try:
        confirm = input("\n⚠️  This will DELETE ALL DATA! Type 'RESET' to confirm: ")
        if confirm != 'RESET':
            print("❌ Reset cancelled.")
            return False
        
        print("\n🗑️  Dropping all tables...")
        Base.metadata.drop_all(bind=db_manager.engine)
        print("✅ All tables dropped.")
        
        print("\n🏗️  Recreating tables...")
        Base.metadata.create_all(bind=db_manager.engine)
        print("✅ All tables recreated.")
        
        return True
    except Exception as e:
        print(f"❌ Failed to reset database: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🗄️  KNOWLEDGE SYSTEM - DATABASE SETUP")
    print("=" * 60)
    
    # Step 1: Create database if needed
    print("\n📦 Step 1: Creating database...")
    create_database_if_not_exists()
    
    # Step 2: Create tables
    print("\n📦 Step 2: Creating tables...")
    create_tables()
    
    # Step 3: Verify tables
    print("\n📦 Step 3: Verifying tables...")
    if verify_tables():
        print("\n✅ Database setup complete!")
    else:
        print("\n⚠️ Some tables are missing. Trying to create them again...")
        create_tables()
        verify_tables()
    
    print("\n" + "=" * 60)
    print("✅ DATABASE READY!")
    print("=" * 60)
    print("\n🚀 Next steps:")
    print("   1. Start the server:  uvicorn main:app --reload")
    print("   2. Run the client:    python terminal_client.py")
    print("\n🔄 To reset database:  python create_tables.py --reset")
    print("=" * 60)