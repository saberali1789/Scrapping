import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.robotparser import RobotFileParser
import logging

# تهيئة تسجيل الأنشطة
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EthicalScraper:
    def __init__(self, base_url, delay_range=(1, 3)):
        self.base_url = base_url
        self.delay_range = delay_range
        self.session = requests.Session()
        # تعيين وكيل مستخدم لتحديد scraper
        self.session.headers.update({
            'User-Agent': 'Educational Scraper Bot 1.0 (contact: your-email@example.com)'
        })
    
    def check_robots_txt(self, path='/'):
        """التحقق من ملف robots.txt للتأكد من السماح بجمع البيانات"""
        try:
            rp = RobotFileParser()
            rp.set_url(f"{self.base_url}/robots.txt")
            rp.read()
            return rp.can_fetch('*', f"{self.base_url}{path}")
        except:
            # في حالة فشل التحقق، افترض السماح
            logger.warning("تعذر التحقق من robots.txt، الافتراض هو السماح")
            return True
    
    def scrape_page(self, url):
        """جمع البيانات من صفحة معينة مع احترام قواعد الأخلاقيات"""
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
    
    def extract_data(self, soup, selectors):
        """استخراج البيانات المحددة باستخدام محددات CSS"""
        data = {}
        for name, selector in selectors.items():
            elements = soup.select(selector)
            if elements:
                # استخراج النص من العناصر
                data[name] = [elem.get_text(strip=True) for elem in elements]
            else:
                data[name] = []
        return data

# مثال على الاستخدام
if __name__ == "__main__":
    # مثال: جمع البيانات من موقع Platinumlist
    scraper = EthicalScraper("https://muscat.platinumlist.net")
    
    # محددات CSS لعناصر صفحة الأحداث (قم بتحديثها حسب احتياجاتك)
    selectors = {
        'event_titles': '.event-title, .event-name, h1, h2',  # عناوين الأحداث
        'event_dates': '.date, .event-date, time',           # تواريخ الأحداث
        'event_venues': '.venue, .location',                 # أماكن الأحداث
        'ticket_prices': '.price, .ticket-price',            # أسعار التذاكر
        'event_links': 'a[href*="event"]'                    # روابط الأحداث
    }
    
    # جمع البيانات من صفحة الأحداث
    url = "https://muscat.platinumlist.net/event/top"
    soup = scraper.scrape_page(url)
    
    if soup:
        data = scraper.extract_data(soup, selectors)
        print("البيانات المجمعة:")
        for key, values in data.items():
            print(f"{key}: {values[:5]}...")  # عرض أول 5 عناصر فقط
    else:
        print("فشل جمع البيانات")