from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from models.database import db
from models.models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    fullname = data.get('fullname')
    address = data.get('address')
    pincode = data.get('pincode')
    phone = data.get('phone')
    
    if not username or not email or not password or not fullname or not address or not pincode or not phone:
        return jsonify({"message": "Missing details. Please fill all the fields."}), 400

    existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
    if existing_user:
        return jsonify({"message": "User with this username or email already exists"}), 409

    new_user = User(role="user", username=username, email=email, password=password, fullname=fullname, address=address, pincode=pincode, phone=phone)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"message": "Missing username or password"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or user.password != password:
        return jsonify({"message": "Invalid credentials"}), 401

    # create JWT token with user id and role
    additional_claims = {"role": user.role}
    access_token = create_access_token(
        identity=str(user.id), additional_claims=additional_claims
    )

    return (
        jsonify(
            {
                "access_token": access_token,
                "user": {"id": user.id, "username": user.username, "role": user.role},
            }
        ),
        200,
    )


@auth_bp.route('/whoami', methods=['GET'])
@jwt_required()
# Return identity of the currently authenticated user using the JWT token
def whoami():
    user_id = get_jwt_identity()        #identity we set while creating
    user = User.query.get(user_id)
    if not user:
        return jsonify({"message": "User not found"}), 404

    return (
        jsonify(
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role,
            }
        ),
        200,
    )


@auth_bp.route("/admin-check", methods=["GET"])
@jwt_required()
def admin_check():
    claims = get_jwt()   # full JWT payload (including our "role")
    role = claims.get("role")

    if role != "admin":
        return jsonify({"message": "Admins only"}), 403

    return jsonify({"message": "Welcome, admin!"}), 200
