#!/usr/bin/env python3
"""
Airbnb Listing Analyzer API
Provides REST endpoints for analyzing Airbnb listings
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from airbnb_data_extractor import extract_airbnb_data
import os
import json
import hashlib
import time
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Allow frontend to call this API

# Simple in-memory cache (for demo - use Redis in production)
cache = {}

def get_cache_key(url):
    """Generate cache key from URL"""
    return hashlib.md5(url.encode()).hexdigest()

def generate_ai_analysis(data):
    """
    Generate AI-powered insights from the listing data.
    This is a simplified version - you can integrate OpenAI API here.
    """
    analysis = {
        "summary": {},
        "strengths": [],
        "improvements": [],
        "score": {},
        "competitor_insights": {}
    }
    
    # Analyze basic info
    if data.get('basic_info'):
        info = data['basic_info']
        
        # Title analysis
        title = info.get('title', '')
        if title:
            if len(title) < 30:
                analysis['improvements'].append({
                    "category": "Title",
                    "issue": "Title is too short",
                    "suggestion": "Add more descriptive keywords to improve searchability"
                })
            elif len(title) > 50:
                analysis['strengths'].append({
                    "category": "Title",
                    "point": "Detailed, descriptive title"
                })
        
        # Capacity analysis
        capacity = info.get('guest_capacity', 0)
        bedrooms = info.get('bedrooms', 0)
        if capacity and bedrooms:
            if capacity > bedrooms * 2.5:
                analysis['strengths'].append({
                    "category": "Space",
                    "point": f"Good guest capacity ({capacity}) for {bedrooms} bedrooms"
                })
    
    # Review analysis
    if data.get('reviews'):
        rating = data['reviews'].get('rating', 0)
        count = data['reviews'].get('count', 0)
        
        if rating:
            analysis['summary']['rating'] = rating
            analysis['summary']['review_count'] = count
            
            if rating >= 4.8:
                analysis['strengths'].append({
                    "category": "Reviews",
                    "point": f"Excellent rating of {rating} stars"
                })
                analysis['score']['reviews'] = 95
            elif rating >= 4.5:
                analysis['strengths'].append({
                    "category": "Reviews",
                    "point": f"Good rating of {rating} stars"
                })
                analysis['score']['reviews'] = 80
            else:
                analysis['improvements'].append({
                    "category": "Reviews",
                    "issue": f"Rating of {rating} is below market average",
                    "suggestion": "Focus on addressing common guest complaints"
                })
                analysis['score']['reviews'] = 60
            
            if count < 10:
                analysis['improvements'].append({
                    "category": "Reviews",
                    "issue": "Low review count",
                    "suggestion": "Consider offering introductory discounts to build reviews"
                })
    
    # Amenity analysis
    if data.get('amenities'):
        amenity_count = data['amenities'].get('count', 0)
        amenity_list = data['amenities'].get('list', [])
        
        analysis['summary']['amenity_count'] = amenity_count
        
        # Check for essential amenities
        essential = ['Wifi', 'Kitchen', 'Washer', 'Air conditioning', 'Heating']
        missing_essential = []
        for item in essential:
            if not any(item.lower() in amenity.lower() for amenity in amenity_list):
                missing_essential.append(item)
        
        if amenity_count > 40:
            analysis['strengths'].append({
                "category": "Amenities",
                "point": f"Excellent amenity selection ({amenity_count} amenities)"
            })
            analysis['score']['amenities'] = 90
        elif amenity_count > 25:
            analysis['strengths'].append({
                "category": "Amenities",
                "point": f"Good amenity selection ({amenity_count} amenities)"
            })
            analysis['score']['amenities'] = 75
        else:
            analysis['improvements'].append({
                "category": "Amenities",
                "issue": f"Limited amenities ({amenity_count})",
                "suggestion": "Consider adding more amenities to compete with similar listings"
            })
            analysis['score']['amenities'] = 50
        
        if missing_essential:
            analysis['improvements'].append({
                "category": "Amenities",
                "issue": f"Missing essential amenities: {', '.join(missing_essential)}",
                "suggestion": "Add these amenities or clearly explain alternatives"
            })
    
    # Host analysis
    if data.get('host'):
        host = data['host']
        if host.get('is_superhost'):
            analysis['strengths'].append({
                "category": "Host",
                "point": "Superhost status"
            })
            analysis['score']['host'] = 100
        else:
            analysis['improvements'].append({
                "category": "Host",
                "issue": "Not a Superhost",
                "suggestion": "Work towards Superhost status for better visibility"
            })
            analysis['score']['host'] = 70
    
    # Calculate overall score
    scores = list(analysis['score'].values())
    if scores:
        analysis['summary']['overall_score'] = round(sum(scores) / len(scores))
    else:
        analysis['summary']['overall_score'] = 0
    
    # Performance tier
    overall = analysis['summary'].get('overall_score', 0)
    if overall >= 90:
        analysis['summary']['tier'] = 'Excellent'
        analysis['summary']['tier_color'] = '#10b981'
    elif overall >= 75:
        analysis['summary']['tier'] = 'Good'
        analysis['summary']['tier_color'] = '#3b82f6'
    elif overall >= 60:
        analysis['summary']['tier'] = 'Average'
        analysis['summary']['tier_color'] = '#f59e0b'
    else:
        analysis['summary']['tier'] = 'Needs Improvement'
        analysis['summary']['tier_color'] = '#ef4444'
    
    return analysis

@app.route('/')
def index():
    """Serve the main page"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/api/analyze', methods=['POST', 'OPTIONS'])
def analyze_listing():
    """Analyze an Airbnb listing"""
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        data = request.json
        listing_url = data.get('url')
        
        if not listing_url:
            return jsonify({
                "success": False,
                "error": "No URL provided"
            }), 400
        
        # Validate URL
        if 'airbnb.com/rooms/' not in listing_url:
            return jsonify({
                "success": False,
                "error": "Invalid Airbnb URL. Please provide a URL like: https://www.airbnb.com/rooms/123456"
            }), 400
        
        logger.info(f"Analyzing listing: {listing_url}")
        
        # Check cache
        cache_key = get_cache_key(listing_url)
        if cache_key in cache:
            cached_data, cached_time = cache[cache_key]
            # Cache for 24 hours
            if time.time() - cached_time < 86400:
                logger.info("Returning cached data")
                cached_data['from_cache'] = True
                return jsonify(cached_data)
        
        # Extract data
        logger.info("Extracting data from Airbnb...")
        result = extract_airbnb_data(listing_url)
        
        if result['success']:
            # Generate AI analysis
            logger.info("Generating analysis...")
            result['analysis'] = generate_ai_analysis(result)
            
            # Add metadata
            result['analyzed_at'] = datetime.now().isoformat()
            result['from_cache'] = False
            
            # Cache the result
            cache[cache_key] = (result, time.time())
            
            # Remove raw JSON data to reduce response size
            if 'raw_json_data' in result:
                del result['raw_json_data']
            
            return jsonify(result)
        else:
            logger.error(f"Extraction failed: {result.get('error')}")
            return jsonify({
                "success": False,
                "error": result.get('error', 'Failed to extract listing data')
            }), 400
            
    except Exception as e:
        logger.error(f"Error analyzing listing: {str(e)}")
        return jsonify({
            "success": False,
            "error": f"Server error: {str(e)}"
        }), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "cache_size": len(cache)
    })

@app.route('/api/stats', methods=['GET'])
def stats():
    """Get API statistics"""
    return jsonify({
        "cache_entries": len(cache),
        "status": "operational"
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port, debug=False)