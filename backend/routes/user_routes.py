import math
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime, timezone
from models.database import db
from models.models import User, Reservation, ParkingSpot, ParkingLot
from cache_utils import cache_get_json, cache_set_json, cache_delete

user_bp = Blueprint("user_routes", __name__, url_prefix="/api/user")

def check_user():
    # Small helper function to check if the current token has user role
    # Returns (True, user_id,None) if user,
    #         (False, None, response) if not user.
    claims = get_jwt()
    role = claims.get("role")
    user_id = int(get_jwt_identity())
    
    if role != "user":
        return False, None, (jsonify({"message": "Users only!"}), 403)
    return True, user_id, None

# 1) Route to view available parking spots in a lot
@user_bp.route("/lots", methods=["GET"])
@jwt_required()
def view_parking_lots():
    # User only route to view all parking lots with total and available spots

    is_user, user_id, response = check_user()
    if not is_user:
        return response  # this will be {"message": "Users only"}, 403

    CACHE_KEY = "user:lots:list"

    # 1) Trying Cache first
    cached = cache_get_json(CACHE_KEY)
    if cached is not None:
        print("DEBUG: /api/user/lots -> CACHE HIT")
        return jsonify(cached), 200
    print("DEBUG: /api/user/lots -> CACHE MISS")
    
    # 2) If cache miss, fetch from DB
    lots = ParkingLot.query.all()
    result = []

    for lot in lots:
        total_spots = lot.total_spots
        available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').count()

        lot_info = {
            "id": lot.id,
            "location": lot.location,
            "address": lot.address,
            "pincode": lot.pincode,
            "price_per_hour": lot.price_per_hour,
            "total_spots": total_spots,
            "available_spots": available_spots
        }
        result.append(lot_info)

    # 3) Store in cache for future requests
    cache_set_json(CACHE_KEY, result, expire_seconds=60)  # cache for 1 minute

    return jsonify(result), 200


# 2) Route to reserve first available spot in a lot
@user_bp.route("/lots/<int:lot_id>/reserve", methods=["POST"])
@jwt_required()
def reserve_parking_spot(lot_id):
    # Automatically reserve the first available spot in the specified lot for the user
    '''
    Steps:
    1) Check if user
    2) Ensure lot exists
    3) Find first available spot in that lot
    4) Create Reservation entry(start_time = now, end_time = null)
    5) Set spot status to 'R'
    '''

    is_user, user_id, response = check_user()
    if not is_user: 
        return response

    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({"message": "Parking lot not found"}), 404

    # Find first available spot(smallest number)
    free_spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').order_by(ParkingSpot.spot_number).first()
    if not free_spot:
        return jsonify({"message": "No available parking spots in this lot"}), 400

    data = request.get_json(silent=True) or {}
    vehicle_type = data.get("vehicle_type", "4-wheeler")  # default to 4-wheeler if not provided

    # Create reservation
    reservation = Reservation(user_id=user_id,
                              spot_id=free_spot.id,
                              vehicle_type=vehicle_type,
                              start_time=None,
                              end_time=None,
                              total_price = None)
    db.session.add(reservation)

    free_spot.status = "R"  # Mark spot as reserved
    db.session.commit()
    cache_delete("user:lots:list")  # Invalidate lot list cache as availability changed
    cache_delete("admin:users:list")  # Invalidate admin user list cache as reservations changed
    cache_delete(f"user:{user_id}:reservations:history")  # Invalidate user's reservation history cache
    cache_delete("admin:lots:list")

    return jsonify({ "message": "Parking spot reserved successfully",
                     "reservation": {
                         "id": reservation.id,
                         "lot_id": lot.id,
                         "lot_location": lot.location,
                         "spot_id": free_spot.id,
                         "spot_number": free_spot.spot_number,
                         "vehicle_type": reservation.vehicle_type,
                         "status": "reserved"
                     }}), 201


