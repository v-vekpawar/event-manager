"""
Database initialization and migration script
Handles both fresh database creation and updates to existing databases
"""
from app import create_app, db
from app.models import User, Event, Lead, UserInterest

app = create_app()

def init_database():
    """Initialize database - creates all tables"""
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("✅ Database tables created successfully.")
        print("   - Users")
        print("   - Events")
        print("   - Leads")
        print("   - UserInterest")

def migrate_database():
    """Migrate existing database - adds new tables/columns without dropping data"""
    with app.app_context():
        print("🔄 Starting database migration...")
        
        # Create all tables (will skip existing ones)
        db.create_all()
        print("✓ Ensured all tables exist (UserInterest, etc.)")
        
        # Update existing users with default role if needed
        users = User.query.all()
        updated_count = 0
        
        for user in users:
            # Check if user has role attribute and set default if missing
            if not hasattr(user, 'role') or user.role is None:
                user.role = 'user'
                updated_count += 1
        
        if updated_count > 0:
            db.session.commit()
            print(f"✓ Updated {updated_count} existing users with default 'user' role")
        else:
            print("✓ All users already have roles assigned")
        
        # Make first user admin if there are users
        if users:
            first_user = users[0]
            if first_user.role != 'admin':
                first_user.role = 'admin'
                db.session.commit()
                print(f"✓ Made {first_user.email} an admin")
            else:
                print(f"✓ {first_user.email} is already an admin")
        
        print("\n✅ Migration complete!")
        print("\nNew features available:")
        print("   - User roles (admin/user)")
        print("   - Interest tracking (UserInterest table)")
        print("   - Personalized dashboard")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--migrate':
        # Run migration (keeps existing data)
        migrate_database()
    else:
        # Default: fresh init (drops all tables)
        print("⚠️  WARNING: This will DELETE all existing data!")
        print("   To migrate existing database instead, use: python init_db.py --migrate")
        response = input("\nContinue with fresh initialization? (yes/no): ")
        
        if response.lower() == 'yes':
            init_database()
        else:
            print("Cancelled. Use 'python init_db.py --migrate' to migrate existing database.")
