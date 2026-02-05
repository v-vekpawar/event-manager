from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_apscheduler import APScheduler
from config import Config
import logging

db = SQLAlchemy()
scheduler = APScheduler()

from flask_login import LoginManager
from app.models import User

# Initialize Login Manager
login_manager = LoginManager()
login_manager.login_view = 'auth.login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    
    # Initialize Scheduler
    if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        scheduler.init_app(app)
        scheduler.start()
    
    from app import routes, models
    app.register_blueprint(routes.bp)
    
    from app.auth import auth_bp, init_oauth
    init_oauth(app)
    app.register_blueprint(auth_bp, url_prefix='/auth')

    return app

# Import here to avoid circular dependency
import os
from app.scraper.eventbrite import EventbriteScraper

@scheduler.task('interval', id='scrape_events', hours=24)
def scheduled_scrape():
    """Background task to scrape events every 24 hours"""
    with scheduler.app.app_context():
        logging.info("Starting scheduled scrape...")
        
        # Scraper: Eventbrite
        try:
            scraper = EventbriteScraper(headless=True)
            scraper.start_driver()
            events = scraper.scrape()
            scraper.save_events(events)
            scraper.stop_driver()
            logging.info(f"Eventbrite scrape completed: {len(events)} events.")
        except Exception as e:
            logging.error(f"Eventbrite scrape failed: {e}")
            
        logging.info("Scheduled scrape finished.")