# 3) Route to occupy a reserved spot (start parking)
@user_bp.route("/reservations/<int:reservation_id>/occupy", methods=["POST"])
@jwt_required()
def occupy_reserved_spot(reservation_id):
    ''' Mark a reserved spot as occupied (start parking)
    1) Only the user who made the reservation can occupy it
    2) Only allowed if -
        - Reservation exists(end time is null)
        - spot status is 'R'
    3) Set reservation start_time to now
    4) Set spot status to 'O'
    '''

    is_user, user_id, response = check_user()
    if not is_user:
        return response

    # 1) Fetch reservation
    reservation = Reservation.query.get(reservation_id)
    # print(
    #     "DEBUG occupy: token user_id =",
    #     user_id,
    #     "reservation.user_id =",
    #     reservation.user_id,
    # )

    if not reservation:
        return jsonify({"message": "Reservation not found"}), 404

    if reservation.user_id != user_id:
        return jsonify({"message": "Unauthorized to occupy this reservation"}), 403

    # 2) Check if reservation is valid to occupy
    if reservation.end_time is not None:
        return jsonify({"message": "Reservation already completed"}), 400

    # 3) Ensure spot is reserved
    spot = reservation.parking_spot
    if spot.status != 'R':
        return jsonify({"message": "Parking spot is not reserved"}), 400

    # 4) Mark as occupied and set start time
    reservation.start_time = datetime.now()
    spot.status = 'O'

    db.session.commit()
    cache_delete("user:lots:list")  # Invalidate lot list cache as availability changed
    cache_delete("admin:users:list")  # Invalidate admin user list cache as reservations changed
    cache_delete(f"user:{user_id}:reservations:history")  # Invalidate user's reservation history cache
    cache_delete("admin:lots:list")

    return jsonify({"message": "Parking spot occupied successfully",
                    "reservation": { "id": reservation.id,
                                     "lot_id": spot.lot_id,
                                     "spot_id": spot.id,
                                     "spot_number": spot.spot_number,
                                     "vehicle_type": reservation.vehicle_type,
                                     "start_time": reservation.start_time.isoformat(),
                                     "status": "occupied"
                    }}), 200


# 4) Route to release parking spot (finish parking)
@user_bp.route("/reservations/<int:reservation_id>/release", methods=["POST"])
@jwt_required()
def release_parking_spot(reservation_id):
    '''
    Mark an occupied spot as available (finish parking)
    Rules - 
    1) Only the user who made the reservation can release it
    2) Only allowed if -
        - Reservation exists(end time is null)
        - Reservation start_time is not null
        - spot status is 'O'
    3) Set reservation end_time to now
    4) Calculate total price based on duration and lot price_per_hour
    5) Set spot status to 'A'
    '''

    is_user, user_id, response = check_user()
    if not is_user:
        return response

    # 1) Fetch reservation
    reservation = Reservation.query.get(reservation_id)
    if not reservation:
        return jsonify({"message": "Reservation not found"}), 404

    # 2) Check if user is owner of reservation
    if reservation.user_id != user_id:
        return jsonify({"message": "Unauthorized to release this reservation"}), 403

    # 3) Check if reservation is already completed
    if reservation.end_time is not None:
        return jsonify({"message": "Reservation already completed"}), 400

    # 4) Ensure the parking started
    if reservation.start_time is None:
        return jsonify({"message": "Parking has not been started for this reservation"}), 400

    # 5) Get spot and lot details
    spot = reservation.parking_spot
    if spot.status != 'O':
        return jsonify({"message": "Parking spot is not occupied"}), 400

    lot = spot.parking_lot
    if not lot:
        return jsonify({"message": "Parking lot not found for this spot"}), 404

    # 6) Set end time and calculate total price
    reservation.end_time = datetime.now()

    actual_hours = (reservation.end_time - reservation.start_time).total_seconds() / 3600

    billed_hours = max(1, math.ceil(actual_hours))
    total_price = billed_hours * lot.price_per_hour
    reservation.total_price = float(total_price)

    # 7) Free the spot
    spot.status = 'A'

    db.session.commit()
    cache_delete("user:lots:list") # Invalidate lot list cache as availability changed
    cache_delete("admin:users:list")  # Invalidate admin user list cache as reservations changed
    cache_delete(f"user:{user_id}:reservations:history")  # Invalidate user's reservation history cache
    cache_delete("admin:lots:list")

    return jsonify({"message": "Parking spot released successfully",
                    "reservation": { "id": reservation.id,
                                     "lot_id": lot.id,
                                     "spot_id": spot.id,
                                     "spot_number": spot.spot_number,
                                     "vehicle_type": reservation.vehicle_type,
                                     "start_time": reservation.start_time.isoformat(),
                                     "end_time": reservation.end_time.isoformat(),
                                     "actual_hours": round(actual_hours,2),
                                     "billed_hours": billed_hours,
                                     "price_per_hour": lot.price_per_hour,
                                     "total_price": reservation.total_price,
                                     "status": "released"
                    }}), 200


