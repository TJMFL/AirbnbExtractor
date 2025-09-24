#!/usr/bin/env python3
"""
Airbnb Data Extractor - Production Ready
Extracts comprehensive listing data without browser automation
"""

import requests
import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from bs4 import BeautifulSoup

def extract_airbnb_data(listing_url: str, include_raw_json: bool = False) -> Dict[str, Any]:
    """
    Extract comprehensive data from an Airbnb listing URL.
    
    Args:
        listing_url (str): Full Airbnb listing URL (e.g., https://www.airbnb.com/rooms/48203345)
        include_raw_json (bool): If True, includes raw JSON data in response (larger payload)
    
    Returns:
        Dict containing all extracted listing data with the following structure:
        {
            "success": bool,
            "listing_id": str,
            "url": str,
            "basic_info": {...},
            "pricing": {...},
            "location": {...},
            "host": {...},
            "reviews": {...},
            "amenities": [...],
            "policies": {...},
            "availability": {...},
            "images": [...],
            "error": str (only if success=False)
        }
    
    Example:
        data = extract_airbnb_data("https://www.airbnb.com/rooms/48203345")
        print(f"Rating: {data['reviews']['rating']}")
        print(f"Amenities: {data['amenities']['list']}")
    """
    
    # Initialize response structure
    result = {
        "success": False,
        "listing_id": None,
        "url": listing_url,
        "basic_info": {},
        "pricing": {},
        "location": {},
        "host": {},
        "reviews": {},
        "amenities": {
            "list": [],
            "count": 0,
            "categories": {}
        },
        "policies": {},
        "availability": {},
        "images": [],
        "property_details": {},
        "extracted_at": datetime.now().isoformat()
    }
    
    try:
        # Extract listing ID
        listing_id_match = re.search(r'/rooms/(\d+)', listing_url)
        if not listing_id_match:
            result["error"] = "Invalid Airbnb URL format"
            return result
        
        result["listing_id"] = listing_id_match.group(1)
        
        # Check if listing is likely expired (very long IDs)
        # Note: Some newer listings have longer IDs, so we'll try to fetch them anyway
        # and let the 404/redirect detection handle invalid listings
        if len(result["listing_id"]) > 20:
            result["error"] = "Listing ID appears invalid (too long)"
            return result
        
        # Setup headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
        
        # Make request
        response = requests.get(listing_url, headers=headers, timeout=10)
        
        # Check for invalid responses
        if response.status_code == 404:
            result["error"] = "Listing not found (404)"
            return result
        elif response.status_code == 403:
            result["error"] = "Access forbidden (403) - Listing may be unavailable"
            return result
        
        response.raise_for_status()
        
        # Check for redirects (expired listings)
        if response.url == "https://www.airbnb.com/" or "/homes" in response.url:
            result["error"] = "Listing expired - redirected to home page"
            return result
        
        # Parse HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        html_text = response.text
        
        # Check page title for homepage redirect
        title_tag = soup.find('title')
        if title_tag and "Vacation Rentals" in title_tag.text and "Beach Houses" in title_tag.text:
            result["error"] = "Listing not found - redirected to Airbnb homepage"
            return result
        
        # Check for unavailable listing
        if "isn't available" in html_text or "no longer available" in html_text:
            result["error"] = "Listing is no longer available"
            return result
        
        # Check for "We can't seem to find" error page
        if "We can" in html_text and "find the page" in html_text:
            result["error"] = "Listing page not found"
            return result
        
        # Extract JSON-LD data
        json_ld_data = {}
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            try:
                data = json.loads(script.string)
                if '@type' in data:
                    json_ld_data[data['@type']] = data
            except:
                pass
        
        # Extract from VacationRental schema
        if 'VacationRental' in json_ld_data:
            vr = json_ld_data['VacationRental']
            
            # Basic info
            result["basic_info"]["title"] = vr.get('name', '')
            result["basic_info"]["description"] = vr.get('description', '')
            
            # Images
            if 'image' in vr:
                result["images"] = vr['image'] if isinstance(vr['image'], list) else [vr['image']]
            
            # Location
            result["location"]["latitude"] = vr.get('latitude')
            result["location"]["longitude"] = vr.get('longitude')
            if 'address' in vr:
                result["location"]["city"] = vr['address'].get('addressLocality', '')
            
            # Reviews
            if 'aggregateRating' in vr:
                result["reviews"]["rating"] = float(vr['aggregateRating'].get('ratingValue', 0))
                result["reviews"]["count"] = int(vr['aggregateRating'].get('ratingCount', 0))
            
            # Occupancy
            if 'containsPlace' in vr and 'occupancy' in vr['containsPlace']:
                result["basic_info"]["guest_capacity"] = vr['containsPlace']['occupancy'].get('value')
        
        # Extract from meta tags
        og_title = soup.find('meta', property='og:title')
        if og_title:
            content = og_title.get('content', '')
            # Parse format: "Location · ★Rating · X bedrooms · Y beds · Z bath"
            parts = content.split(' · ')
            for part in parts:
                if 'bedroom' in part:
                    bedrooms = re.search(r'(\d+)', part)
                    if bedrooms:
                        result["basic_info"]["bedrooms"] = int(bedrooms.group(1))
                elif 'bed' in part and 'bedroom' not in part:
                    beds = re.search(r'(\d+)', part)
                    if beds:
                        result["basic_info"]["beds"] = int(beds.group(1))
                elif 'bath' in part:
                    baths = re.search(r'([\d.]+)', part)
                    if baths:
                        result["basic_info"]["bathrooms"] = float(baths.group(1))
        
        # Extract from embedded JSON patterns
        json_patterns = {
            # Basic info
            "property_type": r'"propertyType":\s*"([^"]+)"',
            "room_type": r'"roomType":\s*"([^"]+)"',
            "person_capacity": r'"personCapacity":\s*(\d+)',
            
            # Pricing
            "base_price": r'"basePrice":\s*(\d+)',
            "cleaning_fee": r'"cleaningFee":\s*(\d+)',
            "weekly_discount": r'"weeklyDiscount":\s*([\d.]+)',
            "monthly_discount": r'"monthlyDiscount":\s*([\d.]+)',
            
            # Host
            "host_name": r'"host[_]?[nN]ame":\s*"([^"]+)"',
            "is_superhost": r'"isSuperhost":\s*(true|false)',
            "response_time": r'"responseTime":\s*"([^"]+)"',
            "response_rate": r'"responseRate":\s*([\d.]+)',
            
            # Location
            "country": r'"country":\s*"([^"]+)"',
            "state": r'"state":\s*"([^"]+)"',
            "city": r'"city":\s*"([^"]+)"',
            
            # Policies
            "check_in_time": r'"checkInTime":\s*"([^"]+)"',
            "check_out_time": r'"checkOutTime":\s*"([^"]+)"',
            "cancellation_policy": r'"cancellationPolicy":\s*"([^"]+)"',
            "min_nights": r'"minNights":\s*(\d+)',
            "max_nights": r'"maxNights":\s*(\d+)',
            
            # House Rules
            "pets_allowed": r'"petsAllowed":\s*(true|false)',
            "smoking_allowed": r'"smokingAllowed":\s*(true|false)',
            "events_allowed": r'"eventsAllowed":\s*(true|false)',
            "instant_bookable": r'"instantBookable":\s*(true|false)',
        }
        
        # Extract pattern data
        for key, pattern in json_patterns.items():
            match = re.search(pattern, html_text)
            if match:
                value = match.group(1)
                
                # Organize into categories
                if key in ["property_type", "room_type"]:
                    result["property_details"][key] = value
                elif key in ["person_capacity"]:
                    result["basic_info"]["guest_capacity"] = int(value)
                elif key in ["base_price", "cleaning_fee", "weekly_discount", "monthly_discount"]:
                    if "price" in key or "fee" in key:
                        result["pricing"][key] = int(value)
                    else:
                        result["pricing"][key] = float(value)
                elif key in ["host_name", "is_superhost", "response_time", "response_rate"]:
                    if key == "is_superhost":
                        result["host"][key] = value == "true"
                    elif key == "response_rate":
                        result["host"][key] = float(value)
                    else:
                        result["host"][key.replace("host_", "")] = value
                elif key in ["country", "state", "city"]:
                    result["location"][key] = value
                elif key in ["check_in_time", "check_out_time", "cancellation_policy"]:
                    result["policies"][key] = value
                elif key in ["min_nights", "max_nights"]:
                    result["availability"][key] = int(value)
                elif key in ["pets_allowed", "smoking_allowed", "events_allowed"]:
                    result["policies"][key] = value == "true"
                elif key == "instant_bookable":
                    result["availability"][key] = value == "true"
        
        # Extract amenities
        amenities_data = _extract_amenities(html_text)
        result["amenities"] = amenities_data
        
        # Extract review details if not already found
        if not result["reviews"].get("rating"):
            rating_patterns = [
                r'"avgRating":\s*([\d.]+)',
                r'"starRating":\s*([\d.]+)',
                r'"averageRating":\s*([\d.]+)'
            ]
            for pattern in rating_patterns:
                match = re.search(pattern, html_text)
                if match:
                    result["reviews"]["rating"] = float(match.group(1))
                    break
        
        if not result["reviews"].get("count"):
            count_patterns = [
                r'"reviewsCount":\s*(\d+)',
                r'"review_count":\s*(\d+)',
                r'"numReviews":\s*(\d+)'
            ]
            for pattern in count_patterns:
                match = re.search(pattern, html_text)
                if match:
                    result["reviews"]["count"] = int(match.group(1))
                    break
        
        # Include raw JSON if requested
        if include_raw_json:
            result["raw_json_data"] = json_ld_data
        
        # Mark as successful
        result["success"] = True
        
    except requests.RequestException as e:
        result["error"] = f"Request failed: {str(e)}"
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
    
    return result


