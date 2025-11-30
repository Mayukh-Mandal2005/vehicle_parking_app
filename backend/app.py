from flask import Flask
from flask_jwt_extended import JWTManager
from models.database import db
from models.models import User, ParkingLot, ParkingSpot, Reservation
from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp

def create_app():
    app = Flask(__name__)

    # db configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vehicleparking.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.secret_key = 'vehicle123'
    
    app.config["JWT_SECRET_KEY"] = "jwtkey123"
    jwt = JWTManager(app)
    
    db.init_app(app)

    @app.route('/api/testing')
    def testing():
        return {"status": "ok"}, 200

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    return app

app = create_app()

def admin_setup():
    with app.app_context():
        db.create_all()

        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(role='admin', username='admin',email ='admin@user.com', password='admin@123', fullname='Admin User', address='Admin Address', pincode='123456', phone='9876543210')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created with username: 'admin' and password: 'admin@123'")
        else:
            print("Admin user already exists.")

if __name__ == '__main__':
    admin_setup()
    app.run(debug=True)
