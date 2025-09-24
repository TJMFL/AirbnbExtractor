// API Configuration
const API_URL = window.location.hostname === 'localhost' 
    ? 'http://localhost:10000' 
    : 'https://bnbextractor-api.onrender.com';

let currentData = null;

// Loading messages for user engagement
const loadingMessages = [
    "Extracting listing data...",
    "Analyzing property details...",
    "Evaluating amenities...",
    "Processing review data...",
    "Generating insights...",
    "Finalizing analysis..."
];

// Use example URL
function useExample() {
    document.getElementById('urlInput').value = 'https://www.airbnb.com/rooms/48203345';
    analyzeListing();
}

// Main analysis function
async function analyzeListing() {
    const urlInput = document.getElementById('urlInput');
    const url = urlInput.value.trim();
    
    // Validate URL
    if (!url) {
        showError('Please enter an Airbnb listing URL');
        return;
    }
    
    if (!url.includes('airbnb.com/rooms/')) {
        showError('Please enter a valid Airbnb listing URL (e.g., https://www.airbnb.com/rooms/123456)');
        return;
    }
    
    // Update UI
    document.getElementById('analyzeBtn').classList.add('loading');
    document.getElementById('analyzeBtn').disabled = true;
    showLoading();
    
    try {
        // Start loading animation
        animateLoadingText();
        
        // Make API request
        const response = await fetch(`${API_URL}/api/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url: url })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to analyze listing');
        }
        
        if (data.success) {
            currentData = data;
            displayResults(data);
        } else {
            throw new Error(data.error || 'Analysis failed');
        }
        
    } catch (error) {
        console.error('Analysis error:', error);
        showError(error.message || 'Failed to analyze listing. Please try again.');
    } finally {
        document.getElementById('analyzeBtn').classList.remove('loading');
        document.getElementById('analyzeBtn').disabled = false;
    }
}

// Animate loading text
function animateLoadingText() {
    let messageIndex = 0;
    const loadingText = document.querySelector('.loading-text');
    
    const interval = setInterval(() => {
        if (loadingText && !document.getElementById('loadingSection').classList.contains('hidden')) {
            loadingText.textContent = loadingMessages[messageIndex];
            messageIndex = (messageIndex + 1) % loadingMessages.length;
        } else {
            clearInterval(interval);
        }
    }, 1500);
}

// Show loading state
function showLoading() {
    document.getElementById('loadingSection').classList.remove('hidden');
    document.getElementById('errorSection').classList.add('hidden');
    document.getElementById('resultsSection').classList.add('hidden');
}

// Show error state
function showError(message) {
    document.getElementById('errorMessage').textContent = message;
    document.getElementById('errorSection').classList.remove('hidden');
    document.getElementById('loadingSection').classList.add('hidden');
    document.getElementById('resultsSection').classList.add('hidden');
}

// Display analysis results
function displayResults(data) {
    document.getElementById('loadingSection').classList.add('hidden');
    document.getElementById('errorSection').classList.add('hidden');
    document.getElementById('resultsSection').classList.remove('hidden');
    
    // Scroll to results
    document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });
    
    // Display score with animation
    const analysis = data.analysis || {};
    const summary = analysis.summary || {};
    const score = summary.overall_score || 0;
    
    animateScore(score);
    
    // Display tier
    const tierBadge = document.getElementById('tierBadge');
    tierBadge.textContent = summary.tier || 'Analyzing...';
    tierBadge.style.backgroundColor = summary.tier_color || '#717171';
    
    // Display listing title
    document.getElementById('listingTitle').textContent = 
        data.basic_info?.title || 'Airbnb Listing';
    
    // Display quick stats
    document.getElementById('ratingValue').textContent = 
        data.reviews?.rating ? `⭐ ${data.reviews.rating}` : 'N/A';
    document.getElementById('reviewCount').textContent = 
        data.reviews?.count || '0';
    document.getElementById('amenityCount').textContent = 
        data.amenities?.count || '0';
    
    // Display basic info
    displayBasicInfo(data);
    
    // Display strengths
    displayStrengths(analysis.strengths || []);
    
    // Display improvements
    displayImprovements(analysis.improvements || []);
    
    // Display amenities
    displayAmenities(data.amenities || {});
    
    // Display images
    displayImages(data.images || []);
}

// Animate score circle
function animateScore(score) {
    const scoreValue = document.getElementById('scoreValue');
    const scoreCircle = document.getElementById('scoreCircle');
    
    // Animate number
    let currentScore = 0;
    const increment = score / 50;
    const timer = setInterval(() => {
        currentScore += increment;
        if (currentScore >= score) {
            currentScore = score;
            clearInterval(timer);
        }
        scoreValue.textContent = Math.round(currentScore);
    }, 20);
    
    // Animate circle
    const circumference = 2 * Math.PI * 90;
    const offset = circumference - (score / 100 * circumference);
    
    setTimeout(() => {
        scoreCircle.style.strokeDashoffset = offset;
        
        // Update color based on score
        if (score >= 80) {
            scoreCircle.style.stroke = '#10b981';
        } else if (score >= 60) {
            scoreCircle.style.stroke = '#f59e0b';
        } else {
            scoreCircle.style.stroke = '#ef4444';
        }
    }, 100);
}

// Display basic information
function displayBasicInfo(data) {
    const basicInfo = document.getElementById('basicInfo');
    basicInfo.innerHTML = '';
    
    const info = data.basic_info || {};
    const details = data.property_details || {};
    const location = data.location || {};
    
    const fields = [
        { label: 'Property Type', value: details.property_type || details.room_type },
        { label: 'Bedrooms', value: info.bedrooms },
        { label: 'Beds', value: info.beds },
        { label: 'Bathrooms', value: info.bathrooms },
        { label: 'Guest Capacity', value: info.guest_capacity },
        { label: 'Location', value: location.city || location.state || location.country },
    ];
    
    fields.forEach(field => {
        if (field.value) {
            const item = document.createElement('div');
            item.className = 'info-item';
            item.innerHTML = `
                <div class="info-label">${field.label}</div>
                <div class="info-value">${field.value}</div>
            `;
            basicInfo.appendChild(item);
        }
    });
}

// Display strengths
function displayStrengths(strengths) {
    const list = document.getElementById('strengthsList');
    list.innerHTML = '';
    
    if (strengths.length === 0) {
        list.innerHTML = '<li>No significant strengths identified</li>';
        return;
    }
    
    strengths.forEach(strength => {
        const li = document.createElement('li');
        li.innerHTML = `<strong>${strength.category}:</strong> ${strength.point}`;
        list.appendChild(li);
    });
}

// Display improvements
function displayImprovements(improvements) {
    const container = document.getElementById('improvementsList');
    container.innerHTML = '';
    
    if (improvements.length === 0) {
        container.innerHTML = '<p>Great job! No major improvements needed.</p>';
        return;
    }
    
    improvements.forEach(improvement => {
        const div = document.createElement('div');
        div.className = 'improvement-item';
        div.innerHTML = `
            <div class="improvement-category">${improvement.category}</div>
            <div class="improvement-issue">${improvement.issue}</div>
            <div class="improvement-suggestion">💡 ${improvement.suggestion}</div>
        `;
        container.appendChild(div);
    });
}

// Display amenities
function displayAmenities(amenities) {
    const container = document.getElementById('amenitiesAnalysis');
    container.innerHTML = '';
    
    if (!amenities.count) {
        container.innerHTML = '<p>No amenities data available</p>';
        return;
    }
    
    // Summary
    const summary = document.createElement('div');
    summary.innerHTML = `<p><strong>Total Amenities:</strong> ${amenities.count}</p>`;
    container.appendChild(summary);
    
    // Categories
    if (amenities.categories) {
        const categoriesDiv = document.createElement('div');
        categoriesDiv.className = 'amenity-categories';
        
        Object.entries(amenities.categories).forEach(([category, items]) => {
            if (items && items.length > 0) {
                const categoryDiv = document.createElement('div');
                categoryDiv.className = 'amenity-category';
                categoryDiv.innerHTML = `
                    <h4>${category.charAt(0).toUpperCase() + category.slice(1)}</h4>
                    <ul class="amenity-list">
                        ${items.slice(0, 5).map(item => `<li>${item}</li>`).join('')}
                        ${items.length > 5 ? `<li>...and ${items.length - 5} more</li>` : ''}
                    </ul>
                `;
                categoriesDiv.appendChild(categoryDiv);
            }
        });
        
        container.appendChild(categoriesDiv);
    }
}

// Display images
function displayImages(images) {
    const container = document.getElementById('imagesPreview');
    container.innerHTML = '';
    
    if (!images || images.length === 0) {
        container.innerHTML = '<p>No images available</p>';
        return;
    }
    
    // Show first 6 images
    images.slice(0, 6).forEach(imageUrl => {
        const div = document.createElement('div');
        div.className = 'image-preview';
        div.innerHTML = `<img src="${imageUrl}" alt="Listing image" loading="lazy">`;
        container.appendChild(div);
    });
    
    if (images.length > 6) {
        const moreDiv = document.createElement('div');
        moreDiv.className = 'image-preview';
        moreDiv.style.display = 'flex';
        moreDiv.style.alignItems = 'center';
        moreDiv.style.justifyContent = 'center';
        moreDiv.style.background = '#f7f7f7';
        moreDiv.innerHTML = `<p>+${images.length - 6} more images</p>`;
        container.appendChild(moreDiv);
    }
}

// Download report as JSON
function downloadReport() {
    if (!currentData) return;
    
    const dataStr = JSON.stringify(currentData, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    
    const exportName = `airbnb-analysis-${currentData.listing_id || 'report'}.json`;
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportName);
    linkElement.click();
}

// Reset the analyzer
function resetAnalyzer() {
    document.getElementById('urlInput').value = '';
    document.getElementById('resultsSection').classList.add('hidden');
    document.getElementById('errorSection').classList.add('hidden');
    document.getElementById('loadingSection').classList.add('hidden');
    currentData = null;
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Check API health
    fetch(`${API_URL}/api/health`)
        .then(response => response.json())
        .then(data => {
            console.log('API Status:', data.status);
        })
        .catch(error => {
            console.error('API not reachable:', error);
        });
});