def _extract_amenities(html_text: str) -> Dict[str, Any]:
    """
    Extract and categorize amenities from HTML.
    """
    amenities_result = {
        "list": [],
        "count": 0,
        "categories": {
            "basic": [],
            "safety": [],
            "kitchen": [],
            "bathroom": [],
            "bedroom": [],
            "entertainment": [],
            "outdoor": [],
            "parking": [],
            "services": [],
            "family": [],
            "accessibility": []
        }
    }
    
    # Extract amenity IDs and names
    amenities = set()
    
    # Method 1: Look for complete amenities in seeAllAmenitiesGroups (this has ALL amenities)
    groups_pattern = r'"seeAllAmenitiesGroups"(.*?)(?:"section"|"__typename":"Section")'
    groups_match = re.search(groups_pattern, html_text[:600000], re.DOTALL)
    if groups_match:
        # Extract all amenity titles from the groups
        amenity_titles = re.findall(r'"title":"([^"]+)"', groups_match.group(1))
        amenities.update(amenity_titles)
    
    # Method 2: Fallback to preview amenities if groups not found
    if not amenities:
        amenities_match = re.search(r'"amenities":\s*\[(.*?)\]', html_text, re.DOTALL)
        if amenities_match:
            amenity_items = re.findall(r'"([^"]+)"', amenities_match.group(1))
            amenities.update(amenity_items)
    
    # Method 3: Also check previewAmenities
    preview_match = re.search(r'"previewAmenities":\s*\[(.*?)\]', html_text, re.DOTALL)
    if preview_match:
        preview_items = re.findall(r'"([^"]+)"', preview_match.group(1))
        amenities.update(preview_items)
    
    # Pattern 2: Specific amenity mentions
    amenity_keywords = {
        # Basic
        "Wifi": "basic",
        "Air conditioning": "basic",
        "Heating": "basic",
        "TV": "entertainment",
        "Cable TV": "entertainment",
        
        # Kitchen
        "Kitchen": "kitchen",
        "Refrigerator": "kitchen",
        "Microwave": "kitchen",
        "Dishwasher": "kitchen",
        "Coffee maker": "kitchen",
        "Cooking basics": "kitchen",
        
        # Bathroom
        "Hair dryer": "bathroom",
        "Shampoo": "bathroom",
        "Hot water": "bathroom",
        "Towels": "bathroom",
        
        # Bedroom
        "Washer": "services",
        "Dryer": "services",
        "Iron": "bedroom",
        "Hangers": "bedroom",
        "Bed linens": "bedroom",
        
        # Safety
        "Smoke alarm": "safety",
        "Carbon monoxide alarm": "safety",
        "Fire extinguisher": "safety",
        "First aid kit": "safety",
        "Security cameras": "safety",
        
        # Outdoor
        "Pool": "outdoor",
        "Hot tub": "outdoor",
        "BBQ grill": "outdoor",
        "Patio": "outdoor",
        "Garden": "outdoor",
        "Balcony": "outdoor",
        
        # Parking
        "Free parking": "parking",
        "Paid parking": "parking",
        "Street parking": "parking",
        "Garage": "parking",
        
        # Family
        "Crib": "family",
        "High chair": "family",
        "Children's books": "family",
        "Pack 'n Play": "family",
        
        # Services
        "Self check-in": "services",
        "Lockbox": "services",
        "Cleaning available": "services",
        "Luggage dropoff": "services",
        
        # Workspace
        "Dedicated workspace": "services",
        "Laptop friendly": "services",
        
        # Accessibility
        "Wheelchair accessible": "accessibility",
        "Elevator": "accessibility",
        "Step-free access": "accessibility",
        "Wide doorway": "accessibility"
    }
    
    # Clean and categorize amenities
    cleaned_amenities = []
    for amenity in amenities:
        # Skip metadata and non-amenity items
        skip_items = ['icon', 'title', '__typename', 'available', 'Amenity', 'null', 
                     'true', 'false', 'id', 'Group', 'Section']
        if amenity in skip_items or amenity.isdigit():
            continue
        
        # Skip category headers (these are not actual amenities)
        category_headers = ['Bathroom', 'Bedroom and laundry', 'Heating and cooling',
                          'Home safety', 'Internet and office', 'Kitchen and dining',
                          'Location features', 'Outdoor', 'Parking and facilities',
                          'Services', 'Entertainment', 'Family', 'Not included']
        if amenity in category_headers:
            continue
            
        # Handle SYSTEM_ prefixed items
        if amenity.startswith('SYSTEM_'):
            # Convert system codes to readable names
            clean_name = amenity.replace('SYSTEM_', '').replace('_', ' ').title()
            cleaned_amenities.append(clean_name)
        else:
            cleaned_amenities.append(amenity)
    
    # Remove duplicates and sort
    cleaned_amenities = sorted(list(set(cleaned_amenities)))
    
    # Categorize amenities
    for amenity in cleaned_amenities:
        categorized = False
        for keyword, category in amenity_keywords.items():
            if keyword.lower() in amenity.lower():
                amenities_result["categories"][category].append(amenity)
                categorized = True
                break
        
        if not categorized:
            # Default to basic if no category matches
            if amenity and len(amenity) > 2:  # Filter out very short strings
                amenities_result["categories"]["basic"].append(amenity)
    
    amenities_result["list"] = cleaned_amenities
    amenities_result["count"] = len(cleaned_amenities)
    
    return amenities_result


