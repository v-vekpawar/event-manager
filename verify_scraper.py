from app import create_app
from app.scraper.eventbrite import EventbriteScraper
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')

app = create_app()

def run_scraper():
    with app.app_context():
        # Set headless=True to run without browser windows (faster, production mode)
        # Set headless=False to see browser windows (debugging mode)
        scraper = EventbriteScraper(headless=True)  # Change to False to see browsers
        
        try:
            print("=" * 60)
            print("Starting Eventbrite Scraper (Multithreaded)")
            print("=" * 60)
            
            events = scraper.scrape()
            
            print("=" * 60)
            print(f"✓ Scraped {len(events)} events successfully!")
            print("=" * 60)
            
            scraper.save_events(events)
            print("✓ Events saved to database.")
            
        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    run_scraper()
