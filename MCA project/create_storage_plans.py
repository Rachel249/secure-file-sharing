from app import create_app
from extensions import db
from models.storage_plan import StoragePlan

def create_default_storage_plans():
    app = create_app()
    with app.app_context():
        with app.app_context():
            # Delete existing plans
            db.session.query(StoragePlan).delete()
            db.session.commit()

            print("Creating default storage plans...")
            plan1 = StoragePlan(name='Basic', price=10.00, storage_limit_gb=50, duration_days=30)
            plan2 = StoragePlan(name='Standard', price=20.00, storage_limit_gb=200, duration_days=30)
            plan3 = StoragePlan(name='Premium', price=50.00, storage_limit_gb=1000, duration_days=30)

            db.session.add_all([plan1, plan2, plan3])
            db.session.commit()
            print("Default storage plans created.")

if __name__ == '__main__':
    create_default_storage_plans()