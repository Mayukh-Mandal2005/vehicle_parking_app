from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt
from models.database import db
from models.models import User, ParkingLot, ParkingSpot, Reservation

# All admin routes will be prefixed with /api/admin
admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

def check_admin():
    # Small helper function to check if the current token has admin role
    #Returns (True, None) if admin,
    #        (False, response) if not admin.
    claims = get_jwt()
    role = claims.get("role")
    
    if role != "admin":
        return False, (jsonify({"message": "Admins only!"}), 403)
    return True, None

@admin_bp.route("/lots", methods=["POST"])
@jwt_required()
def create_parking_lot():
    # Admin only route to create a new parking lot with spots
    is_admin, response = check_admin()
    if not is_admin:
        return response  # this will be {"message": "Admins only"}, 403

    data = request.get_json()
    location = data.get("location")
    address = data.get("address")
    pincode = data.get("pincode")
    price_per_hour = data.get("price_per_hour")
    total_spots = data.get("total_spots")

    # Basic validation
    if not all([location, address, pincode, price_per_hour, total_spots]):
        return jsonify({"message": "Missing required fields"}), 400

    price_per_hour = float(price_per_hour)
    total_spots = int(total_spots)
    if price_per_hour <= 0 or total_spots <= 0:
        return jsonify({"message": "Price per hour and total spots must be positive values"}), 400

    # 1) Create first the ParkingLot entry
    lot = ParkingLot( location = location,
                      address = address,
                      pincode = pincode,
                      price_per_hour = price_per_hour,
                      total_spots = total_spots,
                    )
    db.session.add(lot)
    db.session.commit()  # now lot id is generated

    # 2) Auto-Create the ParkingSpot entries for this lot
    spots = []
    for i in range(1, total_spots + 1):
        spot = ParkingSpot( lot_id = lot.id,
                           spot_number = i,
                           status = "A"
        )
        db.session.add(spot)
        spots.append({"spot_number": i, "status": "A"})
    db.session.commit()
    
    return jsonify({
        "message": "Parking lot created successfully",
        "lot": {
            "id": lot.id,
            "location": lot.location,
            "address": lot.address,
            "pincode": lot.pincode,
            "price_per_hour": lot.price_per_hour,
            "total_spots": lot.total_spots
        },
        "spots_created": spots,
    }), 201

@admin_bp.route("/lots", methods=["GET"])
@jwt_required()
def list_parking_lots():
    # list all parking lots with their details - total spots, occupied spots, available spots for the admin
    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lots = ParkingLot.query.all()
    lot_list = []
    
    for lot in lots:
        total_spots = lot.total_spots
        occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="O").count()
        available_spots = total_spots - occupied_spots
        
        lot_list.append({
            "id": lot.id,
            "location": lot.location,
            "address": lot.address,
            "pincode": lot.pincode,
            "price_per_hour": lot.price_per_hour,
            "total_spots": total_spots,
            "occupied_spots": occupied_spots,
            "available_spots": available_spots
        })
        
    return jsonify(lot_list), 200

# edit lots
@admin_bp.route("/lots/<int:lot_id>", methods=["PUT"])
@jwt_required()
def edit_parking_lot(lot_id):
    # edit parking lot details - admin only, can change location, address, pincode, price_per_hour
    # can increase or decrease total_spots safely(if decreasing, must ensure not to go below occupied spots)
    
    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({"message": "Parking lot not found"}), 404
    
    data = request.get_json() or {}
    
    #Optional fields to update
    location = data.get("location")
    address = data.get("address")
    pincode = data.get("pincode")
    price_per_hour = data.get("price_per_hour")
    new_total_spots = data.get("total_spots")
    
    if location:
        lot.location = location
    if address:
        lot.address = address
    if pincode:
        lot.pincode = pincode
    if price_per_hour:
        price_per_hour = float(price_per_hour)
        if price_per_hour <= 0:
            return jsonify({"message": "Price per hour must be a positive value"}), 400
        lot.price_per_hour = price_per_hour
    
    if new_total_spots is not None:
        new_total_spots = int(new_total_spots)
        if new_total_spots <= 0:
            return jsonify({"message": "Total spots must be a positive value"}), 400
        
        old_total_spots = lot.total_spots
        
        if new_total_spots > old_total_spots:
            # add extra spots
            for i in range(old_total_spots + 1, new_total_spots + 1):
                spot = ParkingSpot( lot_id = lot.id,
                                   spot_number = i,
                                   status = "A"
                )
                db.session.add(spot)
                
        elif new_total_spots < old_total_spots:
            # remove spots safely
            occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="O").count()
            
            # can't go below occupied spots
            if new_total_spots < occupied_spots:
                return jsonify({"message": f"Cannot reduce total spots below occupied spots ({occupied_spots})"}), 400
            
            to_remove = old_total_spots - new_total_spots
            
            # Remove the highest numbered available spots first
            available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="A").order_by(ParkingSpot.spot_number.desc()).all()
            
            if len(available_spots) < to_remove:
                return jsonify({"message": "Not enough available spots to remove"}), 400
            
            for spot in available_spots:
                db.session.delete(spot)
        
        lot.total_spots = new_total_spots
        
    db.session.commit()
    
    return jsonify({"message": "Parking lot updated successfully",
                    "lot": {
                        "id" : lot.id,
                        "location": lot.location,
                        "address": lot.address,
                        "pincode": lot.pincode,
                        "price_per_hour": lot.price_per_hour,
                        "total_spots": lot.total_spots
                        },
                    }), 200

