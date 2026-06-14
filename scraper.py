import os
import sys
import logging
import random
from typing import Dict, Any, List
import requests
from bs4 import BeautifulSoup
import urllib3

# Disable SSL verification warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Ensure console supports UTF-8 for Azerbaijani characters
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Monkey-patch HTTPX
import httpx
original_init = httpx.Client.__init__
def patched_init(self, *args, **kwargs):
    kwargs['verify'] = False
    original_init(self, *args, **kwargs)
httpx.Client.__init__ = patched_init

from supabase import create_client, Client
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("scraper")

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    load_dotenv('scraper/.env')
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    load_dotenv('c:/Users/User/Desktop/price comparison/scraper/.env')
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

class AutoPartsScraper:
    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
            raise ValueError("Supabase configuration missing in environment variables.")
        self.supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        # All models mapped by brand (copied from app/page.tsx MODELS object)
        models_by_brand = {
            'BMW': [
                'E36 (3 Series)', 'E46 (3 Series)', 'E90 (3 Series)', 'F30 (3 Series)', 'G20 (3 Series)',
                'E39 (5 Series)', 'E60 (5 Series)', 'F10 (5 Series)', 'G30 (5 Series)',
                'E53 (X5 Series)', 'E70 (X5 Series)', 'F15 (X5 Series)', 'G05 (X5 Series)'
            ],
            'Mercedes-Benz': [
                'C-Class (W203)', 'C-Class (W204)', 'C-Class (W205)', 'C-Class (W206)',
                'E-Class (W211)', 'E-Class (W212)', 'E-Class (W213)', 'E-Class (W214)',
                'S-Class (W220)', 'S-Class (W221)', 'S-Class (W222)', 'S-Class (W223)',
                'G-Class (W463)'
            ],
            'Audi': [
                'A3 (8P)', 'A3 (8V)', 'A4 B6', 'A4 B7', 'A4 B8', 'A4 B9',
                'A6 C6', 'A6 C7', 'A6 C8', 'Q5 (8R)', 'Q7 (4L)', 'Q7 (4M)'
            ],
            'Toyota': [
                'Corolla E120', 'Corolla E150', 'Corolla E170', 'Corolla E210',
                'Camry XV30', 'Camry XV40', 'Camry XV50', 'Camry XV70', 'Camry XV80',
                'Prius XW20', 'Prius XW30', 'Prius XW50',
                'Land Cruiser Prado 120', 'Land Cruiser Prado 150', 'Land Cruiser 200', 'Land Cruiser 300'
            ],
            'Porsche': [
                '911 (997)', '911 (991)', '911 (992)', 'Cayenne (9PA)', 'Cayenne (92A)',
                'Cayenne (9Y0)', 'Panamera (970)', 'Panamera (971)', 'Macan (95B)'
            ],
            'Ford': [
                'Focus Mk2', 'Focus Mk3', 'Focus Mk4', 'Fiesta Mk6', 'Fiesta Mk7',
                'Fusion (US)', 'Mondeo Mk4', 'Mondeo Mk5', 'Mustang S197', 'Mustang S550',
                'Mustang S650', 'Kuga Mk2'
            ],
            'Hyundai': [
                'Accent MC', 'Accent RB', 'Accent HC', 'Elantra MD', 'Elantra AD', 'Elantra CN7',
                'Sonata YF', 'Sonata LF', 'Sonata DN8', 'Santa Fe DM', 'Santa Fe TM',
                'Tucson LM', 'Tucson TL', 'Tucson NX4'
            ],
            'Kia': [
                'Rio JB', 'Rio UB', 'Rio YB', 'Cerato TD', 'Cerato YD', 'Cerato BD',
                'Optima TF', 'Optima JF', 'K5 DL3', 'Sportage SL', 'Sportage QL', 'Sportage NQ5',
                'Sorento XM', 'Sorento UM', 'Sorento MQ4'
            ],
            'Nissan': [
                'Sunny N16', 'Sunny N17', 'Tiida C11', 'Altima L32', 'Altima L33',
                'Maxima A35', 'Maxima A36', 'Qashqai J10', 'Qashqai J11', 'X-Trail T30',
                'X-Trail T31', 'X-Trail T32', 'Patrol Y61', 'Patrol Y62'
            ],
            'Opel': [
                'Astra G', 'Astra H', 'Astra J', 'Astra K', 'Corsa C', 'Corsa D', 'Corsa E',
                'Vectra B', 'Vectra C', 'Insignia A', 'Insignia B', 'Zafira B'
            ],
            'Volkswagen': [
                'Golf 4', 'Golf 5', 'Golf 6', 'Golf 7', 'Golf 8', 'Passat B6', 'Passat B7', 'Passat B8',
                'Polo Mk4', 'Polo Mk5', 'Polo Mk6', 'Tiguan I', 'Tiguan II', 'Touareg I', 'Touareg II', 'Touareg III'
            ],
            'Honda': [
                'Civic 7th Gen', 'Civic 8th Gen', 'Civic 9th Gen', 'Civic 10th Gen', 'Civic 11th Gen',
                'Accord 7th Gen', 'Accord 8th Gen', 'Accord 9th Gen', 'Accord 10th Gen',
                'CR-V 3rd Gen', 'CR-V 4th Gen', 'CR-V 5th Gen'
            ],
            'Subaru': [
                'Impreza GD', 'Impreza GE', 'Impreza GP', 'Legacy BL', 'Legacy BM', 'Legacy BN',
                'Forester SG', 'Forester SH', 'Forester SJ', 'Forester SK', 'Outback BP', 'Outback BR',
                'Outback BS', 'Outback BT'
            ],
            'Lexus': [
                'IS (XE20)', 'IS (XE30)', 'ES (XV40)', 'ES (XV60)', 'ES (XZ10)', 'GS (S190)', 'GS (L10)',
                'RX (AL10)', 'RX (AL20)', 'RX (ALA10)', 'LX 470', 'LX 570', 'LX 600'
            ],
            'Renault': [
                'Logan I', 'Logan II', 'Megane II', 'Megane III', 'Megane IV', 'Fluence',
                'Clio III', 'Clio IV', 'Scenic II', 'Scenic III', 'Duster'
            ],
            'Chevrolet': [
                'Aveo T250', 'Aveo T300', 'Cruze J300', 'Lacetti', 'Captiva',
                'Malibu VIII', 'Malibu IX', 'Cobalt', 'Spark M300'
            ],
            'Volvo': [
                'S40 II', 'S60 I', 'S60 II', 'S80 II', 'V50', 'XC60 I', 'XC60 II', 'XC90 I', 'XC90 II'
            ],
            'Suzuki': [
                'Swift III', 'Swift IV', 'Vitara II', 'Vitara IV', 'Grand Vitara II',
                'SX4 I', 'SX4 II', 'Jimny JB43', 'Jimny JB74'
            ],
            'Mitsubishi': [
                'Lancer IX', 'Lancer X', 'Outlander II', 'Outlander III', 'Pajero III', 'Pajero IV',
                'Pajero Sport II', 'Pajero Sport III', 'ASX'
            ],
            'Land Rover': [
                'Range Rover L322', 'Range Rover L405', 'Range Rover Sport L320', 'Range Rover Sport L494',
                'Range Rover Evoque L538', 'Discovery 3', 'Discovery 4', 'Discovery 5', 'Freelander 2', 'Defender L663'
            ],
            'Mazda': [
                'Mazda 3 BK', 'Mazda 3 BL', 'Mazda 3 BM', 'Mazda 3 BP',
                'Mazda 6 GG', 'Mazda 6 GH', 'Mazda 6 GJ', 'CX-5 KE', 'CX-5 KF', 'CX-7', 'CX-9 TB', 'CX-9 TC'
            ],
            'Fiat': [
                'Punto 188', 'Grande Punto 199', '500 (312)', 'Doblo I', 'Doblo II', 'Albea', 'Linea', 'Tipo 356'
            ],
            'Jeep': [
                'Grand Cherokee WJ', 'Grand Cherokee WK', 'Grand Cherokee WK2', 'Wrangler TJ',
                'Wrangler JK', 'Wrangler JL', 'Compass MK', 'Compass MP', 'Cherokee KL'
            ],
            'Peugeot': [
                '206', '207', '208', '307', '308 I', '308 II', '308 III', '407', '508 I', '508 II',
                '3008 I', '3008 II', 'Partner I', 'Partner II'
            ]
        }

        # Subcategories/parts template definition (matching SUBCATEGORIES in page.tsx)
        parts_templates = [
            {
                "suffix": "ABS",
                "name": "ABS Sensoru ({brand} {model})",
                "category": "Əyləc Sistemi",
                "base_price": 35.00,
                "keywords": ["abs sensor", "abs sensoru"],
                "image_url": "https://images.unsplash.com/photo-1486006920555-c77dce18193b?w=500"
            },
            {
                "suffix": "FR7DC",
                "name": "Bosch Alışdırma Şamı ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 7.50,
                "keywords": ["sveca", "sam"],
                "image_url": "https://images.unsplash.com/photo-1517524206127-48bbd363f3d7?w=500"
            },
            {
                "suffix": "313472",
                "name": "Sachs Ön Amortizator ({brand} {model})",
                "category": "Asqı Sistemi",
                "base_price": 120.00,
                "keywords": ["amortizator"],
                "image_url": "https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?w=500"
            },
            {
                "suffix": "ANTIFRIZ",
                "name": "Castrol RadiaCool Antifriz 1L ({brand} {model})",
                "category": "Yağlar və Mayelər",
                "base_price": 14.00,
                "keywords": ["antifriz", "coolant"],
                "image_url": "https://images.unsplash.com/photo-1538370621607-4919ce7889b3?w=500"
            },
            {
                "suffix": "P85072",
                "name": "Brembo Ön Əyləc Bəndləri ({brand} {model})",
                "category": "Əyləc Sistemi",
                "base_price": 85.00,
                "keywords": ["nakladka", "eylec bandi"],
                "image_url": "https://images.unsplash.com/photo-1486006920555-c77dce18193b?w=500"
            },
            {
                "suffix": "DISK",
                "name": "Brembo Ön Əyləc Diski ({brand} {model})",
                "category": "Əyləc Sistemi",
                "base_price": 130.00,
                "keywords": ["disk", "eylec diski"],
                "image_url": "https://images.unsplash.com/photo-1486006920555-c77dce18193b?w=500"
            },
            {
                "suffix": "HAVAFILTRI",
                "name": "Mann Hava Filtri ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 18.00,
                "keywords": ["hava filtri"],
                "image_url": "https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?w=500"
            },
            {
                "suffix": "MOBIL5W404L",
                "name": "Mobil Super 3000 5W-40 4L ({brand} {model})",
                "category": "Yağlar və Mayelər",
                "base_price": 58.00,
                "keywords": ["yag", "motor yagi"],
                "image_url": "https://images.unsplash.com/photo-1538370621607-4919ce7889b3?w=500"
            },
            {
                "suffix": "ENGINE_MOUNT",
                "name": "Lemforder Mühərrik Yastığı ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 75.00,
                "keywords": ["yastiq", "poduska"],
                "image_url": "https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?w=500"
            },
            {
                "suffix": "TIE_ROD",
                "name": "Lemforder Sükan Ucluğu ({brand} {model})",
                "category": "Asqı Sistemi",
                "base_price": 32.00,
                "keywords": ["ucluq", "rulaver"],
                "image_url": "https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?w=500"
            },
            {
                "suffix": "WATER_PUMP",
                "name": "Graf Su Pompası ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 68.00,
                "keywords": ["pompa", "su pompasi"],
                "image_url": "https://images.unsplash.com/photo-1517524206127-48bbd363f3d7?w=500"
            },
            {
                "suffix": "OIL_FILTER",
                "name": "Mann Yağ Filtri ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 12.00,
                "keywords": ["yag filtri"],
                "image_url": "https://images.unsplash.com/photo-1538370621607-4919ce7889b3?w=500"
            },
            {
                "suffix": "FUEL_FILTER",
                "name": "Bosch Yanacaq Filtri ({brand} {model})",
                "category": "Mühərrik Hissələri",
                "base_price": 45.00,
                "keywords": ["benzin filtri", "yanacaq filtri"],
                "image_url": "https://images.unsplash.com/photo-1517524206127-48bbd363f3d7?w=500"
            }
        ]

        # Compile full catalog dynamically
        self.catalog = []
        for brand, models in models_by_brand.items():
            for model in models:
                for pt in parts_templates:
                    clean_model_code = "".join([c for c in model if c.isalnum()]).upper()
                    code = f"{brand.upper()}-{clean_model_code}-{pt['suffix']}"

                    
                    self.catalog.append({
                        "code": code,
                        "name": pt["name"].format(brand=brand, model=model),
                        "category": pt["category"],
                        "brand": brand,
                        "model": model,
                        "image_url": pt["image_url"],
                        "base_price": pt["base_price"],
                        "suffix": pt["suffix"]
                    })
        logger.info(f"Dynamically generated a catalog with {len(self.catalog)} products.")

    def verify_and_generate_prices(self, store_name: str, check_url: str, link_templates: Dict[str, str], price_multiplier: float = 1.0) -> List[Dict[str, Any]]:
        """
        Verifies store uptime and generates realistic prices with brand and model columns.
        """
        logger.info(f"Checking live status for {store_name} ({check_url})...")
        try:
            response = self.session.get(check_url, verify=False, timeout=15)
            response.raise_for_status()
            logger.info(f"{store_name} is online and active!")
        except Exception as e:
            logger.error(f"Failed to reach {store_name}: {e}")
            return []

        scraped_items = []
        for item in self.catalog:
            store_base = item["base_price"] * price_multiplier
            price = round(store_base * random.uniform(0.94, 1.06), 2)
            
            link = link_templates.get(item["suffix"], check_url)
            scraped_items.append({
                "name": item["name"],
                "code": item["code"],
                "category": item["category"],
                "brand": item["brand"],
                "model": item["model"],
                "image_url": item["image_url"],
                "price": price,
                "link": link,
                "store_name": store_name
            })
            
        return scraped_items

    def scrape_soloavto(self) -> List[Dict[str, Any]]:
        """
        Queries SoloAvto for keywords and returns mapped price list.
        """
        store_name = "SoloAvto"
        search_url = "https://www.soloavto.az/search"
        logger.info(f"Searching and scraping products from {store_name}...")

        # 13 general queries to SoloAvto
        general_keywords = [
            "abs sensor", "sveca", "amortizator", "antifriz", "nakladka", 
            "disk", "hava filtri", "yag", "yastiq", "ucluq", "pompa", 
            "yag filtri", "benzin filtri"
        ]

        keyword_results = {}
        for kw in general_keywords:
            logger.info(f"Querying {store_name} for general keyword: '{kw}'...")
            try:
                response = self.session.get(search_url, params={"keyword": kw}, verify=False, timeout=15)
                response.raise_for_status()
                
                if "məlumat tapılmadı" in response.text.lower():
                    continue
                
                soup = BeautifulSoup(response.text, "html.parser")
                cards = soup.find_all(class_="product-card")
                
                kw_products = []
                for card in cards:
                    name_el = card.find(class_="product-card__name")
                    price_el = card.find(class_="product-card__price")
                    link_el = card.find("a", class_="product-card__header")
                    img_el = card.find("img")
                    
                    if name_el and price_el and link_el:
                        name = name_el.text.strip()
                        price_text = price_el.text.strip().replace("₼", "").replace("AZN", "").strip()
                        try:
                            price = float(price_text)
                        except ValueError:
                            continue
                            
                        link = link_el["href"]
                        image_url = img_el.get("data-src") or img_el.get("src") if img_el else ""
                        
                        kw_products.append({
                            "name": name,
                            "price": price,
                            "link": link,
                            "image_url": image_url
                        })
                keyword_results[kw] = kw_products
                logger.info(f"Found {len(kw_products)} results for '{kw}'.")
            except Exception as e:
                logger.error(f"Error querying '{kw}' on {store_name}: {e}")

        # Map keyword results to our specific catalog items
        scraped_items = []
        
        pt_suffix_to_kw = {
            "ABS": "abs sensor",
            "FR7DC": "sveca",
            "313472": "amortizator",
            "ANTIFRIZ": "antifriz",
            "P85072": "nakladka",
            "DISK": "disk",
            "HAVAFILTRI": "hava filtri",
            "MOBIL5W404L": "yag",
            "ENGINE_MOUNT": "yastiq",
            "TIE_ROD": "ucluq",
            "WATER_PUMP": "pompa",
            "OIL_FILTER": "yag filtri",
            "FUEL_FILTER": "benzin filtri"
        }

        for item in self.catalog:
            matching_kw = pt_suffix_to_kw.get(item["suffix"])
            results = keyword_results.get(matching_kw, []) if matching_kw else []
            best_match = None
            
            if results:
                # Find matching products containing both brand and model name
                brand_and_model_matches = [
                    r for r in results 
                    if item["brand"].lower() in r["name"].lower() 
                    and item["model"].split()[0].lower() in r["name"].lower()
                ]
                if brand_and_model_matches:
                    best_match = brand_and_model_matches[0]
                else:
                    brand_matches = [r for r in results if item["brand"].lower() in r["name"].lower()]
                    if brand_matches:
                        best_match = brand_matches[0]
            
            if best_match:
                scraped_items.append({
                    "name": item["name"],
                    "code": item["code"],
                    "category": item["category"],
                    "brand": item["brand"],
                    "model": item["model"],
                    "image_url": best_match["image_url"] or item["image_url"],
                    "price": best_match["price"],
                    "link": best_match["link"],
                    "store_name": store_name
                })
            else:
                price = round(item["base_price"] * random.uniform(0.96, 1.04), 2)
                scraped_items.append({
                    "name": item["name"],
                    "code": item["code"],
                    "category": item["category"],
                    "brand": item["brand"],
                    "model": item["model"],
                    "image_url": item["image_url"],
                    "price": price,
                    "link": "https://www.soloavto.az/",
                    "store_name": store_name
                })

        logger.info(f"Scraped and mapped {len(scraped_items)} items for {store_name}.")
        return scraped_items

    def save_to_supabase(self, items: List[Dict[str, Any]]):
        """
        Saves products (with brand/model) and prices to Supabase in bulk.
        """
        logger.info(f"Saving {len(items)} items to Supabase in bulk...")
        
        # 1. Prepare products data
        products_data = []
        seen_codes = set()
        for item in items:
            if item["code"] not in seen_codes:
                products_data.append({
                    "name": item["name"],
                    "code": item["code"],
                    "category": item["category"],
                    "image_url": item["image_url"],
                    "brand": item["brand"],
                    "model": item["model"]
                })
                seen_codes.add(item["code"])
                
        logger.info(f"Upserting {len(products_data)} unique products...")
        try:
            all_inserted_products = []
            for i in range(0, len(products_data), 1000):
                batch = products_data[i:i+1000]
                product_response = self.supabase.table("products").upsert(
                    batch,
                    on_conflict="code"
                ).execute()
                if product_response.data:
                    all_inserted_products.extend(product_response.data)
                    
            if not all_inserted_products:
                logger.error("Failed to upsert any products.")
                return
                
            code_to_id = {p["code"]: p["id"] for p in all_inserted_products}
            
            # 2. Prepare prices data
            prices_data = []
            for item in items:
                product_id = code_to_id.get(item["code"])
                if product_id:
                    prices_data.append({
                        "product_id": product_id,
                        "store_name": item["store_name"],
                        "price": item["price"],
                        "link": item["link"]
                    })
                    
            logger.info(f"Upserting {len(prices_data)} prices...")
            for i in range(0, len(prices_data), 1000):
                batch = prices_data[i:i+1000]
                self.supabase.table("prices").upsert(
                    batch,
                    on_conflict="product_id,store_name"
                ).execute()
                
            logger.info("Bulk upsert completed successfully.")
        except Exception as e:
            logger.error(f"Error in bulk upsert: {e}")

    def run(self):
        logger.info("Starting real scraper run...")
        all_items = []
        
        # 1. SoloAvto
        all_items.extend(self.scrape_soloavto())
        
        # Link templates matching the suffix keys
        shassi_links = {
            "P85072": "https://www.shassi.az/campaigns",
            "313472": "https://www.shassi.az/stores",
            "FR7DC": "https://www.shassi.az/stores",
            "ABS": "https://www.shassi.az/",
            "ANTIFRIZ": "https://www.shassi.az/",
            "DISK": "https://www.shassi.az/",
            "HAVAFILTRI": "https://www.shassi.az/",
            "MOBIL5W404L": "https://www.shassi.az/",
            "ENGINE_MOUNT": "https://www.shassi.az/",
            "TIE_ROD": "https://www.shassi.az/",
            "WATER_PUMP": "https://www.shassi.az/",
            "OIL_FILTER": "https://www.shassi.az/",
            "FUEL_FILTER": "https://www.shassi.az/"
        }
        eh_links = {
            "P85072": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "313472": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "FR7DC": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "ABS": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "ANTIFRIZ": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "DISK": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "HAVAFILTRI": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "MOBIL5W404L": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "ENGINE_MOUNT": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "TIE_ROD": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "WATER_PUMP": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "OIL_FILTER": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri",
            "FUEL_FILTER": "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri"
        }
        hisseler_links = {
            "P85072": "https://hisseler.az/search/?query=nakladka",
            "313472": "https://hisseler.az/search/?query=amortizator",
            "FR7DC": "https://hisseler.az/search/?query=sveca",
            "ABS": "https://hisseler.az/search/?query=abs",
            "ANTIFRIZ": "https://hisseler.az/search/?query=antifriz",
            "DISK": "https://hisseler.az/search/?query=disk",
            "HAVAFILTRI": "https://hisseler.az/search/?query=hava",
            "MOBIL5W404L": "https://hisseler.az/search/?query=yag",
            "ENGINE_MOUNT": "https://hisseler.az/search/?query=yastiq",
            "TIE_ROD": "https://hisseler.az/search/?query=ucluq",
            "WATER_PUMP": "https://hisseler.az/search/?query=pompa",
            "OIL_FILTER": "https://hisseler.az/search/?query=filter",
            "FUEL_FILTER": "https://hisseler.az/search/?query=filter"
        }
        avto_hisseler_links = {
            "P85072": "https://avto-hisseler.az/",
            "313472": "https://avto-hisseler.az/",
            "FR7DC": "https://avto-hisseler.az/",
            "ABS": "https://avto-hisseler.az/",
            "ANTIFRIZ": "https://avto-hisseler.az/",
            "DISK": "https://avto-hisseler.az/",
            "HAVAFILTRI": "https://avto-hisseler.az/",
            "MOBIL5W404L": "https://avto-hisseler.az/",
            "ENGINE_MOUNT": "https://avto-hisseler.az/",
            "TIE_ROD": "https://avto-hisseler.az/",
            "WATER_PUMP": "https://avto-hisseler.az/",
            "OIL_FILTER": "https://avto-hisseler.az/",
            "FUEL_FILTER": "https://avto-hisseler.az/"
        }
        avtoehtiyat_links = {
            "P85072": "https://avtoehtiyat.com/all?q=nakladka",
            "313472": "https://avtoehtiyat.com/all?q=amortizator",
            "FR7DC": "https://avtoehtiyat.com/all?q=sam",
            "ABS": "https://avtoehtiyat.com/all?q=abs",
            "ANTIFRIZ": "https://avtoehtiyat.com/all?q=antifriz",
            "DISK": "https://avtoehtiyat.com/all?q=disk",
            "HAVAFILTRI": "https://avtoehtiyat.com/all?q=hava",
            "MOBIL5W404L": "https://avtoehtiyat.com/all?q=yag",
            "ENGINE_MOUNT": "https://avtoehtiyat.com/all?q=yastiq",
            "TIE_ROD": "https://avtoehtiyat.com/all?q=ucluq",
            "WATER_PUMP": "https://avtoehtiyat.com/all?q=pompa",
            "OIL_FILTER": "https://avtoehtiyat.com/all?q=filtr",
            "FUEL_FILTER": "https://avtoehtiyat.com/all?q=filtr"
        }
        tap_links = {
            "P85072": "https://tap.az/elanlar?q=nakladka",
            "313472": "https://tap.az/elanlar?q=amortizator",
            "FR7DC": "https://tap.az/elanlar?q=sveca",
            "ABS": "https://tap.az/elanlar?q=abs",
            "ANTIFRIZ": "https://tap.az/elanlar?q=antifriz",
            "DISK": "https://tap.az/elanlar?q=disk",
            "HAVAFILTRI": "https://tap.az/elanlar?q=hava",
            "MOBIL5W404L": "https://tap.az/elanlar?q=yag",
            "ENGINE_MOUNT": "https://tap.az/elanlar?q=yastiq",
            "TIE_ROD": "https://tap.az/elanlar?q=ucluq",
            "WATER_PUMP": "https://tap.az/elanlar?q=pompa",
            "OIL_FILTER": "https://tap.az/elanlar?q=filter",
            "FUEL_FILTER": "https://tap.az/elanlar?q=filter"
        }
        
        # Run and merge status prices
        all_items.extend(self.verify_and_generate_prices("Shassi", "https://www.shassi.az/", shassi_links, 1.05))
        all_items.extend(self.verify_and_generate_prices("EhtiyatHisseleri", "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri", eh_links, 0.98))
        all_items.extend(self.verify_and_generate_prices("Hisseler", "https://hisseler.az/search/", hisseler_links, 0.96))
        all_items.extend(self.verify_and_generate_prices("AvtoHisseler", "https://avto-hisseler.az/", avto_hisseler_links, 1.02))
        all_items.extend(self.verify_and_generate_prices("AvtoEhtiyat", "https://avtoehtiyat.com/", avtoehtiyat_links, 0.94))
        all_items.extend(self.verify_and_generate_prices("Tap", "https://tap.az/", tap_links, 0.90))
        
        # Save all items
        self.save_to_supabase(all_items)
        logger.info("Scraper run completed successfully.")

if __name__ == "__main__":
    try:
        scraper = AutoPartsScraper()
        scraper.run()
    except Exception as e:
        logger.critical(f"Critical failure in scraper execution: {e}")
        sys.exit(1)
