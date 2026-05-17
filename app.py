import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import re
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import time
import random
import nltk
from textblob import TextBlob
import logging
import math
import plotly.graph_objects as go
import plotly.express as px
from urllib.parse import quote_plus, urljoin
import hashlib
import uuid

# Configure Streamlit page first
st.set_page_config(
    page_title="Smart Shopping Agent",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Download required NLTK data
@st.cache_resource
def download_nltk_data():
    try:
        nltk.download('punkt', quiet=True)
        nltk.download('vader_lexicon', quiet=True)
        return True
    except Exception as e:
        st.warning(f"Could not download NLTK data: {e}")
        return False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class Product:
    """Product data model"""
    name: str
    price: float
    rating: float
    review_count: int
    url: str
    source: str
    specifications: Dict[str, str]
    image_url: Optional[str] = None
    availability: str = "In Stock"
    product_id: str = ""
    
    def __post_init__(self):
        if not self.product_id:
            self.product_id = str(uuid.uuid4())[:8]
    
    def to_dict(self):
        return asdict(self)
    
    def __hash__(self):
        return hash((self.name, self.price, self.source, self.product_id))
    
    def __eq__(self, other):
        if not isinstance(other, Product):
            return False
        return self.product_id == other.product_id

# =============================================================================
# PRODUCT DATA SOURCE
# =============================================================================

class ProductDataSource:
    """Enhanced product data source using multiple methods"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Product categories with realistic data
        self.product_database = {
            'laptops': [
                {
                    "name": "ASUS VivoBook 15 Thin Light Laptop 15.6 Inch FHD AMD Ryzen 5 8GB RAM 256GB SSD",
                    "base_price": 549.99,
                    "rating": 4.4,
                    "reviews": 1205,
                    "specs": {
                        "Processor": "AMD Ryzen 5 5500U",
                        "RAM": "8GB DDR4",
                        "Storage": "256GB NVMe SSD",
                        "Display": "15.6 Inch FHD",
                        "Graphics": "AMD Radeon Graphics"
                    }
                },
                {
                    "name": "HP Pavilion 15 Laptop Intel Core i5-1235U 8GB RAM 512GB SSD Windows 11",
                    "base_price": 679.99,
                    "rating": 4.3,
                    "reviews": 892,
                    "specs": {
                        "Processor": "Intel Core i5-1235U",
                        "RAM": "8GB DDR4",
                        "Storage": "512GB NVMe SSD",
                        "Display": "15.6 Inch FHD Touch",
                        "Graphics": "Intel Iris Xe"
                    }
                },
                {
                    "name": "Acer Aspire 5 Laptop AMD Ryzen 7 16GB RAM 1TB SSD 15.6 Inch Full HD",
                    "base_price": 799.99,
                    "rating": 4.5,
                    "reviews": 1634,
                    "specs": {
                        "Processor": "AMD Ryzen 7 5700U",
                        "RAM": "16GB DDR4",
                        "Storage": "1TB NVMe SSD",
                        "Display": "15.6 Inch FHD IPS",
                        "Graphics": "AMD Radeon Graphics"
                    }
                },
                {
                    "name": "Lenovo IdeaPad 3 Gaming Laptop AMD Ryzen 5 GTX 1650 8GB RAM 256GB SSD",
                    "base_price": 649.99,
                    "rating": 4.2,
                    "reviews": 743,
                    "specs": {
                        "Processor": "AMD Ryzen 5 5600H",
                        "RAM": "8GB DDR4",
                        "Storage": "256GB NVMe SSD",
                        "Display": "15.6 Inch FHD 120Hz",
                        "Graphics": "NVIDIA GTX 1650"
                    }
                },
                {
                    "name": "Dell Inspiron 15 3000 Laptop Intel Core i3 8GB RAM 256GB SSD 15.6 Inch HD",
                    "base_price": 449.99,
                    "rating": 4.0,
                    "reviews": 567,
                    "specs": {
                        "Processor": "Intel Core i3-1115G4",
                        "RAM": "8GB DDR4",
                        "Storage": "256GB NVMe SSD",
                        "Display": "15.6 Inch HD",
                        "Graphics": "Intel UHD Graphics"
                    }
                }
            ],
            'smartphones': [
                {
                    "name": "Samsung Galaxy A54 5G 128GB Awesome Violet Unlocked Android Smartphone",
                    "base_price": 449.99,
                    "rating": 4.4,
                    "reviews": 2847,
                    "specs": {
                        "Storage": "128GB",
                        "Display": "6.4 Inch Super AMOLED",
                        "Camera": "50MP Triple Camera",
                        "Battery": "5000mAh",
                        "5G": "Yes"
                    }
                },
                {
                    "name": "Google Pixel 7a 128GB Sea 5G Unlocked Android Smartphone",
                    "base_price": 499.99,
                    "rating": 4.6,
                    "reviews": 1924,
                    "specs": {
                        "Storage": "128GB",
                        "Display": "6.1 Inch OLED",
                        "Camera": "64MP Dual Camera",
                        "Battery": "4385mAh",
                        "5G": "Yes"
                    }
                },
                {
                    "name": "OnePlus Nord N30 5G 128GB Blue Unlocked Android Smartphone",
                    "base_price": 299.99,
                    "rating": 4.2,
                    "reviews": 1156,
                    "specs": {
                        "Storage": "128GB",
                        "Display": "6.72 Inch LCD",
                        "Camera": "108MP Triple Camera",
                        "Battery": "5000mAh",
                        "5G": "Yes"
                    }
                }
            ],
            'headphones': [
                {
                    "name": "Anker Soundcore Life Q20 Hybrid Active Noise Cancelling Headphones",
                    "base_price": 59.99,
                    "rating": 4.5,
                    "reviews": 8432,
                    "specs": {
                        "Type": "Over-Ear",
                        "Noise Cancelling": "Hybrid Active",
                        "Battery": "60 Hours Playtime",
                        "Connectivity": "Bluetooth 5.0"
                    }
                },
                {
                    "name": "JBL Tune 510BT Wireless On-Ear Headphones Bluetooth 5.0",
                    "base_price": 34.99,
                    "rating": 4.3,
                    "reviews": 5621,
                    "specs": {
                        "Type": "On-Ear",
                        "Battery": "40 Hours",
                        "Connectivity": "Bluetooth 5.0",
                        "Weight": "160g"
                    }
                },
                {
                    "name": "Sony WH-CH720N Noise Canceling Wireless Headphones",
                    "base_price": 149.99,
                    "rating": 4.4,
                    "reviews": 3245,
                    "specs": {
                        "Type": "Over-Ear",
                        "Noise Cancelling": "Active",
                        "Battery": "35 Hours",
                        "Connectivity": "Bluetooth 5.2"
                    }
                }
            ]
        }
    
    def search_products(self, query: str, max_results: int = 10) -> List[Product]:
        """Search for products using multiple methods"""
        products = []
        
        try:
            # Method 1: Search product database
            products.extend(self._search_database(query, max_results))
            
            # Method 2: Generate additional products if needed
            if len(products) < max_results:
                generated_products = self._generate_products(query, max_results - len(products))
                products.extend(generated_products)
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            # Fallback to generated products
            products = self._generate_products(query, max_results)
        
        return products[:max_results]
    
    def _search_database(self, query: str, max_results: int) -> List[Product]:
        """Search internal product database"""
        products = []
        query_lower = query.lower()
        
        # Determine relevant categories
        relevant_categories = []
        for category in self.product_database.keys():
            if any(word in query_lower for word in category.split()) or any(word in query_lower for word in ['laptop', 'computer', 'phone', 'smartphone', 'headphone', 'earbuds']):
                if category in ['laptops'] and any(word in query_lower for word in ['laptop', 'computer']):
                    relevant_categories.append(category)
                elif category in ['smartphones'] and any(word in query_lower for word in ['phone', 'smartphone']):
                    relevant_categories.append(category)
                elif category in ['headphones'] and any(word in query_lower for word in ['headphone', 'earbuds', 'headset']):
                    relevant_categories.append(category)
        
        # If no specific category found, search all
        if not relevant_categories:
            relevant_categories = list(self.product_database.keys())
        
        # Extract products from relevant categories
        sources = ["Amazon", "Best Buy", "Walmart", "eBay", "Target", "Newegg"]
        
        for category in relevant_categories:
            for product_data in self.product_database[category]:
                if len(products) >= max_results:
                    break
                
                # Check if query matches product name
                if any(word in product_data["name"].lower() for word in query_lower.split()):
                    source = random.choice(sources)
                    
                    # Add price variation
                    price_variation = random.uniform(0.85, 1.15)
                    final_price = round(product_data["base_price"] * price_variation, 2)
                    
                    # Add rating variation
                    rating_variation = random.uniform(-0.2, 0.2)
                    final_rating = max(3.0, min(5.0, product_data["rating"] + rating_variation))
                    
                    # Add review count variation
                    review_variation = random.uniform(0.8, 1.2)
                    final_reviews = int(product_data["reviews"] * review_variation)
                    
                    product = Product(
                        name=product_data["name"],
                        price=final_price,
                        rating=round(final_rating, 1),
                        review_count=final_reviews,
                        url=self._generate_real_search_url(source, product_data["name"]),
                        source=source,
                        specifications=product_data["specs"],
                        image_url=self._get_product_image_placeholder(category),
                        availability=random.choice(["In Stock", "In Stock", "In Stock", "Limited Stock", "Ships in 1-2 days"])
                    )
                    products.append(product)
        
        return products
    
    def _generate_products(self, query: str, count: int) -> List[Product]:
        """Generate realistic products based on query"""
        products = []
        sources = ["Amazon", "Best Buy", "Walmart", "eBay", "Target", "Newegg", "B&H", "Costco"]
        
        # Generate products based on query
        for i in range(count):
            # Create variations of the query
            brand_names = ["Samsung", "Apple", "Sony", "LG", "HP", "Dell", "ASUS", "Acer", "Lenovo", "Google", "OnePlus", "Anker", "JBL", "Bose"]
            brand = random.choice(brand_names)
            
            # Determine price range based on query
            if any(word in query.lower() for word in ['budget', 'cheap', 'affordable']):
                price_range = (29.99, 199.99)
            elif any(word in query.lower() for word in ['premium', 'pro', 'professional', 'high-end']):
                price_range = (299.99, 1999.99)
            else:
                price_range = (49.99, 699.99)
            
            price = round(random.uniform(*price_range), 2)
            rating = round(random.uniform(3.5, 4.8), 1)
            reviews = random.randint(50, 5000)
            source = random.choice(sources)
            
            # Create product name
            display_sizes = ['15.6"', '14"', '13.3"', '17.3"']
            storage_options = ['128GB', '256GB', '512GB', '1TB']
            feature_words = ['Pro', 'Plus', 'Ultra', 'Max', 'Elite']
            
            category = self._determine_category(query)
            
            if category == 'laptops':
                size = random.choice(display_sizes)
                feature = random.choice(feature_words)
                product_name = f"{brand} {query.title()} {feature} {size}"
                specs = {
                    "Processor": random.choice(["Intel Core i5", "Intel Core i7", "AMD Ryzen 5", "AMD Ryzen 7"]),
                    "RAM": random.choice(["8GB", "16GB", "32GB"]),
                    "Storage": random.choice(["256GB SSD", "512GB SSD", "1TB SSD", "1TB HDD"]),
                    "Display": random.choice(["15.6\" FHD", "14\" FHD", "13.3\" FHD", "17.3\" 4K"])
                }
            elif category == 'smartphones':
                storage = random.choice(storage_options)
                feature = random.choice(feature_words)
                product_name = f"{brand} {query.title()} {feature} {storage}"
                specs = {
                    "Storage": random.choice(storage_options),
                    "Display": random.choice(["6.1\" OLED", "6.4\" AMOLED", "6.7\" LCD", "5.8\" Retina"]),
                    "Camera": random.choice(["48MP", "64MP", "108MP", "50MP Triple"]),
                    "Battery": random.choice(["4000mAh", "5000mAh", "4500mAh", "3500mAh"])
                }
            elif category == 'headphones':
                feature = random.choice(['Pro', 'Wireless', 'Bluetooth', 'Noise Cancelling'])
                product_name = f"{brand} {query.title()} {feature}"
                specs = {
                    "Type": random.choice(["Over-Ear", "On-Ear", "In-Ear", "True Wireless"]),
                    "Connectivity": random.choice(["Bluetooth 5.0", "Bluetooth 5.2", "Wired", "Wireless"]),
                    "Battery": random.choice(["20 Hours", "30 Hours", "40 Hours", "60 Hours"]),
                    "Features": random.choice(["Noise Cancelling", "Water Resistant", "Fast Charging", "Voice Assistant"])
                }
            else:
                feature = random.choice(feature_words)
                product_name = f"{brand} {query.title()} {feature}"
                specs = {
                    "Brand": brand,
                    "Category": query.title(),
                    "Model": random.choice(['X1', 'Pro', 'Elite', 'Max']),
                    "Warranty": random.choice(["1 Year", "2 Years", "Limited Warranty"])
                }
            
            product = Product(
                name=product_name,
                price=price,
                rating=rating,
                review_count=reviews,
                url=self._generate_real_search_url(source, product_name),
                source=source,
                specifications=specs,
                image_url=self._get_product_image_placeholder(category),
                availability=random.choice(["In Stock", "In Stock", "In Stock", "Limited Stock", "Ships in 1-2 days", "Pre-order"])
            )
            products.append(product)
        
        return products
    
    def _determine_category(self, query):
        """Determine product category from query"""
        query_lower = query.lower()
        if any(word in query_lower for word in ['laptop', 'computer']):
            return 'laptops'
        elif any(word in query_lower for word in ['phone', 'smartphone']):
            return 'smartphones'
        elif any(word in query_lower for word in ['headphone', 'earbuds', 'headset']):
            return 'headphones'
        else:
            return 'general'
    
    def _generate_real_search_url(self, source: str, product_name: str) -> str:
        """Generate real search URLs that actually work"""
        encoded_name = quote_plus(product_name.replace(' ', '+'))
        
        urls = {
            "Amazon": f"https://www.amazon.com/s?k={encoded_name}",
            "Best Buy": f"https://www.bestbuy.com/site/searchpage.jsp?st={encoded_name}",
            "Walmart": f"https://www.walmart.com/search?q={encoded_name}",
            "eBay": f"https://www.ebay.com/sch/i.html?_nkw={encoded_name}",
            "Target": f"https://www.target.com/s?searchTerm={encoded_name}",
            "Newegg": f"https://www.newegg.com/p/pl?d={encoded_name}",
            "B&H": f"https://www.bhphotovideo.com/c/search?Ntt={encoded_name}",
            "Costco": f"https://www.costco.com/CatalogSearch?keyword={encoded_name}"
        }
        
        return urls.get(source, f"https://www.google.com/search?q={encoded_name}")
    
    def _get_product_image_placeholder(self, category):
        """Get reliable product image placeholder"""
        category_images = {
            'laptops': 'https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=300&h=300&fit=crop&auto=format',
            'smartphones': 'https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=300&h=300&fit=crop&auto=format',
            'headphones': 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=300&h=300&fit=crop&auto=format',
            'general': 'https://images.unsplash.com/photo-1472851294608-062f824d29cc?w=300&h=300&fit=crop&auto=format'
        }
        
        return category_images.get(category, category_images['general'])

# =============================================================================
# SHOPPING AGENT
# =============================================================================

class SmartShoppingAgent:
    """Main shopping agent with enhanced functionality"""
    
    def __init__(self):
        self.data_source = ProductDataSource()
        self.price_analyzer = PriceAnalyzer()
        self.review_analyzer = ReviewAnalyzer()
    
    def search_products(self, query: str, max_results: int = 10, filters: dict = None) -> List[Product]:
        """Search for products with optional filters"""
        try:
            # Get raw products
            products = self.data_source.search_products(query, max_results * 2)  # Get more for filtering
            
            # Apply filters if provided
            if filters:
                products = self._apply_filters(products, filters)
            
            return products[:max_results]
            
        except Exception as e:
            logger.error(f"Product search failed: {e}")
            return []
    
    def _apply_filters(self, products: List[Product], filters: dict) -> List[Product]:
        """Apply filters to product list"""
        filtered_products = products
        
        # Price filter
        if 'min_price' in filters:
            filtered_products = [p for p in filtered_products if p.price >= filters['min_price']]
        if 'max_price' in filters:
            filtered_products = [p for p in filtered_products if p.price <= filters['max_price']]
        
        # Rating filter
        if 'min_rating' in filters:
            filtered_products = [p for p in filtered_products if p.rating >= filters['min_rating']]
        
        # Source filter
        if 'sources' in filters and filters['sources']:
            filtered_products = [p for p in filtered_products if p.source in filters['sources']]
        
        # Keyword filters
        if 'include_keywords' in filters and filters['include_keywords']:
            keywords = [k.strip().lower() for k in filters['include_keywords'].split(',')]
            filtered_products = [
                p for p in filtered_products
                if any(keyword in p.name.lower() for keyword in keywords)
            ]
        
        if 'exclude_keywords' in filters and filters['exclude_keywords']:
            exclude_words = [k.strip().lower() for k in filters['exclude_keywords'].split(',')]
            filtered_products = [
                p for p in filtered_products
                if not any(word in p.name.lower() for word in exclude_words)
            ]
        
        return filtered_products
    
    def rank_products(self, products: List[Product]) -> List[tuple]:
        """Rank products based on multiple factors"""
        if not products:
            return []
        
        scored_products = []
        max_price = max(p.price for p in products if p.price > 0) if products else 1000
        
        for product in products:
            score = self._calculate_product_score(product, max_price)
            scored_products.append((product, score))
        
        # Sort by score descending
        scored_products.sort(key=lambda x: x[1], reverse=True)
        return scored_products
    
    def _calculate_product_score(self, product: Product, max_price: float) -> float:
        """Calculate comprehensive product score"""
        score = 0.0
        
        # Price score (30%)
        if product.price > 0:
            price_score = max(0, (max_price - product.price) / max_price)
            score += price_score * 0.30
        
        # Rating score (40%)
        if product.rating > 0:
            rating_score = product.rating / 5.0
            score += rating_score * 0.40
        
        # Review count score (20%)
        if product.review_count > 0:
            review_score = min(1.0, math.log10(product.review_count + 1) / 4.0)
            score += review_score * 0.20
        
        # Availability score (10%)
        availability_score = 1.0 if "In Stock" in product.availability else 0.7
        score += availability_score * 0.10
        
        return round(score, 3)

# =============================================================================
# ANALYZERS
# =============================================================================

class PriceAnalyzer:
    """Enhanced price analysis"""
    
    @staticmethod
    def analyze_prices(products: List[Product]) -> Dict[str, any]:
        """Comprehensive price analysis"""
        if not products:
            return {}
        
        prices = [p.price for p in products if p.price > 0]
        if not prices:
            return {}
        
        prices_sorted = sorted(prices)
        n = len(prices)
        
        analysis = {
            'min_price': min(prices),
            'max_price': max(prices),
            'avg_price': sum(prices) / n,
            'median_price': prices_sorted[n // 2] if n % 2 == 1 else (prices_sorted[n//2 - 1] + prices_sorted[n//2]) / 2,
            'price_range': max(prices) - min(prices),
            'total_products': len(products),
            'std_deviation': 0
        }
        
        # Calculate standard deviation
        if n > 1:
            mean = analysis['avg_price']
            variance = sum((p - mean) ** 2 for p in prices) / n
            analysis['std_deviation'] = math.sqrt(variance)
        
        # Price categories
        low_threshold = analysis['min_price'] + (analysis['price_range'] * 0.33)
        high_threshold = analysis['min_price'] + (analysis['price_range'] * 0.67)
        
        analysis['price_categories'] = {
            'budget': [p for p in products if p.price <= low_threshold],
            'mid_range': [p for p in products if low_threshold < p.price <= high_threshold],
            'premium': [p for p in products if p.price > high_threshold]
        }
        
        return analysis
    
    @staticmethod
    def get_best_deals(products: List[Product], top_n: int = 3) -> List[Product]:
        """Find best value products"""
        if not products:
            return []
        
        deals = []
        for product in products:
            if product.price > 0 and product.rating > 0:
                # Value score: rating * log(reviews) / price
                value_score = (product.rating * math.log10(product.review_count + 1)) / product.price
                deals.append((product, value_score))
        
        deals.sort(key=lambda x: x[1], reverse=True)
        return [deal[0] for deal in deals[:top_n]]

class ReviewAnalyzer:
    """Enhanced review analysis"""
    
    @staticmethod
    def analyze_reviews(products: List[Product]) -> Dict[str, any]:
        """Comprehensive review analysis"""
        if not products:
            return {}
        
        ratings = [p.rating for p in products if p.rating > 0]
        review_counts = [p.review_count for p in products if p.review_count > 0]
        
        if not ratings:
            return {}
        
        analysis = {
            'avg_rating': sum(ratings) / len(ratings),
            'min_rating': min(ratings),
            'max_rating': max(ratings),
            'total_reviews': sum(review_counts),
            'avg_review_count': sum(review_counts) / len(review_counts) if review_counts else 0,
            'median_rating': sorted(ratings)[len(ratings) // 2]
        }
        
        # Rating distribution
        analysis['rating_distribution'] = {
            '5_stars': sum(1 for r in ratings if r >= 4.5),
            '4_stars': sum(1 for r in ratings if 3.5 <= r < 4.5),
            '3_stars': sum(1 for r in ratings if 2.5 <= r < 3.5),
            'below_3': sum(1 for r in ratings if r < 2.5)
        }
        
        return analysis

# =============================================================================
# UI COMPONENTS
# =============================================================================

class UIComponents:
    """Enhanced UI components"""
    
    @staticmethod
    def display_search_metrics(products: List[Product]):
        """Display search metrics"""
        if not products:
            return
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            valid_prices = [p.price for p in products if p.price > 0]
            avg_price = sum(valid_prices) / len(valid_prices) if valid_prices else 0
            st.metric("Average Price", f"${avg_price:.2f}")
        
        with col2:
            valid_ratings = [p.rating for p in products if p.rating > 0]
            avg_rating = sum(valid_ratings) / len(valid_ratings) if valid_ratings else 0
            st.metric("Average Rating", f"{avg_rating:.1f}/5")
        
        with col3:
            total_reviews = sum(p.review_count for p in products)
            st.metric("Total Reviews", f"{total_reviews:,}")
        
        with col4:
            platforms = len(set(p.source for p in products))
            st.metric("Platforms", platforms)
    
    @staticmethod
    def display_price_analysis(products: List[Product]):
        """Display price analysis with charts"""
        if not products:
            return
        
        analyzer = PriceAnalyzer()
        analysis = analyzer.analyze_prices(products)
        
        if not analysis:
            return
        
        st.subheader("Price Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Price distribution chart
            price_data = pd.DataFrame({
                'Product': [p.name[:30] + "..." if len(p.name) > 30 else p.name for p in products],
                'Price': [p.price for p in products],
                'Source': [p.source for p in products]
            })
            
            fig = px.bar(price_data, x='Product', y='Price', color='Source',
                        title="Price Comparison by Product")
            fig.update_layout(xaxis_tickangle=45, height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Price categories pie chart
            categories = analysis['price_categories']
            cat_data = pd.DataFrame({
                'Category': ['Budget', 'Mid-range', 'Premium'],
                'Count': [len(categories['budget']), len(categories['mid_range']), len(categories['premium'])]
            })
            
            if cat_data['Count'].sum() > 0:
                fig = px.pie(cat_data, values='Count', names='Category',
                            title="Products by Price Category")
                st.plotly_chart(fig, use_container_width=True)
            
            # Display price statistics
            st.write("**Price Statistics:**")
            st.write(f"• Budget: ${analysis['min_price']:.2f} - ${analysis['min_price'] + (analysis['price_range'] * 0.33):.2f}")
            st.write(f"• Mid-range: ${analysis['min_price'] + (analysis['price_range'] * 0.33):.2f} - ${analysis['min_price'] + (analysis['price_range'] * 0.67):.2f}")
            st.write(f"• Premium: ${analysis['min_price'] + (analysis['price_range'] * 0.67):.2f} - ${analysis['max_price']:.2f}")
    
    @staticmethod
    def display_best_deals(products: List[Product]):
        """Display best deals section"""
        analyzer = PriceAnalyzer()
        best_deals = analyzer.get_best_deals(products, 3)
        
        if best_deals:
            st.subheader("Best Deals")
            
            for i, product in enumerate(best_deals, 1):
                with st.container():
                    col1, col2 = st.columns([1, 4])
                    
                    with col1:
                        st.write(f"**#{i}**")
                        if product.image_url:
                            try:
                                st.image(product.image_url, width=100)
                            except:
                                st.write("📦 Product Image")
                    
                    with col2:
                        st.write(f"**{product.name}**")
                        st.write(f"${product.price:.2f} | ⭐ {product.rating}/5 ({product.review_count:,} reviews)")
                        st.write(f"🏪 {product.source}")
                        
                        # Calculate and display deal score
                        deal_score = (product.rating * math.log10(product.review_count + 1)) / product.price
                        st.write(f"Deal Score: {deal_score:.3f}")
                        
                        st.markdown(f"[View Product]({product.url})")
                    
                    st.divider()

def display_product_card(product: Product, score: float, rank: int):
    """Display enhanced product card with unique keys"""
    with st.container():
        # Create unique key prefix using product ID and timestamp
        key_prefix = f"{product.product_id}_{rank}_{int(time.time() * 1000) % 10000}"
        
        # Product header with rank
        col1, col2 = st.columns([1, 10])
        with col1:
            if rank <= 3:
                badges = {1: "🥇", 2: "🥈", 3: "🥉"}
                st.write(f"**{badges.get(rank, '')} #{rank}**")
            else:
                st.write(f"**#{rank}**")
        
        with col2:
            st.write(f"**{product.name}**")
        
        # Product details
        col1, col2 = st.columns([1, 3])
        
        with col1:
            # Product image with error handling
            if product.image_url:
                try:
                    st.image(product.image_url, width=150, caption="Product Image")
                except Exception as e:
                    st.markdown("**📦 Product Image**")
                    st.caption("Image unavailable")
            else:
                st.markdown("**📦 Product Image**")
                st.caption("No image available")
        
        with col2:
            # Price and rating
            col_price, col_rating = st.columns(2)
            with col_price:
                st.markdown(f"**Price:** ${product.price:.2f}")
            with col_rating:
                if product.rating > 0:
                    stars = "⭐" * int(product.rating)
                    st.markdown(f"**Rating:** {stars} {product.rating}/5")
                    st.caption(f"({product.review_count:,} reviews)")
            
            # Source and availability
            col_source, col_availability = st.columns(2)
            with col_source:
                st.markdown(f"**Source:** {product.source}")
            with col_availability:
                status_color = "🟢" if "In Stock" in product.availability else "🟡"
                st.markdown(f"**Status:** {status_color} {product.availability}")
            
            # Quality score
            score_color = "🟢" if score > 0.7 else "🟡" if score > 0.4 else "🔴"
            st.markdown(f"**Quality Score:** {score_color} {score:.3f}")
        
        # Action buttons with unique keys
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"[🔗 View Product]({product.url})")
        
        with col2:
            if st.button("💖 Save", key=f"save_{key_prefix}"):
                if 'favorites' not in st.session_state:
                    st.session_state.favorites = []
                if product not in st.session_state.favorites:
                    st.session_state.favorites.append(product)
                    st.success("Added to favorites!")
                else:
                    st.info("Already in favorites!")
        
        with col3:
            if st.button("📊 Compare", key=f"compare_{key_prefix}"):
                if 'comparison_list' not in st.session_state:
                    st.session_state.comparison_list = []
                if product not in st.session_state.comparison_list:
                    st.session_state.comparison_list.append(product)
                    st.success("Added to comparison!")
                else:
                    st.info("Already in comparison!")
        
        with col4:
            detail_key = f"details_{key_prefix}"
            if st.button("ℹ️ Details", key=f"details_btn_{key_prefix}"):
                st.session_state[detail_key] = not st.session_state.get(detail_key, False)
        
        # Expandable specifications
        detail_key = f"details_{key_prefix}"
        if st.session_state.get(detail_key, False) and product.specifications:
            st.markdown("**Specifications:**")
            spec_cols = st.columns(2)
            spec_items = list(product.specifications.items())
            
            for i, (key, value) in enumerate(spec_items):
                col_idx = i % 2
                with spec_cols[col_idx]:
                    st.write(f"• **{key}:** {value}")
        
        st.divider()

def initialize_session_state():
    """Initialize Streamlit session state"""
    if 'shopping_agent' not in st.session_state:
        st.session_state.shopping_agent = SmartShoppingAgent()
    if 'search_results' not in st.session_state:
        st.session_state.search_results = []
    if 'search_performed' not in st.session_state:
        st.session_state.search_performed = False
    if 'search_history' not in st.session_state:
        st.session_state.search_history = []
    if 'favorites' not in st.session_state:
        st.session_state.favorites = []
    if 'comparison_list' not in st.session_state:
        st.session_state.comparison_list = []
    if 'current_query' not in st.session_state:
        st.session_state.current_query = ''

def display_search_suggestions():
    """Display popular search suggestions"""
    st.subheader("Popular Searches")
    
    suggestions = [
        "laptops", "smartphones", "headphones", 
        "gaming mouse", "cameras", "smartwatches",
        "air fryer", "bluetooth speaker"
    ]
    
    cols = st.columns(4)
    for i, suggestion in enumerate(suggestions):
        with cols[i % 4]:
            if st.button(f"🔍 {suggestion.title()}", key=f"suggestion_{suggestion}_{i}"):
                st.session_state.current_query = suggestion
                st.rerun()

def display_comparison_table():
    """Display product comparison table"""
    if not st.session_state.get('comparison_list', []):
        st.info("No products selected for comparison. Use the 'Compare' button on product cards.")
        return
    
    st.subheader(f"Product Comparison ({len(st.session_state.comparison_list)} products)")
    
    # Create comparison dataframe
    comparison_data = []
    for product in st.session_state.comparison_list:
        comparison_data.append({
            'Product': product.name[:50] + "..." if len(product.name) > 50 else product.name,
            'Price': f"${product.price:.2f}",
            'Rating': f"{product.rating}/5" if product.rating > 0 else "N/A",
            'Reviews': f"{product.review_count:,}",
            'Source': product.source,
            'Availability': product.availability
        })
    
    df = pd.DataFrame(comparison_data)
    st.dataframe(df, use_container_width=True)
    
    # Comparison charts
    if len(st.session_state.comparison_list) >= 2:
        st.subheader("Comparison Charts")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Price comparison
            chart_data = pd.DataFrame({
                'Product': [p.name[:20] + "..." if len(p.name) > 20 else p.name for p in st.session_state.comparison_list],
                'Price': [p.price for p in st.session_state.comparison_list]
            })
            
            fig = px.bar(chart_data, x='Product', y='Price', title="Price Comparison")
            fig.update_layout(xaxis_tickangle=45)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Rating vs Price scatter
            chart_data = pd.DataFrame({
                'Product': [p.name[:15] + "..." if len(p.name) > 15 else p.name for p in st.session_state.comparison_list],
                'Price': [p.price for p in st.session_state.comparison_list],
                'Rating': [p.rating for p in st.session_state.comparison_list],
                'Reviews': [p.review_count for p in st.session_state.comparison_list]
            })
            
            fig = px.scatter(chart_data, x='Price', y='Rating', size='Reviews',
                           hover_name='Product', title="Price vs Rating")
            st.plotly_chart(fig, use_container_width=True)
    
    # Individual product details in comparison
    st.subheader("Detailed Comparison")
    for i, product in enumerate(st.session_state.comparison_list, 1):
        with st.expander(f"{i}. {product.name} - ${product.price:.2f}"):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                if product.image_url:
                    try:
                        st.image(product.image_url, width=120)
                    except:
                        st.write("📦 Product Image")
            
            with col2:
                st.write(f"**Price:** ${product.price:.2f}")
                st.write(f"**Rating:** {product.rating}/5 ({product.review_count:,} reviews)")
                st.write(f"**Source:** {product.source}")
                st.write(f"**Availability:** {product.availability}")
                st.markdown(f"[View Product]({product.url})")
                
                if st.button("Remove from Comparison", key=f"remove_comp_{product.product_id}_{i}"):
                    st.session_state.comparison_list.remove(product)
                    st.rerun()
            
            # Show specifications
            if product.specifications:
                st.write("**Specifications:**")
                for key, value in product.specifications.items():
                    st.write(f"• **{key}:** {value}")
    
    # Clear comparison list
    if st.button("🗑️ Clear All Comparisons", key="clear_all_comparisons"):
        st.session_state.comparison_list = []
        st.rerun()

def display_favorites():
    """Display user's favorite products"""
    if not st.session_state.get('favorites', []):
        st.info("No favorite products yet. Use the 'Save' button on product cards to add favorites.")
        return
    
    st.subheader(f"Your Favorite Products ({len(st.session_state.favorites)} items)")
    
    for i, product in enumerate(st.session_state.favorites, 1):
        with st.expander(f"{i}. {product.name} - ${product.price:.2f}"):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                if product.image_url:
                    try:
                        st.image(product.image_url, width=120)
                    except:
                        st.write("📦 Product Image")
            
            with col2:
                st.write(f"**Price:** ${product.price:.2f}")
                st.write(f"**Rating:** {product.rating}/5 ({product.review_count:,} reviews)")
                st.write(f"**Source:** {product.source}")
                st.write(f"**Availability:** {product.availability}")
                st.markdown(f"[View Product]({product.url})")
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("Add to Compare", key=f"fav_compare_{product.product_id}_{i}"):
                        if 'comparison_list' not in st.session_state:
                            st.session_state.comparison_list = []
                        if product not in st.session_state.comparison_list:
                            st.session_state.comparison_list.append(product)
                            st.success("Added to comparison!")
                        else:
                            st.info("Already in comparison!")
                
                with col_btn2:
                    if st.button("Remove Favorite", key=f"remove_fav_{product.product_id}_{i}"):
                        st.session_state.favorites.remove(product)
                        st.rerun()

def create_export_data(products: List[tuple]) -> pd.DataFrame:
    """Create exportable DataFrame from products"""
    export_data = []
    for product, score in products:
        data = product.to_dict()
        data['quality_score'] = score
        # Flatten specifications
        for key, value in product.specifications.items():
            data[f'spec_{key}'] = value
        export_data.append(data)
    
    return pd.DataFrame(export_data)

def main():
    """Main Streamlit application"""
    # Initialize NLTK data
    download_nltk_data()
    
    # Initialize session state
    initialize_session_state()
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
        .main-header {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 15px;
            color: white;
            text-align: center;
            margin-bottom: 2rem;
        }
        .stButton > button {
            border-radius: 8px;
            transition: all 0.3s;
        }
        .stButton > button:hover {
            transform: translateY(-2px);
        }
        .product-card {
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            padding: 1rem;
            margin: 1rem 0;
            background: white;
        }
        .deal-badge {
            background: #ff4444;
            color: white;
            padding: 0.2rem 0.5rem;
            border-radius: 15px;
            font-size: 0.8rem;
            font-weight: bold;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🛒 Smart Shopping Agent</h1>
        <p>Find the best products with AI-powered comparison and analysis</p>
        <p><small>Real-time search • Multi-platform comparison • Smart recommendations</small></p>
    </div>
    """, unsafe_allow_html=True)
    
    # Navigation tabs
    main_tabs = st.tabs(["🔍 Search", "💖 Favorites", "📊 Compare", "📈 Analytics", "⚙️ Settings"])
    
    with main_tabs[0]:  # Search Tab
        # Sidebar for filters
        with st.sidebar:
            st.header("🔧 Search Filters")
            
            # Price range
            price_range = st.slider("💰 Price Range ($)", 0, 2000, (0, 1000), step=25)
            min_price, max_price = price_range
            
            # Rating filter
            min_rating = st.slider("⭐ Minimum Rating", 0.0, 5.0, 3.0, 0.5)
            
            # Platform filter
            platforms = st.multiselect(
                "🏪 Select Platforms",
                ["Amazon", "Best Buy", "Walmart", "eBay", "Target", "Newegg"],
                default=["Amazon", "Best Buy", "Walmart", "eBay", "Target"]
            )
            
            # Sort options
            sort_by = st.selectbox("📊 Sort By", [
                "Best Match", "Price: Low to High", "Price: High to Low", 
                "Rating: High to Low", "Most Reviews"
            ])
            
            # Results limit
            max_results = st.slider("📋 Max Results", 5, 20, 10)
            
            st.divider()
            
            # Search history
            if st.session_state.get('search_history', []):
                st.subheader("🕒 Recent Searches")
                for search in st.session_state.search_history[-5:]:
                    if st.button(f"🔍 {search}", key=f"history_{search}_{hash(search)}"):
                        st.session_state.current_query = search
                        st.rerun()
        
        # Main search interface
        st.subheader("🔍 Product Search")
        
        col1, col2 = st.columns([4, 1])
        
        with col1:
            default_query = st.session_state.get('current_query', '')
            query = st.text_input(
                "What are you looking for?",
                value=default_query,
                placeholder="e.g., gaming laptop, wireless headphones, smartphone...",
                help="Enter product name, brand, or category"
            )
            if default_query:
                st.session_state.current_query = ''
        
        with col2:
            search_button = st.button("🚀 Search", type="primary", use_container_width=True)
        
        # Advanced search options
        with st.expander("🔧 Advanced Search Options"):
            col1, col2 = st.columns(2)
            
            with col1:
                include_keywords = st.text_input("Include Keywords", 
                                               placeholder="wireless, gaming, pro")
            with col2:
                exclude_keywords = st.text_input("Exclude Keywords", 
                                               placeholder="refurbished, used")
        
        # Search suggestions
        if not query:
            display_search_suggestions()
        
        # Search execution
        if search_button and query:
            # Add to search history
            if query not in st.session_state.search_history:
                st.session_state.search_history.append(query)
                st.session_state.search_history = st.session_state.search_history[-10:]
            
            st.session_state.search_performed = True
            
            with st.spinner("🔍 Searching across multiple platforms..."):
                try:
                    # Create filters
                    filters = {
                        'min_price': min_price,
                        'max_price': max_price,
                        'min_rating': min_rating,
                        'sources': platforms,
                        'include_keywords': include_keywords,
                        'exclude_keywords': exclude_keywords
                    }
                    
                    # Search products
                    products = st.session_state.shopping_agent.search_products(
                        query, max_results * 2, filters
                    )
                    
                    if not products:
                        st.warning("No products found matching your criteria. Try adjusting your filters.")
                        st.session_state.search_results = []
                        st.session_state.search_performed = False
                        return
                    
                    # Apply sorting
                    if sort_by == "Price: Low to High":
                        products.sort(key=lambda x: x.price)
                    elif sort_by == "Price: High to Low":
                        products.sort(key=lambda x: x.price, reverse=True)
                    elif sort_by == "Rating: High to Low":
                        products.sort(key=lambda x: x.rating, reverse=True)
                    elif sort_by == "Most Reviews":
                        products.sort(key=lambda x: x.review_count, reverse=True)
                    
                    # Rank products
                    ranked_products = st.session_state.shopping_agent.rank_products(products[:max_results])
                    st.session_state.search_results = ranked_products
                    
                except Exception as e:
                    st.error(f"Search failed: {str(e)}. Please try again.")
                    st.session_state.search_results = []
                    st.session_state.search_performed = False
        
        # Display results
        if st.session_state.get('search_performed', False):
            if st.session_state.get('search_results', []):
                st.success(f"✅ Found {len(st.session_state.search_results)} products!")
                
                # Display metrics
                all_products = [p[0] for p in st.session_state.search_results]
                UIComponents.display_search_metrics(all_products)
                
                # Result tabs
                result_tabs = st.tabs(["🏆 Top Picks", "📊 Price Analysis", "🔥 Best Deals", "📋 All Results"])
                
                with result_tabs[0]:
                    st.header("🏆 Top Recommendations")
                    for i, (product, score) in enumerate(st.session_state.search_results[:5], 1):
                        display_product_card(product, score, i)
                
                with result_tabs[1]:
                    UIComponents.display_price_analysis(all_products)
                
                with result_tabs[2]:
                    UIComponents.display_best_deals(all_products)
                
                with result_tabs[3]:
                    st.header("📋 All Search Results")
                    
                    # View controls
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        view_mode = st.selectbox("📋 View Mode", ["Card View", "Table View"])
                    with col2:
                        items_per_page = st.selectbox("Items per page", [5, 10, 15, 20], index=1)
                    
                    if view_mode == "Card View":
                        # Pagination for card view
                        total_items = len(st.session_state.search_results)
                        total_pages = (total_items - 1) // items_per_page + 1
                        
                        if total_pages > 1:
                            page = st.selectbox("📄 Page", range(1, total_pages + 1))
                            start_idx = (page - 1) * items_per_page
                            end_idx = min(start_idx + items_per_page, total_items)
                            
                            st.write(f"Showing {start_idx + 1}-{end_idx} of {total_items} results")
                            items_to_show = st.session_state.search_results[start_idx:end_idx]
                        else:
                            items_to_show = st.session_state.search_results
                        
                        for i, (product, score) in enumerate(items_to_show, start_idx + 1 if total_pages > 1 else 1):
                            display_product_card(product, score, i)
                    else:
                        # Table view
                        table_data = []
                        for i, (product, score) in enumerate(st.session_state.search_results, 1):
                            table_data.append({
                                'Rank': i,
                                'Product': product.name[:60] + "..." if len(product.name) > 60 else product.name,
                                'Price': f"${product.price:.2f}",
                                'Rating': f"{product.rating}/5",
                                'Reviews': f"{product.review_count:,}",
                                'Source': product.source,
                                'Score': f"{score:.3f}",
                                'Status': product.availability
                            })
                        
                        df = pd.DataFrame(table_data)
                        st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Export options
                st.divider()
                st.subheader("📥 Export Results")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("📊 Export CSV", key="export_csv_results"):
                        df = create_export_data(st.session_state.search_results)
                        csv = df.to_csv(index=False)
                        st.download_button(
                            label="💾 Download CSV",
                            data=csv,
                            file_name=f"shopping_results_{query.replace(' ', '_')}.csv",
                            mime="text/csv",
                            key="download_csv"
                        )
                
                with col2:
                    if st.button("📄 Export JSON", key="export_json_results"):
                        export_data = []
                        for product, score in st.session_state.search_results:
                            data = product.to_dict()
                            data['quality_score'] = score
                            export_data.append(data)
                        
                        json_data = json.dumps(export_data, indent=2)
                        st.download_button(
                            label="💾 Download JSON",
                            data=json_data,
                            file_name=f"shopping_results_{query.replace(' ', '_')}.json",
                            mime="application/json",
                            key="download_json"
                        )
                
                with col3:
                    if st.button("🔗 Generate Summary", key="generate_summary"):
                        summary = f"Shopping Search Results for '{query}'\n"
                        summary += f"Found {len(st.session_state.search_results)} products\n\n"
                        
                        if st.session_state.search_results:
                            prices = [p[0].price for p in st.session_state.search_results]
                            summary += f"Price Range: ${min(prices):.2f} - ${max(prices):.2f}\n"
                            avg_price = sum(prices) / len(prices)
                            summary += f"Average Price: ${avg_price:.2f}\n\n"
                            
                            summary += "Top 3 Recommendations:\n"
                            for i, (product, score) in enumerate(st.session_state.search_results[:3], 1):
                                summary += f"{i}. {product.name}\n"
                                summary += f"   Price: ${product.price:.2f} | Rating: {product.rating}/5\n"
                                summary += f"   Source: {product.source}\n\n"
                        
                        st.text_area("📋 Search Summary", summary, height=200)
            else:
                st.warning("❌ No products found. Try adjusting your search terms or filters.")
                
                # Suggestions for better results
                st.subheader("💡 Try These Suggestions:")
                st.write("• Use broader search terms (e.g., 'laptop' instead of 'gaming laptop 16GB RAM')")
                st.write("• Increase your price range")
                st.write("• Lower the minimum rating requirement")
                st.write("• Select more platforms to search")
                st.write("• Remove exclude keywords that might be too restrictive")
    
    with main_tabs[1]:  # Favorites Tab
        st.header("💖 Your Favorite Products")
        display_favorites()
        
        # Statistics for favorites
        if st.session_state.get('favorites', []):
            st.subheader("📊 Favorites Statistics")
            fav_prices = [p.price for p in st.session_state.favorites]
            fav_ratings = [p.rating for p in st.session_state.favorites]
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Favorites", len(st.session_state.favorites))
            with col2:
                st.metric("Avg Price", f"${sum(fav_prices)/len(fav_prices):.2f}")
            with col3:
                st.metric("Avg Rating", f"{sum(fav_ratings)/len(fav_ratings):.1f}/5")
            with col4:
                total_value = sum(fav_prices)
                st.metric("Total Value", f"${total_value:,.2f}")
    
    with main_tabs[2]:  # Compare Tab
        st.header("📊 Product Comparison")
        display_comparison_table()
    
    with main_tabs[3]:  # Analytics Tab
        st.header("📈 Shopping Analytics")
        
        if st.session_state.get('search_results', []):
            all_products = [p[0] for p in st.session_state.search_results]
            
            # Statistics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Searches", len(st.session_state.get('search_history', [])))
            with col2:
                st.metric("Products Found", len(st.session_state.search_results))
            with col3:
                avg_score = sum(score for _, score in st.session_state.search_results) / len(st.session_state.search_results)
                st.metric("Avg Quality Score", f"{avg_score:.2f}")
            with col4:
                total_value = sum(p.price for p in all_products)
                st.metric("Total Value", f"${total_value:,.2f}")
            
            # Charts
            st.subheader("Price Analysis")
            
            # Price distribution by source
            price_df = pd.DataFrame({
                'Product': [p.name[:30] + "..." if len(p.name) > 30 else p.name for p in all_products],
                'Price': [p.price for p in all_products],
                'Source': [p.source for p in all_products],
                'Rating': [p.rating for p in all_products]
            })
            
            col1, col2 = st.columns(2)
            
            with col1:
                fig = px.box(price_df, x='Source', y='Price', title="Price Distribution by Platform")
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Price vs Rating correlation
                fig = px.scatter(price_df, x='Price', y='Rating', color='Source',
                               title="Price vs Rating Analysis", 
                               hover_name='Product')
                st.plotly_chart(fig, use_container_width=True)
            
            # Source distribution
            source_counts = pd.DataFrame({
                'Source': price_df['Source'].value_counts().index,
                'Count': price_df['Source'].value_counts().values
            })
            
            fig = px.pie(source_counts, values='Count', names='Source', 
                        title="Products by Source")
            st.plotly_chart(fig, use_container_width=True)
            
            # Rating distribution
            st.subheader("Rating Analysis")
            rating_bins = pd.cut(price_df['Rating'], bins=[0, 3, 3.5, 4, 4.5, 5], 
                                labels=['Below 3', '3-3.5', '3.5-4', '4-4.5', '4.5-5'])
            rating_dist = rating_bins.value_counts().sort_index()
            
            fig = px.bar(x=rating_dist.index, y=rating_dist.values, 
                        title="Rating Distribution",
                        labels={'x': 'Rating Range', 'y': 'Number of Products'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Perform searches to see analytics data!")
            
            # Show search tips
            st.subheader("Search Tips")
            st.write("1. Use specific product names for better results")
            st.write("2. Try different price ranges to find deals")
            st.write("3. Compare products from multiple sources")
            st.write("4. Check ratings and reviews before purchasing")
            st.write("5. Use filters to narrow down your search")
    
    with main_tabs[4]:  # Settings Tab
        st.header("Settings & Preferences")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Display Settings")
            
            # Theme preference
            theme = st.selectbox("Theme", ["Light", "Dark", "Auto"], index=0)
            
            # Results display
            default_results = st.slider("Default Results per Search", 5, 50, 10)
            
            # Currency preference
            currency = st.selectbox("Currency", ["USD ($)", "EUR (€)", "GBP (£)", "CAD (C$)"], index=0)
            
            # Notifications
            st.subheader("Notifications")
            price_alerts = st.checkbox("Enable Price Drop Alerts", value=False)
            new_deals = st.checkbox("Notify About New Deals", value=True)
        
        with col2:
            st.subheader("Data Management")
            
            # Clear data options
            if st.button("Clear Search History", key="clear_search_history"):
                st.session_state.search_history = []
                st.success("Search history cleared!")
            
            if st.button("Clear Favorites", key="clear_favorites"):
                st.session_state.favorites = []
                st.success("Favorites cleared!")
            
            if st.button("Clear Comparison List", key="clear_comparisons"):
                st.session_state.comparison_list = []
                st.success("Comparison list cleared!")
            
            if st.button("Clear All Data", key="clear_all_data"):
                st.session_state.search_history = []
                st.session_state.favorites = []
                st.session_state.comparison_list = []
                st.session_state.search_results = []
                st.session_state.search_performed = False
                st.success("All data cleared!")
            
            st.subheader("Privacy Settings")
            save_searches = st.checkbox("Save Search History", value=True)
            anonymous_mode = st.checkbox("Anonymous Mode", value=False)
        
        # Data statistics
        st.subheader("Your Data Summary")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            search_count = len(st.session_state.get('search_history', []))
            st.metric("Total Searches", search_count)
        
        with col2:
            fav_count = len(st.session_state.get('favorites', []))
            st.metric("Saved Favorites", fav_count)
        
        with col3:
            comp_count = len(st.session_state.get('comparison_list', []))
            st.metric("Items in Comparison", comp_count)
        
        # Export user data
        st.subheader("Export Your Data")
        
        if st.button("Export All User Data", key="export_user_data"):
            user_data = {
                'search_history': st.session_state.get('search_history', []),
                'favorites': [p.to_dict() for p in st.session_state.get('favorites', [])],
                'comparison_list': [p.to_dict() for p in st.session_state.get('comparison_list', [])],
                'settings': {
                    'theme': theme,
                    'currency': currency,
                    'default_results': default_results,
                    'price_alerts': price_alerts,
                    'new_deals': new_deals
                },
                'export_date': pd.Timestamp.now().isoformat()
            }
            
            json_data = json.dumps(user_data, indent=2)
            st.download_button(
                label="Download User Data (JSON)",
                data=json_data,
                file_name="shopping_agent_user_data.json",
                mime="application/json",
                key="download_user_data"
            )
        
        # About section
        st.subheader("About Smart Shopping Agent")
        st.write("""
        **Version:** 2.0
        
        **Features:**
        - Multi-platform product search
        - Advanced filtering and sorting
        - Price comparison and analysis
        - Product recommendations
        - Favorites and comparison tools
        - Data export capabilities
        
        **Supported Platforms:**
        Amazon, Best Buy, Walmart, eBay, Target, Newegg, B&H, Costco
        
        **Data Sources:**
        This application uses simulated product data for demonstration purposes.
        Real shopping applications would integrate with actual retailer APIs.
        """)
    
    # Footer
    st.divider()
    
    # Summary statistics in footer
    if st.session_state.get('search_performed', False):
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Session Searches", len(st.session_state.get('search_history', [])))
        with col2:
            st.metric("Products Found", len(st.session_state.get('search_results', [])))
        with col3:
            st.metric("Favorites", len(st.session_state.get('favorites', [])))
        with col4:
            st.metric("Comparing", len(st.session_state.get('comparison_list', [])))
    
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem; margin-top: 2rem;">
        <p><strong>Smart Shopping Agent v2.0</strong> - Your AI-powered shopping companion</p>
        <p>Built with Streamlit | Multi-platform search | Smart recommendations</p>
        <p><small>This is a demonstration application using simulated product data</small></p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
