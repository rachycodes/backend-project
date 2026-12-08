from sqlalchemy import inspect
from dreams_service import create_app
from dreams_service.extensions import db

app = create_app()

with app.app_context():
    inspector = inspect(db.engine)

    tables = inspector.get_table_names(schema="public")

    print("\nExisting Supabase tables:")

    for table in tables:
        print(f"\n📁 {table}")

        columns = inspector.get_columns(
            table,
            schema="public"
        )

        for column in columns:
            print(f"  - {column['name']}: {column['type']}")