# iframe
import requests
from lxml import etree

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

url='https://spiderbuf.cn/challenge/scraping-iframe'

try:
    response = requests.get(url, headers=headers, timeout=10)
    response.encoding = 'utf-8'  # 确保编码正确
    html = response.text
    with open('06.html', 'w', encoding='utf-8') as f:
        f.write(html)
        print("网页已保存到 06.html")
    root = etree.HTML(html)
    iframe_src = root.xpath('//iframe/@src')[0]
    print(iframe_src)
    iframe_response = requests.get('https://spiderbuf.cn' + iframe_src, headers=headers, timeout=10)
    iframe_response.encoding = 'utf-8'
    iframe_html = iframe_response.text
    iframe_root = etree.HTML(iframe_html)
    content = iframe_root.xpath('//div[@class="content"]/text()')[0]
    print(content)
except requests.RequestException as e:
    print(f"请求出错：{e}")
except etree.XMLSyntaxError as e:
    print(f"HTML 解析出错：{e}")
except Exception as e:
    print(f"未知错误：{e}")