# 5) Route to view user's reservations(active reservations)
@user_bp.route("/reservations/active", methods=["GET"])
@jwt_required()
def get_active_reservations():
    '''
    Return all active reservations for the logged-in user
    Active reservations are those with end_time as null
    '''
    
    is_user, user_id, response = check_user()
    if not is_user:
        return response
    
    reservations = (
                    Reservation.query
                    .filter_by(user_id=user_id)
                    .filter(Reservation.end_time.is_(None))
                    .order_by(Reservation.id.desc())
                    .all()
                    )
    
    result = []
    for r in reservations:
        spot = r.parking_spot
        lot = spot.parking_lot
        
        if r.start_time is None:
            state = "reserved"
        else:
            state = "occupied"
        
        res_info = {
            "reservation_id": r.id,
            "lot_id": lot.id,
            "lot_location": lot.location,
            "spot_id": spot.id,
            "spot_number": spot.spot_number,
            "vehicle_type": r.vehicle_type,
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": None,
            "status": spot.status
        }
        result.append(res_info)
        
    return jsonify(result), 200


# 6) Route to view user's reservation history (completed reservations)
@user_bp.route("/reservations/history", methods=["GET"])
@jwt_required()
def get_reservation_history():
    '''
    Return all completed reservations for the logged-in user
    Completed reservations are those with end_time not null
    Includes total price and duration
    '''
    
    is_user, user_id, response = check_user()
    if not is_user:
        return response
    
    CACHE_KEY = f"user:{user_id}:reservations:history"
    
    #1) Try Cache first
    cached = cache_get_json(CACHE_KEY)
    if cached is not None:
        print("DEBUG: /user/reservations/history -> CACHE HIT")
        return jsonify(cached), 200
    print("DEBUG: /user/reservations/history -> CACHE MISS")
    
    #2) If cache miss, fetch from DB
    reservations = (
                    Reservation.query
                    .filter_by(user_id=user_id)
                    .filter(Reservation.end_time.isnot(None))   # xompleted or cancelled
                    .order_by(Reservation.start_time.desc())
                    .all()
                    )
    
    result = []
    for r in reservations:
        spot = r.parking_spot
        if spot is None:
            continue  # Skip reservations with deleted spots
        lot = spot.parking_lot
        if lot is None:
            continue  # Skip if lot was deleted
        
        duration_hours = None
        if r.start_time and r.end_time:
            duration_hours = round((r.end_time - r.start_time).total_seconds() / 3600, 2)
            
        # derive status whether completed or cancelled
        
        if r.start_time is None and r.end_time is not None:
            status = "cancelled"
        else:
            status = "completed"
            
        res_info = {
            "reservation_id": r.id,
            "lot_id": lot.id,
            "lot_location": lot.location,
            "spot_id": spot.id,
            "spot_number": spot.spot_number,
            "vehicle_type": r.vehicle_type,
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "duration_hours": duration_hours,
            "price_per_hour": lot.price_per_hour,
            "total_price": r.total_price,
            "status": status
        }
        result.append(res_info)
    
    #3) Store in cache for future requests
    cache_set_json(CACHE_KEY, result, expire_seconds=60)  # cache for 1 minute
    return jsonify(result), 200    


