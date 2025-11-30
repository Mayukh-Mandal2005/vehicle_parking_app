from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from models.database import db
from models.models import User, ParkingLot, ParkingSpot, Reservation
from datetime import date
from cache_utils import cache_get_json, cache_set_json, cache_delete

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
    cache_delete("user:lots:list")  # Invalidate lot list cache as new lot added
    cache_delete("admin:users:list")  # Invalidate admin user list cache as lot details changed
    cache_delete("admin:lots:list")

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
    cache_delete("user:lots:list")  # Invalidate lot list cache as new lot added
    cache_delete("admin:users:list")  # Invalidate admin user list cache as lot details changed
    cache_delete("admin:lots:list")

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

    # 1) Try Cache first
    CACHE_KEY = "admin:lots:list"
    cached_data = cache_get_json(CACHE_KEY)
    if cached_data:
        print("DEBUG: /admin/lots POST -> CACHE HIT")
        return jsonify(cached_data), 200
    print("DEBUG: /admin/lots POST -> CACHE MISS")

    # 2) If cache miss, proceed to create lot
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

    # 3) Store in cache for future requests
    cache_set_json(CACHE_KEY, lot_list, expire_seconds=60)  # cache for 1 minute
    return jsonify(lot_list), 200


# edit lots
@admin_bp.route("/lots/<int:lot_id>", methods=["PUT"])
@jwt_required()
def edit_parking_lot(lot_id):
    # edit parking lot details - admin only, can change location, address, pincode, price_per_hour
    # can increase or decrease total_spots safely(if decreasing, must ensure not to go below occupied+reserved spots)

    is_admin, response = check_admin()
    if not is_admin:
        return response

    lot = ParkingLot.query.get(lot_id)
    if not lot:
        return jsonify({"message": "Parking lot not found"}), 404

    data = request.get_json(silent=True) or {}

    # Optional fields to update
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
            reserved_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="R").count()
            min_allowed = occupied_spots + reserved_spots

            # can't go below occupied spots + reserved spots
            if new_total_spots < min_allowed:
                return jsonify({"message": f"Cannot reduce total spots below occupied + reserved spots ({min_allowed})"}), 400

            to_remove = old_total_spots - new_total_spots

            # Remove the highest numbered available spots first
            available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="A").order_by(ParkingSpot.spot_number.desc()).all()

            for spot in available_spots[:to_remove]:
                db.session.delete(spot)

        lot.total_spots = new_total_spots

    db.session.commit()
    cache_delete("user:lots:list") # Invalidate lot list cache as lot details changed
    cache_delete("admin:users:list")  # Invalidate admin user list cache as lot details changed
    cache_delete("admin:lots:list")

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

    # Check for occupied spots
    occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="O").count()
    if occupied_spots != 0:
        return jsonify({"message": "Cannot delete parking lot with occupied spots"}), 400

    # Just delete the lot - cascade will handle spots and reservations
    db.session.delete(lot)
    db.session.commit()
    cache_delete("user:lots:list")
    cache_delete("admin:users:list")  # Invalidate admin user list cache as lot details changed
    cache_delete("admin:lots:list")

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

        # Build reservation data with null safety
        reservation_data = {
            "reservation_id": r.id,
            "user": {
                "id": user.id if user else None,
                "username": user.username if user else None,
                "email": user.email if user else None,
            } if user else None,
            "lot": {
                "id": lot.id if lot else None,
                "location": lot.location if lot else None,
            } if lot else None,
            "spot": {
                "id": spot.id if spot else None,
                "spot_number": spot.spot_number if spot else None
            } if spot else None,
            "vehicle_type": r.vehicle_type,
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "total_price": r.total_price,
        }

        # Determine status based on start_time and end_time
        if r.start_time is None and r.end_time is None:
            status = "Reserved"
        elif r.start_time is None and r.end_time is not None:
            status = "Cancelled"
        elif r.start_time is not None and r.end_time is None:
            status = "Active"
        else:  # both not None
            status = "Completed"
        
        reservation_data["status"] = status

        # Add duration only if both times present
        if r.start_time and r.end_time:
            seconds = (r.end_time - r.start_time).total_seconds()
            duration_hours = round(seconds / 3600, 2)
            duration_minutes = round(seconds / 60, 2)
            reservation_data["duration"] = {
                "hours": duration_hours,
                "minutes": duration_minutes,
                "seconds": int(seconds),
            }
        else:
            reservation_data["duration"] = None

        result.append(reservation_data)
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
    
    CACHE_KEY = "admin:users:list"
    # 1) Try Cache first
    cached = cache_get_json(CACHE_KEY)
    if cached is not None:
        print("DEBUG: /admin/users -> CACHE HIT")
        return jsonify(cached), 200
    print("DEBUG: /admin/users -> CACHE MISS")
    
    # 2) If cache miss, fetch from DB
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
            if spot is not None:
                lot = spot.parking_lot
                if lot is not None:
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
            if spot is not None:
                lot = spot.parking_lot
                if lot is not None:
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
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "fullname": u.fullname,
            "address": u.address,
            "pincode": u.pincode,
            "phone": u.phone,
            "reservation_count": total_reservations,
            "completed_reservations": total_completed,
            "total_amount_spent": total_amount_spent,
            "current_active_reservation": active_reservation_info,
            "last_completed_reservation": last_completed_info
        })
        
    # 3) Store in cache for future requests
    cache_set_json(CACHE_KEY, result, expire_seconds=60)  # cache for 1 minute
    return jsonify(result), 200


