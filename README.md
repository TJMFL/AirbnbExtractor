# Airbnb Listing Analyzer

A free AI-powered tool to analyze Airbnb listings and provide actionable insights to improve performance.

## Features

- 🔍 **Complete Data Extraction**: Extracts 60+ data points from any Airbnb listing
- 📊 **AI-Powered Analysis**: Generates insights on strengths and improvements
- ⚡ **No Browser Required**: Fast extraction using server-side rendered content
- 💯 **Performance Scoring**: Overall score based on multiple factors
- 🖼️ **Image Preview**: Shows main listing images
- 📥 **Downloadable Reports**: Export analysis as JSON

## Tech Stack

- **Backend**: Python Flask API
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **Extraction**: BeautifulSoup4 + Requests
- **Deployment**: Render.com
- **Caching**: In-memory (Redis ready)

## Local Development

### Prerequisites

- Python 3.9+
- pip

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
python app.py
```

The API will run on http://localhost:10000

### Frontend Setup

```bash
cd frontend
# Open index.html in browser or use a local server
python -m http.server 8000
```

Visit http://localhost:8000

## API Endpoints

### POST /api/analyze
Analyzes an Airbnb listing.

Request:
```json
{
  "url": "https://www.airbnb.com/rooms/123456"
}
```

Response:
```json
{
  "success": true,
  "listing_id": "123456",
  "basic_info": {...},
  "reviews": {...},
  "amenities": {...},
  "analysis": {
    "summary": {...},
    "strengths": [...],
    "improvements": [...],
    "score": {...}
  }
}
```

### GET /api/health
Health check endpoint.

## Deployment on Render

1. Fork this repository
2. Connect to Render
3. Deploy using the `render.yaml` configuration
4. Set environment variables if needed

## Data Extracted

- **Basic Info**: Title, bedrooms, beds, bathrooms, guest capacity
- **Location**: City, state, country, coordinates
- **Reviews**: Rating, review count
- **Host**: Name, Superhost status, response time
- **Pricing**: Base price, discounts
- **Amenities**: 60+ amenities categorized
- **Policies**: Check-in/out, cancellation, house rules
- **Images**: Main listing photos

## Limitations

- Rate limiting: 2 seconds between requests
- Cache: 24 hours per listing
- Images: Only preview images (not full gallery)
- No real-time availability calendar

## Legal Notice

This tool is for educational purposes only. Not affiliated with Airbnb. Users are responsible for compliance with Airbnb's Terms of Service.

## Contributing

Pull requests are welcome! Please read the contributing guidelines first.

## License

MIT License - See LICENSE file for details