from flask import Flask
from models.database import db
from models.models import User, ParkingLot, ParkingSpot, Reservation

def create_app():
    app = Flask(__name__)
    
    #db configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vehicleparking.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.secret_key = 'vehicle123'
    
    db.init_app(app)
    
    @app.route('/testing')
    def testing():
        return {"status": "ok"}, 200
    
    return app

app = create_app()

def admin_setup():
    with app.app_context():
        db.create_all()

        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(role='admin', username='admin',email ='admin@user.com', password='admin@123')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created with username: 'admin' and password: 'admin@123'")
        else:
            print("Admin user already exists.")

if __name__ == '__main__':
    admin_setup()
    app.run(debug=True)
