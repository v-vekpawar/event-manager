# Event Manager

A sleek, modern web application for discovering and managing events. Built with Flask and featuring automated event scraping from Eventbrite, Google OAuth authentication, and a beautiful dark-themed UI.

## Features

- **Automated Event Scraping**: Automatically pulls events from Eventbrite every 24 hours
- **Google OAuth Login**: Secure authentication with your Google account
- **User Dashboard**: Track your interested events and manage your profile
- **Event Categories**: Browse events by category (Music, Tech, Sports, Food & Drink, etc.)
- **Modern UI**: Beautiful, responsive design with smooth animations and glassmorphism effects
- **Dark Mode**: Easy on the eyes with a premium dark theme
- **Admin Dashboard**: Manage events with import and status tracking features

## Getting Started

### Prerequisites

- Python 3.8+
- Chrome browser (for web scraping)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/event-manager.git
   cd event-manager
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Set up environment variables**
   
   Create a `.env` file in the root directory (copy from `.env.example`):
   ```env
   SECRET_KEY=your-secret-key-here
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   DATABASE_URL=sqlite:///events.db
   ```

   **To get Google OAuth credentials:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select an existing one
   - Enable Google+ API
   - Create OAuth 2.0 credentials
   - Add `http://localhost:5000/auth/callback` to authorized redirect URIs

6. **Initialize the database**
   ```bash
   python init_db.py
   ```

7. **Run the application**
   ```bash
   python run.py
   ```

8. **Open your browser**
   
   Navigate to `http://localhost:5000`

## Usage

### For Regular Users

1. **Browse Events**: Check out the homepage to see featured events
2. **Filter by Category**: Use the category pills to find events that match your interests
3. **Express Interest**: Click on an event and enter your email to receive tickets
4. **Sign In**: Use Google OAuth to access your personal dashboard
5. **Track Events**: View all events you've shown interest in

### For Admins

1. **Access Dashboard**: Sign in with an admin account
2. **Import Events**: Use the import feature to manually add events
3. **Manage Status**: Update event statuses and track ticket requests
4. **View Analytics**: See which events are getting the most interest

## Tech Stack

- **Backend**: Flask, SQLAlchemy
- **Authentication**: Google OAuth 2.0, Flask-Login
- **Database**: SQLite (easily swappable for PostgreSQL/MySQL)
- **Web Scraping**: Selenium, WebDriver Manager
- **Scheduling**: Flask-APScheduler (automated scraping every 24 hours)
- **Frontend**: Vanilla JavaScript, CSS3
- **UI Libraries**: Swiper.js for carousels, Font Awesome for icons

## Project Structure

```
event-manager/
├── app/
│   ├── __init__.py          # App factory and scheduler
│   ├── models.py            # Database models
│   ├── routes.py            # API routes
│   ├── auth.py              # Authentication logic
│   ├── scraper/             # Web scraping modules
│   │   ├── base.py          # Base scraper class
│   │   └── eventbrite.py    # Eventbrite scraper
│   ├── static/              # CSS, JS, images
│   │   ├── style.css
│   │   └── script.js
│   └── templates/           # HTML templates
│       ├── index.html
│       └── dashboard.html
├── instance/                # Database files
├── venv/                    # Virtual environment
├── config.py                # Configuration
├── run.py                   # Application entry point
├── init_db.py              # Database initialization
├── requirements.txt         # Python dependencies
└── .env                     # Environment variables (not in git)
```

## How the Scraper Works

The app uses Selenium to automatically scrape events from Eventbrite:

1. **Scheduled Scraping**: Runs every 24 hours via Flask-APScheduler
2. **Headless Mode**: Runs in the background without opening a browser window
3. **Data Extraction**: Pulls event name, date, location, category, image, and description
4. **Database Storage**: Saves events to the database, avoiding duplicates

You can also manually trigger a scrape:
```bash
python verify_scraper.py
```

## Contributing

Contributions are welcome! Here's how you can help:

1. Fork the repository
2. Create a new branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Commit your changes (`git commit -m 'Add some amazing feature'`)
5. Push to the branch (`git push origin feature/amazing-feature`)
6. Open a Pull Request

## License

This project is open source and available under the MIT License.