@admin_bp.route("/lots/<int:lot_id>", methods=["DELETE"])
@jwt_required()
def delete_parking_lot(lot_id):
    # Delete a parking lot - admin only, can only delete if no occupied spots exist
    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({"message": "Parking lot not found"}), 404
    
    #Check for occupied spots
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="O").count()
    if occupied_spots != 0:
        return jsonify({"message": "Cannot delete parking lot with occupied spots"}), 400
    
    #Delete all spots first
    ParkingSpot.query.filter_by(lot_id=lot.id).delete()
    db.session.delete(lot)
    db.session.commit()
    
    return jsonify({"message": "Parking lot deleted successfully"}), 200


@admin_bp.route("/lots/<int:lot_id>/spots", methods=["GET"])
@jwt_required()
def list_parking_spots(lot_id):
    #Return details of all parking spot in a lot - spot number and status
    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({"message": "Parking lot not found"}), 404
    
    spots = ParkingSpot.query.filter_by(lot_id=lot.id).order_by(ParkingSpot.spot_number).all()
    spot_list = []
    for s in spots:
        spot_list.append({
            "id": s.id,
            "spot_number": s.spot_number,
            "status": s.status
        })
    return jsonify({"lot" : {
                        "id" : lot.id,
                        "location": lot.location,
                        "address": lot.address,
                        "pincode": lot.pincode,
                        },
                    "spots": spot_list
                    }), 200


# Route to view all reservations
@admin_bp.route("/reservations", methods=["GET"])
@jwt_required()
def view_reservations():
    '''
    Admin only route to view all reservations(past + current)
    Includes user, lot, spot and reservation details
    '''

    is_admin, response = check_admin()
    if not is_admin:
        return response

    reservations = (
                Reservation.query
                .order_by(Reservation.start_time.desc())
                .all()
    )

    result = []
    for r in reservations:
        user = r.user
        spot = r.parking_spot
        lot = spot.parking_lot if spot else None

        # duration(actual) if both times present
        if r.start_time and r.end_time:
            seconds = (r.end_time - r.start_time).total_seconds()
            duration_hours = round(seconds / 3600, 2)
            duration_minutes = round(seconds / 60, 2)

            result.append(
                {
                    "reservation_id": r.id,
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                    },
                    "lot": {
                        "id": lot.id,
                        "location": lot.location,
                    },
                    "spot": {"id": spot.id, "spot_number": spot.spot_number},
                    "vehicle_type": r.vehicle_type,
                    "start_time": r.start_time.isoformat() if r.start_time else None,
                    "end_time": r.end_time.isoformat() if r.end_time else None,
                    "duration": {
                        "hours": duration_hours,
                        "minutes": duration_minutes,
                        "seconds": int(seconds),
                    },
                    "total_price": r.total_price,
                }
            )
    return jsonify(result), 200


# Route to view user details
@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def view_users():
    '''
    Admin only route to view all users details
    
    For each user, following details will be shown - 
        - basic info(id, username, email, created_at)
        - total reservations
        - completed reservations
        - total amount spent
        - active reservations(if any active, show reservation details)
        - last completed reservation details(if any completed, show reservation details)
    '''

    is_admin, response = check_admin()
    if not is_admin:
        return response

    users = User.query.filter(User.role != "admin").all()
    result = []

    for u in users:
        # all reservations of this user
        reservations = (
            Reservation.query
            .filter_by(user_id=u.id)
            .order_by(Reservation.start_time.desc())
            .all()
        )

        total_reservations = len(reservations)

        completed_reservations = [r for r in reservations if r.end_time is not None]
        total_completed = len(completed_reservations)
        total_amount_spent = 0.0
        for r in completed_reservations:
            if r.total_price is not None:
                total_amount_spent += r.total_price
        total_amount_spent = round(total_amount_spent, 2)
        
        # check for active reservation(end_time is None)
        active_reservation = None
        for r in reservations:
            if r.end_time is None:
                active_reservation = r
                break
        active_reservation_info = None
        if active_reservation is not None:
            spot = active_reservation.parking_spot
            lot = spot.parking_lot
            state = "reserved" if active_reservation.start_time is None else "occupied"
            
            active_reservation_info = {
                "reservation_id": active_reservation.id,
                "state": state,
                "lot": {
                    "id": lot.id,
                    "location": lot.location,
                },
                "spot": {
                    "id": spot.id,
                    "spot_number": spot.spot_number
                },
                "vehicle_type": active_reservation.vehicle_type,
                "start_time": active_reservation.start_time.isoformat() if active_reservation.start_time else None
            }
        
        # last completed reservation details
        last_completed_info = None
        if completed_reservations:
            last_completed = completed_reservations[0]  # already sorted desc by start_time
            spot = last_completed.parking_spot
            lot = spot.parking_lot
            
            last_completed_info = {
                "reservation_id": last_completed.id,
                "lot": {
                    "id": lot.id,
                    "location": lot.location,
                },
                "spot": {
                    "id": spot.id,
                    "spot_number": spot.spot_number
                },
                "vehicle_type": last_completed.vehicle_type,
                "start_time": last_completed.start_time.isoformat() if last_completed.start_time else None,
                "end_time": last_completed.end_time.isoformat() if last_completed.end_time else None,
                "total_price": last_completed.total_price
            }
            
        result.append({
            "user": {
                "id": u.id,
                "username": u.username,
                "email": u.email
            },
            "total_reservations": total_reservations,
            "completed_reservations": total_completed,
            "total_amount_spent": total_amount_spent,
            "current_active_reservation": active_reservation_info,
            "last_completed_reservation": last_completed_info
        })
    return jsonify(result), 200