# Admin analytics route
@admin_bp.route("/analytics/parking", methods=["GET"])
@jwt_required()
def parking_analytics():
    '''
    Admin analytics: parking status per lot.

    For each lot, return:
        - total_spots
        - available_spots
        - reserved_spots
        - occupied_spots
        - utilization_percent  (reserved + occupied out of total)
        - total_reservations   (all-time)
        - today_reservations   (started today)
    '''

    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lots = ParkingLot.query.all()
    today = date.today()
    result = []
    
    for lot in lots:
        # all spots of this lot
        spots = ParkingSpot.query.filter_by(lot_id=lot.id).all()
        total_spots = lot.total_spots
        available_spots = 0
        reserved_spots = 0
        occupied_spots = 0
        
        for s in spots:
            if s.status == "A":
                available_spots += 1
            elif s.status == "R":
                reserved_spots += 1
            elif s.status == "O":
                occupied_spots += 1
                
        # all reservations of this lot
        lot_reservations = (
                            Reservation.query
                            .join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)
                            .filter(ParkingSpot.lot_id == lot.id)
                            .all()
                            )
        total_reservations = len(lot_reservations)
        
        # reservations started today
        lot_today_reservations = 0
        for r in lot_reservations:
            if r.start_time is not None and r.start_time.date() == today:
                lot_today_reservations += 1
        
        utilization_percent = 0.0
        if total_spots > 0:
            utilization_percent = round(((reserved_spots + occupied_spots) / total_spots) * 100, 2)
            
        result.append({
            "lot": {
                "id": lot.id,
                "location": lot.location,
            },
            "total_spots": total_spots,
            "available_spots": available_spots,
            "reserved_spots": reserved_spots,
            "occupied_spots": occupied_spots,
            "utilization_percent": utilization_percent,
            "total_reservations": total_reservations,
            "today_reservations": lot_today_reservations
        })
    return jsonify(result), 200


# Admin revenue analytics route
@admin_bp.route("/analytics/revenue", methods=["GET"])
@jwt_required()
def revenue_analytics():
    '''
    Admin analytics: revenue per lot + overall.

    For each lot, return:
        - total_revenue          (all completed reservations)
        - revenue_today          (completed today)
        - total_hours_parked
        - average_ticket_value   (avg revenue per completed reservation)

    also return an 'overall' summary across all lots
    '''
    
    is_admin, response = check_admin()
    if not is_admin:
        return response
    
    lots = ParkingLot.query.all()
    today = date.today()
    
    per_lot_results = []
    
    for lot in lots:
        # all completed reservations of this lot(end_time is not None)
        completed_reservations = (
                            Reservation.query
                            .join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)
                            .filter(ParkingSpot.lot_id == lot.id, Reservation.end_time.isnot(None))
                            .all()
                            )
        
        total_revenue = 0.0
        revenue_today = 0.0
        total_hours = 0.0
        
        
        for r in completed_reservations:
            if r.total_price is not None:
                total_revenue += r.total_price
            
            if r.start_time is not None and r.end_time is not None:
                seconds = (r.end_time - r.start_time).total_seconds()
                total_hours += seconds / 3600
            
            if r.end_time is not None and r.end_time.date() == today:
                if r.total_price is not None:
                    revenue_today += r.total_price
                    
        if len(completed_reservations) > 0:
            avg_ticket_price = round(total_revenue / len(completed_reservations), 2)
        else:
            avg_ticket_price = 0.0
            
        per_lot_results.append({
            "lot": {
                "id": lot.id,
                "location": lot.location,
            },
            "total_revenue": round(total_revenue, 2),
            "revenue_today": round(revenue_today, 2),
            "total_hours_parked": round(total_hours, 2),
            "average_ticket_value": avg_ticket_price,
            "completed_reservations": len(completed_reservations)
        })
    
    # overall summary - moved outside the loop
    overall_total_revenue = 0.0
    overall_revenue_today = 0.0
    overall_hours = 0.0
    overall_tickets = 0
    
    for lot_summary in per_lot_results:
        overall_total_revenue += lot_summary["total_revenue"]
        overall_revenue_today += lot_summary["revenue_today"]
        overall_hours += lot_summary["total_hours_parked"]
        overall_tickets += lot_summary["completed_reservations"]
        
    if overall_tickets > 0:
        overall_avg_ticket = round(overall_total_revenue / overall_tickets, 2)
    else:
        overall_avg_ticket = 0.0
        
    overall = {
        "total_revenue": round(overall_total_revenue, 2),
        "revenue_today": round(overall_revenue_today, 2),
        "total_hours_parked": round(overall_hours, 2),
        "average_ticket_value": overall_avg_ticket,
        "total_completed_reservations": overall_tickets
    }
    
    return jsonify({
        "per_lot": per_lot_results,
        "overall": overall
    }), 200


