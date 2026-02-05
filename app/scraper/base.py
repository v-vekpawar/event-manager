import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

class BaseScraper:
    def __init__(self, headless=True):
        self.options = Options()
        if headless:
            self.options.add_argument('--headless')
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--disable-dev-shm-usage')
        self.driver = None

    def start_driver(self):
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=self.options)

    def stop_driver(self):
        if self.driver:
            self.driver.quit()

    def get_page(self, url):
        if not self.driver:
            self.start_driver()
        self.driver.get(url)

    def scrape(self):
        raise NotImplementedError("Subclasses must implement scrape()")

    def get_category(self, title, description):
        text = (title + " " + (description or "")).lower()
        if any(x in text for x in ['music', 'concert', 'live', 'band', 'jazz', 'dj', 'orchestra']):
            return 'Music'
        if any(x in text for x in ['art', 'exhibition', 'gallery', 'museum', 'paint', 'photo']):
            return 'Arts & Culture'
        if any(x in text for x in ['theatre', 'musical', 'play', 'drama', 'comedy', 'show']):
            return 'Theatre'
        if any(x in text for x in ['market', 'shop', 'sale', 'food', 'drink', 'wine', 'dine']):
            return 'Food & Lifestyle'
        if any(x in text for x in ['kid', 'family', 'child', 'workshop', 'learn', 'class']):
            return 'Family & Education'
        if any(x in text for x in ['sport', 'run', 'walk', 'fitness', 'yoga']):
            return 'Sports & Wellness'
        return 'General'

    def save_events(self, events_data):
        from app.models import Event
        from app import db
        from datetime import datetime
        import hashlib
        import random
        
        count = 0 
        updated = 0
        
        for data in events_data:
            # Create a simple hash of the content to detect changes
            content_str = f"{data['title']}{data['location']}{data.get('start_date', '')}"
            content_hash = hashlib.md5(content_str.encode('utf-8')).hexdigest()
            
            existing = Event.query.filter_by(source_url=data['source_url']).first()
            
            # Determine category if not present
            category = data.get('category') or self.get_category(data['title'], data.get('description'))
            
            if not existing:
                new_event = Event(
                    title=data['title'],
                    source_url=data['source_url'],
                    image_url=data['image_url'],
                    location=data['location'],
                    start_date=data['start_date'],
                    description=data['description'],
                    source_name=self.SOURCE_NAME,
                    category=category,
                    # Randomly feature some events for the UI demo (10% chance)
                    is_featured=random.random() < 0.1
                )
                db.session.add(new_event)
                count += 1
            else:
                # Update existing event
                existing.title = data['title']
                existing.location = data['location']
                existing.image_url = data['image_url']
                existing.last_scraped = datetime.utcnow()
                existing.category = category 
                updated += 1
        
        db.session.commit()
        logging.info(f"[{self.SOURCE_NAME}] Saved {count} new, Updated {updated} events.")
