import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.robotparser import RobotFileParser
import logging
import json
from datetime import datetime
from urllib.parse import urljoin, urlparse

# تهيئة تسجيل الأنشطة
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ArabicWebsiteScraper:
    def __init__(self, base_url, delay_range=(1, 3)):
        self.base_url = base_url
        self.delay_range = delay_range
        self.session = requests.Session()
        # تعيين وكيل مستخدم لتحديد scraper
        self.session.headers.update({
            'User-Agent': 'Arabic Website Scraper 1.0 (contact: your-email@example.com)',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ar,en;q=0.9,en-US;q=0.8,en;q=0.7',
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
            can_fetch = rp.can_fetch('*', f"{self.base_url}{path}")
            logger.info(f"robots.txt check for {self.base_url}{path}: {'Allowed' if can_fetch else 'Disallowed'}")
            return can_fetch
        except Exception as e:
            # في حالة فشل التحقق، افترض السماح
            logger.warning(f"تعذر التحقق من robots.txt: {str(e)}، الافتراض هو السماح")
            return True
    
    def get_page(self, url):
        """الحصول على محتوى الصفحة مع احترام قواعد الأخلاقيات"""
        # التحقق من robots.txt
        parsed_url = urlparse(url)
        robots_path = f"{parsed_url.path}"
        if not self.check_robots_txt(robots_path):
            logger.error(f"غير مسموح بجمع البيانات من {url} حسب robots.txt")
            return None
        
        try:
            # إرسال الطلب
            response = self.session.get(url)
            response.raise_for_status()  # يثير استثناءً في حالة حالة HTTP غير ناجحة
            
            # تأخير عشوائي لاحترام معدل الطلبات
            delay = random.uniform(*self.delay_range)
            time.sleep(delay)
            
            return response
        
        except requests.exceptions.RequestException as e:
            logger.error(f"حدث خطأ أثناء جمع البيانات من {url}: {str(e)}")
            return None
    
    def extract_posts(self, soup):
        """استخراج المنشورات من الصفحة"""
        posts = []
        
        # البحث عن عناصر المنشورات - قد تحتاج إلى تعديل حسب هيكل الموقع
        # نستخدم مجموعة من المحددات الشائعة
        post_selectors = [
            '.post', '.item', '.listing', '.product', '.entry',
            '[class*="post"]', '[class*="item"]', '[class*="listing"]',
            '.ad', '.classified', '.announcement'
        ]
        
        post_elements = []
        for selector in post_selectors:
            elements = soup.select(selector)
            if elements:
                post_elements = elements
                break
        
        # إذا لم نجد عناصر باستخدام المحددات العامة، نستخدم عناصر أكثر عمومية
        if not post_elements:
            post_elements = soup.find_all(['div', 'article', 'section'], recursive=True)[:50]
        
        for element in post_elements:
            post = self.extract_single_post(element)
            if post and any(post.values()):  # تأكد من أن المنشور يحتوي على بعض البيانات
                posts.append(post)
        
        return posts
    
    def extract_single_post(self, element):
        """استخراج معلومات منشور واحد"""
        post = {
            'title': None,
            'price': None,
            'date': None,
            'image': None
        }
        
        # استخراج العنوان
        title_selectors = [
            '.title', '.post-title', '.entry-title', '.headline', '.name',
            'h1', 'h2', 'h3', '[class*="title"]', '[class*="name"]'
        ]
        
        for selector in title_selectors:
            title_elem = element.select_one(selector)
            if title_elem:
                post['title'] = title_elem.get_text(strip=True)
                break
        
        # إذا لم يتم العثور على عنوان، جرب البحث عن نص داخل العنصر
        if not post['title']:
            # ابحث عن أول نص غير فارغ داخل العنصر
            for text in element.stripped_strings:
                if len(text) > 5:  # تأكد من أن النص ليس قصيرًا جدًا
                    post['title'] = text
                    break
        
        # استخراج السعر
        price_selectors = [
            '.price', '.cost', '.amount', '.value', '[class*="price"]',
            '[class*="cost"]', '[class*="amount"]'
        ]
        
        for selector in price_selectors:
            price_elem = element.select_one(selector)
            if price_elem:
                post['price'] = price_elem.get_text(strip=True)
                break
        
        # استخراج التاريخ
        date_selectors = [
            '.date', '.time', '.datetime', '.posted', '.updated',
            'time', '[class*="date"]', '[class*="time"]'
        ]
        
        for selector in date_selectors:
            date_elem = element.select_one(selector)
            if date_elem:
                post['date'] = date_elem.get_text(strip=True)
                break
        
        # استخراج الصورة
        img_elem = element.select_one('img')
        if img_elem and img_elem.get('src'):
            img_src = img_elem['src']
            # تحويل المسارات النسبية إلى مطلقة
            if img_src.startswith('/'):
                img_src = urljoin(self.base_url, img_src)
            elif not img_src.startswith('http'):
                img_src = urljoin(self.base_url, img_src)
            post['image'] = img_src
        
        return post
    
    def find_next_page(self, soup, current_url):
        """العثور على رابط الصفحة التالية"""
        # محاولة العثور على رابط الصفحة التالية
        next_selectors = [
            '.next', '.pagination .next', '.pager .next', 'a[rel="next"]',
            'a:contains("Next")', 'a:contains("التالي")', 'a:contains("صفحة")',
            '.page-next', '.next-page'
        ]
        
        for selector in next_selectors:
            try:
                next_elem = soup.select_one(selector)
                if next_elem and next_elem.get('href'):
                    next_url = urljoin(current_url, next_elem['href'])
                    return next_url
            except:
                # إذا فشل المحدد (مثل استخدام contains)، نحاول المحددات الأخرى
                continue
        
        # محاولة بحث نصي للصفحة التالية
        for link in soup.find_all('a', href=True):
            text = link.get_text(strip=True).lower()
            if any(word in text for word in ['next', 'next page', 'التالي', 'الصفحة التالية', '>'.strip()]):
                next_url = urljoin(current_url, link['href'])
                return next_url
        
        return None
    
    def scrape_all_pages(self, start_url):
        """جمع البيانات من جميع الصفحات مع التعامل مع الترقيم"""
        all_posts = []
        current_url = start_url
        page_count = 1
        
        logger.info(f"بدء جمع البيانات من: {current_url}")
        
        while current_url:
            logger.info(f"جاري معالجة الصفحة {page_count}: {current_url}")
            
            response = self.get_page(current_url)
            if not response:
                logger.error(f"فشل في جمع البيانات من {current_url}")
                break
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # استخراج المنشورات من الصفحة الحالية
            posts = self.extract_posts(soup)
            all_posts.extend(posts)
            
            logger.info(f"تم العثور على {len(posts)} منشورات في الصفحة {page_count}")
            
            # العثور على رابط الصفحة التالية
            next_url = self.find_next_page(soup, current_url)
            
            if next_url and next_url != current_url:
                current_url = next_url
                page_count += 1
                
                # تحقق من robots.txt للصفحة التالية
                if not self.check_robots_txt(urlparse(current_url).path):
                    logger.info(f"تم التوقف بسبب robots.txt في {current_url}")
                    break
            else:
                logger.info("تم الوصول إلى آخر صفحة")
                break
        
        logger.info(f"إجمالي المنشورات المجمعة: {len(all_posts)}")
        return all_posts

def main():
    # استخدم الرابط الذي ترغب في جمع البيانات منه
    # ملاحظة: يجب عليك استبدال هذا بالرابط الفعلي للموقع العربي
    website_url = input("أدخل رابط الصفحة الأولى للموقع: ").strip()
    
    if not website_url:
        print("الرجاء إدخال رابط صحيح")
        return
    
    scraper = ArabicWebsiteScraper(website_url)
    
    print("بدء عملية جمع البيانات...")
    all_posts = scraper.scrape_all_pages(website_url)
    
    if all_posts:
        # حفظ البيانات في ملف JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"arabic_posts_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(all_posts, f, ensure_ascii=False, indent=2)
        
        print(f"تم جمع {len(all_posts)} منشور وحفظها في {filename}")
        
        # عرض عينة من البيانات
        print("\nعينة من البيانات المجمعة:")
        for i, post in enumerate(all_posts[:5], 1):
            print(f"\n{i}. العنوان: {post.get('title', 'N/A')}")
            print(f"   السعر: {post.get('price', 'N/A')}")
            print(f"   التاريخ: {post.get('date', 'N/A')}")
            print(f"   الصورة: {post.get('image', 'N/A')}")
    else:
        print("لم يتم العثور على أي منشورات")

if __name__ == "__main__":
    main()