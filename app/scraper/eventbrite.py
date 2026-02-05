import logging
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from .base import BaseScraper
from app.models import Event
from app import db
from datetime import datetime
import dateutil.parser
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


class EventbriteScraper(BaseScraper):
    SOURCE_NAME = "Eventbrite"
    BASE_URL = "https://www.eventbrite.com/d/australia--sydney"
    
    # Define categories to scrape
    CATEGORIES = {
        'Business': 'business',
        'Food & Drink': 'food-and-drink',
        'Health': 'health',
        'Music': 'music',
        'Community': 'community',
        'Arts': 'arts',
        'Science & Tech': 'science-and-tech',
        'Charity & Causes': 'charity-and-causes',
        'Sports & Fitness': 'sports-and-fitness',
        'Travel & Outdoor': 'travel-and-outdoor'
    }
    
    # Configuration
    EVENTS_PER_PAGE = 5
    PAGES_PER_CATEGORY = 5
    MAX_WORKERS = 5  # Number of parallel threads
    
    def __init__(self, headless=True):
        """Initialize scraper and install ChromeDriver once"""
        super().__init__(headless)
        # Install ChromeDriver once and cache the path
        self.driver_path = ChromeDriverManager().install()
        logging.info(f"ChromeDriver ready at: {self.driver_path}")
    
    def scrape(self):
        """Main scraping method that coordinates scraping across all categories using multithreading"""
        logging.info(f"Starting scrape for {self.SOURCE_NAME} with {self.MAX_WORKERS} worker threads")
        all_events_data = []
        
        # Use ThreadPoolExecutor to scrape categories in parallel
        with ThreadPoolExecutor(max_workers=self.MAX_WORKERS) as executor:
            # Submit all category scraping tasks
            future_to_category = {
                executor.submit(self.scrape_category_with_own_driver, category_name, category_slug): category_name
                for category_name, category_slug in self.CATEGORIES.items()
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_category):
                category_name = future_to_category[future]
                try:
                    category_events = future.result()
                    all_events_data.extend(category_events)
                    logging.info(f"✓ Collected {len(category_events)} events from {category_name}")
                except Exception as e:
                    logging.error(f"✗ Error scraping {category_name}: {e}")
        
        logging.info(f"Total events scraped: {len(all_events_data)}")
        return all_events_data
    
    def scrape_category_with_own_driver(self, category_name, category_slug):
        """Scrape a category with its own WebDriver instance (for thread safety)"""
        # Create a dedicated driver for this thread using cached driver path
        options = Options()
        if self.options.arguments:  # Copy headless and other options
            for arg in self.options.arguments:
                options.add_argument(arg)
        
        # Use the pre-installed driver path (no re-download)
        service = Service(self.driver_path)
        driver = webdriver.Chrome(service=service, options=options)
        
        try:
            category_events = []
            logging.info(f"Scraping category: {category_name}")
            
            for page_num in range(1, self.PAGES_PER_CATEGORY + 1):
                url = f"{self.BASE_URL}/{category_slug}--events/?page={page_num}"
                logging.info(f"Scraping {category_name} - Page {page_num}: {url}")
                
                try:
                    page_events = self.scrape_page_with_driver(driver, url, category_name)
                    
                    # Take only the first EVENTS_PER_PAGE events
                    limited_events = page_events[:self.EVENTS_PER_PAGE]
                    category_events.extend(limited_events)
                    
                    logging.info(f"Collected {len(limited_events)} events from {category_name} page {page_num}")
                    
                    # If we got fewer events than expected, might be the last page
                    if len(page_events) == 0:
                        logging.info(f"No more events found for {category_name}, stopping pagination")
                        break
                        
                    # Small delay between pages
                    time.sleep(1)
                    
                except Exception as e:
                    logging.error(f"Error scraping page {page_num} of {category_name}: {e}")
                    continue
            
            return category_events
            
        finally:
            # Always close the driver for this thread
            driver.quit()
    
    
    
    def scrape_page_with_driver(self, driver, url, category_name):
        """Scrape events from a single page using the provided driver"""
        driver.get(url)
        
        # Wait for the page to load and accept cookies if present
        try:
            # Try to accept cookies if the banner appears
            cookie_button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept all') or contains(text(), 'OK')]"))
            )
            cookie_button.click()
            time.sleep(1)
        except TimeoutException:
            # No cookie banner, continue
            pass
        
        # Wait for event cards to load
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a.event-card-link"))
            )
        except TimeoutException:
            logging.warning(f"Timeout waiting for event cards to load on {url}")
            return []
        
        # Additional wait for dynamic content
        time.sleep(2)
        
        # Find all event card links (there are 2 per event - image and content)
        event_links = driver.find_elements(By.CSS_SELECTOR, "a.event-card-link")
        
        logging.info(f"Found {len(event_links)} total event-card-link elements on page")
        
        events_data = []
        processed_urls = set()
        
        # Process links in pairs (image link + content link)
        for i, link in enumerate(event_links):
            try:
                href = link.get_attribute("href")
                if not href or "/e/" not in href:
                    continue
                
                # Skip if we already processed this URL
                if href in processed_urls:
                    continue
                
                # Try to extract from this link
                event_data = self.extract_event_data_with_driver(driver, link, href, category_name)
                if event_data:
                    events_data.append(event_data)
                    processed_urls.add(href)
                    logging.info(f"Successfully extracted event {len(events_data)}: {event_data['title'][:50]}")
                    
            except Exception as e:
                logging.error(f"Error processing link {i}: {e}")
                continue
        
        logging.info(f"Found {len(events_data)} unique event cards on page")
        return events_data
    
    
    def extract_event_data_with_driver(self, driver, link_element, event_url, category_name):
        """Extract data from a single event card using the provided driver"""
        try:
            # Try to find h3 in this link (content link has h3, image link doesn't)
            try:
                title_elem = link_element.find_element(By.TAG_NAME, "h3")
                title = title_elem.text.strip()
            except NoSuchElementException:
                # This is probably the image link, not the content link
                return None
            
            if not title:
                return None
            
            # Find the parent container
            try:
                parent = link_element.find_element(By.XPATH, "./ancestor::div[contains(@class, 'discover') or contains(@class, 'card')]")
            except NoSuchElementException:
                parent = link_element.find_element(By.XPATH, "./parent::div/parent::div")
            
            # Extract image URL from parent
            image_url = None
            try:
                img_elem = parent.find_element(By.TAG_NAME, "img")
                image_url = img_elem.get_attribute("src")
            except NoSuchElementException:
                pass
            
            # Extract all text from parent div
            parent_text = parent.text
            lines = [line.strip() for line in parent_text.split('\n') if line.strip()]
            
            # Remove the title from lines to get supporting text
            card_texts = [line for line in lines if line != title]
            
            # Parse date/time
            start_date = None
            date_text = ""
            for text in card_texts:
                if ('•' in text and any(day in text for day in ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Today', 'Tomorrow', 'This'])) or \
                   any(month in text for month in ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']):
                    date_text = text
                    try:
                        clean_date = date_text.replace('•', ' ').replace('  ', ' ').strip()
                        start_date = dateutil.parser.parse(clean_date, fuzzy=True)
                    except Exception as e:
                        logging.debug(f"Could not parse date '{date_text}': {e}")
                        start_date = datetime.now()
                    break
            
            if not start_date:
                start_date = datetime.now()
            
            # Parse location
            location = "Sydney, Australia"
            for text in card_texts:
                if '·' in text and text != date_text:
                    location = text
                    break
            
            # Parse price
            price_text = ""
            for text in card_texts:
                if 'free' in text.lower() or ('from' in text.lower() and '$' in text):
                    price_text = text
                    break
            
            # Build description
            description_parts = [f"Category: {category_name}"]
            if date_text:
                description_parts.append(f"Date: {date_text}")
            if price_text:
                description_parts.append(f"Price: {price_text}")
            description_parts.append(f"Location: {location}")
            
            description = " | ".join(description_parts)
            
            return {
                "title": title,
                "source_url": event_url,
                "image_url": image_url,
                "location": location,
                "start_date": start_date,
                "description": description,
                "category": category_name
            }
            
        except Exception as e:
            logging.debug(f"Error extracting event data: {e}")
            return None