# Search parking lots by location or pincode
@admin_bp.route("/search/lots", methods=["GET"])
@jwt_required()
def search_parking_lots():
    is_admin, response = check_admin()
    if not is_admin:    
        return response
    
    location = request.args.get("location", type=str)
    pincode = request.args.get("pincode", type=str)
    
    query = ParkingLot.query
    
    if location:
        pattern = f"%{location.strip()}%"
        query = query.filter(ParkingLot.location.ilike(pattern))
        
    if pincode:
        pattern = f"%{pincode.strip()}%"
        query = query.filter(ParkingLot.pincode.ilike(pattern))
        
    lots = query.order_by(ParkingLot.location.asc()).all()
    
    results = []
    for lot in lots:
        total_spots = lot.total_spots
        occupied_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status="O").count()
        available_spots = total_spots - occupied_spots
        
        results.append({
            "id": lot.id,
            "location": lot.location,
            "address": lot.address,
            "pincode": lot.pincode,
            "price_per_hour": lot.price_per_hour,
            "total_spots": total_spots,
            "occupied_spots": occupied_spots,
            "available_spots": available_spots
        })
    
    return jsonify({
        "total": len(results),
        "results": results
        }), 200


# Search parking spots by status/lot
@admin_bp.route("/search/spots", methods=["GET"])
@jwt_required()
def search_parking_spots():
    is_admin, response = check_admin()
    if not is_admin:    
        return response

    status = request.args.get("status", type=str)
    lot_id = request.args.get("lot_id", type=int)

    query = ParkingSpot.query

    # Map human-friendly status to DB status codes
    status_code = None
    if status:
        s = status.strip().lower()
        if s.startswith("a"):
            status_code = "A"
        elif s.startswith("r"):
            status_code = "R"
        elif s.startswith("o"):
            status_code = "O"
        else:
            return jsonify({"message": "Invalid status value. Use 'available', 'reserved', or 'occupied'."}), 400

        query = query.filter(ParkingSpot.status == status_code)

    if lot_id is not None:
        query = query.filter(ParkingSpot.lot_id == lot_id)

    spots = query.order_by(ParkingSpot.lot_id, ParkingSpot.spot_number).all()

    results = []
    for spot in spots:
        lot = spot.parking_lot

        human_status = {
            "A": "available",
            "R": "reserved",
            "O": "occupied",
        }.get(spot.status, spot.status)

        results.append(
            {
                "id": spot.id,
                "spot_number": spot.spot_number,
                "status": human_status,
                "lot": {
                    "id": lot.id,
                    "location": lot.location,
                },
            }
        )

    return jsonify({
                "total": len(results),
                "results": results,
                }), 200


# Search users by username or email
@admin_bp.route("/search/users", methods=["GET"])
@jwt_required()
def search_users():
    is_admin, response = check_admin()
    if not is_admin:
        return response

    username = request.args.get("username", type=str)
    email = request.args.get("email", type=str)

    query = User.query.filter(User.role == "user")

    if username:
        pattern = f"%{username.strip()}%"
        query = query.filter(User.username.ilike(pattern))

    if email:
        pattern = f"%{email.strip()}%"
        query = query.filter(User.email.ilike(pattern))

    users = query.order_by(User.username.asc()).all()

    results = []
    for u in users:
        results.append(
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
            }
        )

    return jsonify({
                "total": len(results),
                "results": results,
            }),200


@admin_bp.route("/test-task", methods=["GET"])
def run_test_task():
    from tasks import test_task
    result = test_task.delay()
    return jsonify({"message": "Task triggered", "task_id": result.id}), 200


@admin_bp.route("/jobs/run-daily-reminders", methods=["POST"])
@jwt_required()
def run_daily_reminders_now():
    is_admin, response = check_admin()
    if not is_admin:
        return response
    from tasks import daily_reminder_job

    task = daily_reminder_job.delay()
    return jsonify({"message": "Daily reminders queued.", "task_id": task.id}), 202


@admin_bp.route("/jobs/run-monthly-report", methods=["POST"])
@jwt_required()
def run_monthly_report_now():
    is_admin, response = check_admin()
    if not is_admin:
        return response
    from tasks import monthly_report_job
    
    task = monthly_report_job.delay()
    return jsonify({"message": "Monthly report job queued.", "task_id": task.id}), 202
