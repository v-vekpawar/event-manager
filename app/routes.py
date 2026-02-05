from flask import Blueprint, render_template, jsonify, request, redirect, url_for
from flask_login import login_required, current_user
from app.models import Event, Lead, User, UserInterest
from app import db
from datetime import datetime, timedelta

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

@bp.route('/api/events')
def get_events():
    query = Event.query
    
    # Category filter
    category = request.args.get('category')
    if category and category != 'all':
        query = query.filter(Event.category == category)
    
    # Keyword search
    search = request.args.get('search')
    if search:
        query = query.filter(Event.title.ilike(f'%{search}%') | Event.description.ilike(f'%{search}%'))
    
    # City filter
    city = request.args.get('city')
    if city:
        query = query.filter(Event.location.ilike(f'%{city}%'))
    
    # Weekend filter - show only events happening this Saturday and Sunday
    weekend = request.args.get('weekend')
    if weekend == 'true':
        today = datetime.now().date()
        # Calculate days until Saturday (5 = Saturday, 6 = Sunday)
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0 and today.weekday() != 5:  # If today is not Saturday
            days_until_saturday = 7
        
        saturday = today + timedelta(days=days_until_saturday)
        sunday = saturday + timedelta(days=1)
        
        # Filter events that start on Saturday or Sunday
        query = query.filter(
            db.func.date(Event.start_date) >= saturday,
            db.func.date(Event.start_date) <= sunday
        )
    
    # Limit results
    limit = request.args.get('limit', type=int)
    
    # Sort by date
    events = query.order_by(Event.start_date.asc())
    
    if limit:
        events = events.limit(limit)
    
    events = events.all()
    
    return jsonify([event.to_dict() for event in events])

@bp.route('/api/events/featured')
def get_featured_events():
    """Get one top event from each category for the featured carousel"""
    categories = db.session.query(Event.category).distinct().all()
    featured_events = []
    
    for (cat,) in categories:
        if cat:  # Skip None categories
            # Get the earliest upcoming event from this category
            event = Event.query.filter_by(category=cat)\
                .filter(Event.start_date >= datetime.now())\
                .order_by(Event.start_date.asc())\
                .first()
            if event:
                featured_events.append(event.to_dict())
    
    return jsonify(featured_events)

@bp.route('/api/user/interests')
@login_required
def get_user_interests():
    """Get events the user is interested in (both upcoming and past)"""
    interests = UserInterest.query.filter_by(
        user_id=current_user.id,
        interest_type='interested'
    ).all()
    
    # Get all events (past and future)
    event_ids = [i.event_id for i in interests]
    events = Event.query.filter(
        Event.id.in_(event_ids)
    ).order_by(Event.start_date.asc()).all()
    
    return jsonify([event.to_dict() for event in events])

@bp.route('/api/user/interests/<int:event_id>', methods=['POST'])
@login_required
def mark_interest(event_id):
    """Mark user as interested in an event"""
    event = Event.query.get_or_404(event_id)
    
    # Check if already exists
    interest = UserInterest.query.filter_by(
        user_id=current_user.id,
        event_id=event_id
    ).first()
    
    if interest:
        # Update existing
        interest.interest_type = 'interested'
        interest.updated_at = datetime.utcnow()
    else:
        # Create new
        interest = UserInterest(
            user_id=current_user.id,
            event_id=event_id,
            interest_type='interested'
        )
        db.session.add(interest)
    
    db.session.commit()
    return jsonify({"message": "Interest marked", "status": "interested"})

@bp.route('/api/user/interests/<int:event_id>', methods=['DELETE'])
@login_required
def mark_not_interested(event_id):
    """Mark user as NOT interested in an event"""
    interest = UserInterest.query.filter_by(
        user_id=current_user.id,
        event_id=event_id
    ).first()
    
    if interest:
        # Update to not interested
        interest.interest_type = 'not_interested'
        interest.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({"message": "Removed from interests", "status": "not_interested"})
    
    return jsonify({"message": "Interest not found"}), 404

@bp.route('/api/leads', methods=['POST'])
def create_lead():
    data = request.json
    email = data.get('email')
    event_id = data.get('event_id')
    consent = data.get('consent', False)
    
    if not email or not event_id:
        return jsonify({"error": "Missing email or event_id"}), 400
        
    # Check duplicate? For now, we allow multiple entries or just log it.
    # Let's just add a new lead entry for every click to track interest spikes.
    lead = Lead(email=email, event_id=event_id, consent=consent)
    db.session.add(lead)
    db.session.commit()
    
    # Return the redirect URL
    event = Event.query.get(event_id)
    return jsonify({"redirect_url": event.source_url})

@bp.route('/api/events/<int:event_id>/import', methods=['POST'])
@login_required
def import_event(event_id):
    # Check if user is admin
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    event = Event.query.get_or_404(event_id)
    event.status = 'imported'
    event.imported_at = datetime.utcnow()
    event.imported_by_id = current_user.id
    db.session.commit()
    return jsonify({"message": "Event imported", "event": event.to_dict()})

@bp.route('/api/scrape/now', methods=['POST'])
@login_required 
def trigger_scrape():
    # Only allow admins to trigger scrape
    if not current_user.is_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    from app.scraper.eventbrite import EventbriteScraper
    
    # Run in background ideally, but for now sync for feedback
    try:
        scraper = EventbriteScraper(headless=True)
        events = scraper.scrape()
        scraper.save_events(events)
        return jsonify({"status": "success", "count": len(events)})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
