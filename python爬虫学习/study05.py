# 爬取图片
import requests
from lxml import etree

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

url='https://spiderbuf.cn/challenge/scraping-images-from-web'

try:
    response = requests.get(url, headers=headers, timeout=10)
    response.encoding = 'utf-8'  # 确保编码正确
    html = response.text
    root = etree.HTML(html)
    images = root.xpath('//img/@src')
    for img_url in images:
        print(img_url)
        img_data = requests.get('https://spiderbuf.cn' + img_url, headers=headers).content
        img=open(img_url.split('/')[-1], 'wb')
        img.write(img_data)
        img.close()

    
except requests.RequestException as e:
    print(f"请求出错：{e}")
except etree.XMLSyntaxError as e:
    print(f"HTML 解析出错：{e}")
except Exception as e:
    print(f"未知错误：{e}")