# 7) User Analytics
@user_bp.route("/analytics/summary", methods=["GET"])
@jwt_required()
def user_analytics_summary():
    '''
    User Parking Analytics Summary
    Returns:
        - total_reservations
        - completed_reservations
        - active_reservations
        - total_amount_spent
        - total_hours_parked
        - favourite_lot  (lot with most reservations)
    '''
    is_user, user_id, response = check_user()
    if not is_user:
        return response
    
    reservations = Reservation.query.filter_by(user_id=user_id).order_by(Reservation.start_time.desc()).all()
    
    total_reservations = len(reservations)
    
    completed = []
    active = []
    for r in reservations:
        if r.end_time is not None:
            completed.append(r)
        else:
            active.append(r)
    
    completed_reservations = len(completed)
    active_reservations = len(active)
    
    total_amount_spent = 0.0
    total_hours_parked = 0.0
    
    # lot frequency map for favourite lot
    lot_freq = {}   # lot_id -> {count, location}
    
    for r in completed:
        if r.total_price is not None:
            total_amount_spent += r.total_price
        
        if r.start_time is not None and r.end_time is not None:
            seconds = (r.end_time - r.start_time).total_seconds()
            total_hours_parked += seconds / 3600.0
        
        spot = r.parking_spot
        if spot is None:
            continue  # Skip reservations with deleted spots
        lot = spot.parking_lot
        if lot is None:
            continue  # Skip if lot was deleted
        lot_id = lot.id
        
        if lot_id in lot_freq:
            lot_freq[lot_id]['count'] += 1
        else:
            lot_freq[lot_id] = {'count': 1, 'location': lot.location}

    total_amount_spent = round(total_amount_spent, 2)
    total_hours_parked = round(total_hours_parked, 2)
    
    #determine favourite lot
    favourite_lot = None
    max_count = 0
    for lot_id, info in lot_freq.items():
        if info["count"] > max_count:
            max_count = info['count']
            favourite_lot = {
                "lot_id": lot_id,
                "location": info['location'],
                "reservations": info['count']
            }
    
    return jsonify({
        "total_reservations": total_reservations,
        "completed_reservations": completed_reservations,
        "active_reservations": active_reservations,
        "total_amount_spent": total_amount_spent,
        "total_hours_parked": total_hours_parked,
        "favourite_lot": favourite_lot
    }), 200


# 8) Route to cancel a reservation
@user_bp.route("/reservations/<int:reservation_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_reservation(reservation_id):
    '''
    Cancel a reserved parking spot
    Rules -
        1) Only the user who made the reservation can cancel it
        2) Only allowed if -
            - Reservation exists(end time is null)
            - Reservation start_time is null
            - spot status is 'R
        3) Set spot status to 'A'
    '''

    is_user, user_id, response = check_user()
    if not is_user:
        return response

    reservation = Reservation.query.get(reservation_id)
    if not reservation:
        return jsonify({"message": "Reservation not found"}), 404

    # Check if user is owner of reservation
    if reservation.user_id != user_id:
        return jsonify({"message": "Unauthorized to cancel this reservation"}), 403

    if reservation.end_time is not None:
        return jsonify({"message": "Reservation already completed or cancelled"}), 400

    if reservation.start_time is not None:
        return jsonify({"message": "Cannot cancel an active reservation. Please release the spot instead"}), 400

    # spot must be in reserved state
    spot = reservation.parking_spot
    if spot.status != 'R':
        return jsonify({"message": "Parking spot is not in reserved state."}), 400

    # Mark as cancelled
    reservation.end_time = datetime.now()
    reservation.total_price = 0.0  # No charge for cancellation
    spot.status = 'A'

    db.session.commit()
    cache_delete("user:lots:list") # Invalidate lot list cache as availability changed
    cache_delete("admin:users:list")  # Invalidate admin user list cache as reservations changed
    cache_delete(f"user:{user_id}:reservations:history")  # Invalidate user's reservation history cache
    cache_delete("admin:lots:list")

    return jsonify({"message": "Reservation cancelled successfully",
                    "reservation": { "id": reservation.id,
                                     "lot_id": spot.lot_id,
                                     "spot_id": spot.id,
                                     "spot_number": spot.spot_number,
                                     "vehicle_type": reservation.vehicle_type,
                                     "price" : 0.0,
                                     "status": "cancelled"
                    }}), 200


@user_bp.route("/reservations/export", methods=["POST"])
@jwt_required()
def trigger_csv_export():
    """
    User-triggered async job:
    - Enqueues a Celery task to generate CSV of their reservations.
    """

    is_user, user_id, response = check_user()
    if not is_user:
        return response

    # local import to avoid circular dependency
    from tasks import export_csv_job

    # trigger async job
    result = export_csv_job.delay(user_id)

    return jsonify({
                "message": "CSV export started. You will be notified when it's ready.",
                "task_id": result.id,
            }
        ),202
