import sys
import time
import requests
import urllib3
from bs4 import BeautifulSoup

# Disable SSL verification warnings to avoid spamming the logs
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Ensure console supports UTF-8 for Azerbaijani characters
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def check_website(name, url):
    print(f"\n=========================================")
    print(f" Yoxlanılır: {name} ({url})")
    print(f"=========================================")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    start_time = time.time()
    try:
        response = requests.get(url, headers=headers, verify=False, timeout=15)
        response_time = (time.time() - start_time) * 1000 # in milliseconds
        
        print(f"Status: Aktiv (Online) \u2705")
        print(f"Status Kodu: {response.status_code}")
        print(f"Cavab müddəti: {response_time:.2f} ms")
        print(f"Məlumatın həcmi: {len(response.text)} simvol")
        
        # Parse basic page details
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.find('title')
        title_text = title.text.strip() if title else "Başlıq tapılmadı"
        print(f"Səhifə Başlığı: {title_text}")
        
        # Extract SSL and server headers
        server = response.headers.get('Server', 'Məlum deyil')
        content_type = response.headers.get('Content-Type', 'Məlum deyil')
        print(f"Server proqramı: {server}")
        print(f"Məzmun növü (Content-Type): {content_type}")
        
        return True, response.text
        
    except Exception as e:
        print(f"Status: Qeyri-aktiv (Offline) \u274c")
        print(f"Xəta: {e}")
        return False, None

def test_search_soloavto():
    url = "https://www.soloavto.az/search"
    keyword = "nakladka"
    print(f"\n-----------------------------------------")
    print(f" SoloAvto Axtarış Sistemi Yoxlanılır ('{keyword}')...")
    print(f"-----------------------------------------")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(url, params={"keyword": keyword}, headers=headers, verify=False, timeout=15)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        text_content = response.text
        if "məlumat tapılmadı" in text_content.lower():
            print("Axtarış nəticəsi: Heç bir məhsul tapılmadı.")
            return
            
        cards = soup.find_all(class_='product-card')
        print(f"Axtarış Statusu: Uğurlu \u2705")
        print(f"Tapılan məhsul sayı: {len(cards)}")
        
        if cards:
            print("\nİlk 3 Məhsul nümunəsi:")
            for idx, card in enumerate(cards[:3]):
                name_el = card.find(class_='product-card__name')
                price_el = card.find(class_='product-card__price')
                link_el = card.find('a', class_='product-card__header')
                
                name = name_el.text.strip() if name_el else "Ad yoxdur"
                price = price_el.text.strip() if price_el else "Qiymət yoxdur"
                link = link_el['href'] if link_el else "Link yoxdur"
                
                print(f"  [{idx+1}] {name} - {price}")
                print(f"      Link: {link}")
    except Exception as e:
        print(f"Axtarış yoxlanışı zamanı xəta: {e}")

if __name__ == "__main__":
    print("=== SƏHİFƏLƏRİN REAL YOXLANILMASI BAŞLAYIR ===")
    
    sites = [
        ("Shassi.az", "https://www.shassi.az/"),
        ("SoloAvto.az", "https://www.soloavto.az/"),
        ("EhtiyatHisseleri.az", "https://ehtiyathisseleri.az/avto-ehtiyat-hisseleri"),
        ("Hisseler.az", "https://hisseler.az/search/"),
        ("Avto-Hisseler.az", "https://avto-hisseler.az/"),
        ("AvtoEhtiyat.com", "https://avtoehtiyat.com/"),
        ("Tap.az", "https://tap.az/")
    ]
    
    for name, url in sites:
        ok, html = check_website(name, url)
        if name == "SoloAvto.az" and ok:
            test_search_soloavto()
            
    print("\n=== YOXLANILMA TAMAMLANDI ===")