# Convenience function for batch processing
def extract_multiple_listings(urls: List[str], include_raw_json: bool = False) -> List[Dict[str, Any]]:
    """
    Extract data from multiple Airbnb listings.
    
    Args:
        urls: List of Airbnb listing URLs
        include_raw_json: Include raw JSON data in responses
    
    Returns:
        List of extracted data dictionaries
    """
    results = []
    for i, url in enumerate(urls, 1):
        print(f"Processing {i}/{len(urls)}: {url}")
        data = extract_airbnb_data(url, include_raw_json)
        results.append(data)
    return results


# Example usage
if __name__ == "__main__":
    # Test with a single listing
    test_url = "https://www.airbnb.com/rooms/48203345"
    
    print("Extracting Airbnb data...")
    data = extract_airbnb_data(test_url)
    
    if data["success"]:
        print(f"\n✅ Successfully extracted data for listing {data['listing_id']}")
        print(f"\n📊 EXTRACTED DATA:")
        print(f"{'='*50}")
        
        # Basic Info
        print(f"\n🏠 PROPERTY:")
        print(f"  Title: {data['basic_info'].get('title', 'N/A')}")
        print(f"  Type: {data['property_details'].get('property_type', 'N/A')}")
        print(f"  Room Type: {data['property_details'].get('room_type', 'N/A')}")
        print(f"  Capacity: {data['basic_info'].get('guest_capacity', 'N/A')} guests")
        print(f"  Bedrooms: {data['basic_info'].get('bedrooms', 'N/A')}")
        print(f"  Beds: {data['basic_info'].get('beds', 'N/A')}")
        print(f"  Bathrooms: {data['basic_info'].get('bathrooms', 'N/A')}")
        
        # Location
        print(f"\n📍 LOCATION:")
        print(f"  City: {data['location'].get('city', 'N/A')}")
        print(f"  State: {data['location'].get('state', 'N/A')}")
        print(f"  Country: {data['location'].get('country', 'N/A')}")
        print(f"  Coordinates: {data['location'].get('latitude', 'N/A')}, {data['location'].get('longitude', 'N/A')}")
        
        # Reviews
        print(f"\n⭐ REVIEWS:")
        print(f"  Rating: {data['reviews'].get('rating', 'N/A')}")
        print(f"  Count: {data['reviews'].get('count', 'N/A')}")
        
        # Host
        print(f"\n👤 HOST:")
        print(f"  Name: {data['host'].get('name', 'N/A')}")
        print(f"  Superhost: {data['host'].get('is_superhost', 'N/A')}")
        print(f"  Response Time: {data['host'].get('response_time', 'N/A')}")
        print(f"  Response Rate: {data['host'].get('response_rate', 'N/A')}")
        
        # Pricing
        print(f"\n💰 PRICING:")
        for key, value in data['pricing'].items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Policies
        print(f"\n📋 POLICIES:")
        for key, value in data['policies'].items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Availability
        print(f"\n📅 AVAILABILITY:")
        for key, value in data['availability'].items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Amenities
        print(f"\n🛁 AMENITIES: ({data['amenities']['count']} total)")
        if data['amenities']['list']:
            # Show first 10 amenities
            for amenity in data['amenities']['list'][:10]:
                print(f"  • {amenity}")
            if len(data['amenities']['list']) > 10:
                print(f"  ... and {len(data['amenities']['list']) - 10} more")
        
        # Images
        print(f"\n🖼️ IMAGES: {len(data['images'])} available")
        if data['images']:
            print(f"  First image: {data['images'][0][:50]}...")
        
    else:
        print(f"\n❌ Failed to extract data: {data.get('error', 'Unknown error')}")
    
    # Save to JSON file
    output_file = "airbnb_listing_data.json"
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"\n💾 Data saved to: {output_file}")