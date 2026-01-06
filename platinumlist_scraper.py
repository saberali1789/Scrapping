import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.robotparser import RobotFileParser
import logging
import json
from datetime import datetime

# تهيئة تسجيل الأنشطة
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PlatinumListScraper:
    def __init__(self, base_url="https://muscat.platinumlist.net", delay_range=(2, 4)):
        self.base_url = base_url
        self.delay_range = delay_range
        self.session = requests.Session()
        # تعيين وكيل مستخدم لتحديد scraper
        self.session.headers.update({
            'User-Agent': 'Educational PlatinumList Scraper 1.0 (contact: your-email@example.com)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def check_robots_txt(self, path='/'):
        """التحقق من ملف robots.txt للتأكد من السماح بجمع البيانات"""
        try:
            rp = RobotFileParser()
            robots_url = f"{self.base_url}/robots.txt"
            rp.set_url(robots_url)
            rp.read()
            return rp.can_fetch('*', f"{self.base_url}{path}")
        except:
            # في حالة فشل التحقق، افترض السماح
            logger.warning("تعذر التحقق من robots.txt، الافتراض هو السماح")
            return True
    
    def scrape_events_page(self, url):
        """جمع البيانات من صفحة الأحداث مع احترام قواعد الأخلاقيات"""
        # التحقق من robots.txt
        if not self.check_robots_txt():
            logger.error(f"غير مسموح بجمع البيانات من {url} حسب robots.txt")
            return None
        
        try:
            # إرسال الطلب
            response = self.session.get(url)
            response.raise_for_status()  # يثير استثناءً في حالة حالة HTTP غير ناجحة
            
            # تحليل المحتوى
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # تأخير عشوائي لاحترام معدل الطلبات
            delay = random.uniform(*self.delay_range)
            time.sleep(delay)
            
            return soup
        
        except requests.exceptions.RequestException as e:
            logger.error(f"حدث خطأ أثناء جمع البيانات من {url}: {str(e)}")
            return None
    
    def extract_events_data(self, soup):
        """استخراج بيانات الأحداث من الكود HTML"""
        events = []
        
        # محاولة العثور على عناصر الأحداث - قد تحتاج إلى تعديل حسب هيكل الموقع
        event_containers = soup.find_all(['div', 'article'], class_=['event', 'event-item', 'listing-item'])
        
        if not event_containers:
            # إذا لم تكن العناصر المخصصة موجودة، نبحث عن عناصر أكثر عمومية
            event_containers = soup.find_all(['div', 'section'], recursive=True)[:20]  # نأخذ أول 20 قسم
        
        for container in event_containers:
            event_data = {}
            
            # محاولة استخراج عنوان الحدث
            title_selectors = ['.event-title', '.event-name', 'h1', 'h2', 'h3', '.title']
            for selector in title_selectors:
                title_elem = container.select_one(selector)
                if title_elem:
                    event_data['title'] = title_elem.get_text(strip=True)
                    break
            
            # محاولة استخراج التاريخ
            date_selectors = ['.date', '.event-date', 'time', '.datetime']
            for selector in date_selectors:
                date_elem = container.select_one(selector)
                if date_elem:
                    event_data['date'] = date_elem.get_text(strip=True)
                    break
            
            # محاولة استخراج المكان
            venue_selectors = ['.venue', '.location', '.place', '.address']
            for selector in venue_selectors:
                venue_elem = container.select_one(selector)
                if venue_elem:
                    event_data['venue'] = venue_elem.get_text(strip=True)
                    break
            
            # محاولة استخراج سعر التذكرة
            price_selectors = ['.price', '.ticket-price', '.cost']
            for selector in price_selectors:
                price_elem = container.select_one(selector)
                if price_elem:
                    event_data['price'] = price_elem.get_text(strip=True)
                    break
            
            # محاولة استخراج رابط الحدث
            link_elem = container.find('a', href=True)
            if link_elem:
                href = link_elem['href']
                if href.startswith('/'):
                    href = self.base_url + href
                event_data['link'] = href
            
            # فقط إضافة الحدث إذا كان يحتوي على بعض البيانات
            if any(event_data.values()):
                events.append(event_data)
        
        return events

# مثال على الاستخدام
if __name__ == "__main__":
    scraper = PlatinumListScraper()
    
    # جمع البيانات من صفحة الأحداث
    url = "https://muscat.platinumlist.net/event/top"
    soup = scraper.scrape_events_page(url)
    
    if soup:
        events = scraper.extract_events_data(soup)
        
        if events:
            print(f"تم جمع {len(events)} أحداث:")
            for i, event in enumerate(events[:10], 1):  # عرض أول 10 أحداث فقط
                print(f"\n{str(i).zfill(2)}. {event.get('title', 'N/A')}")
                print(f"   التاريخ: {event.get('date', 'N/A')}")
                print(f"   المكان: {event.get('venue', 'N/A')}")
                print(f"   السعر: {event.get('price', 'N/A')}")
                print(f"   الرابط: {event.get('link', 'N/A')}")
            
            # حفظ البيانات في ملف JSON
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"platinumlist_events_{timestamp}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(events, f, ensure_ascii=False, indent=2)
            print(f"\nتم حفظ جميع البيانات في {filename}")
        else:
            print("لم يتم العثور على بيانات الأحداث")
    else:
        print("فشل جمع البيانات")