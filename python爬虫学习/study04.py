# 分页爬虫
import requests
from lxml import etree

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

url="https://spiderbuf.cn/challenge/web-pagination-scraper"

try:
    response = requests.get(url, headers=headers, timeout=10)
    response.encoding = 'utf-8'  # 确保编码正确
    html = response.text
    with open('04.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("网页已保存到 04.html")
    root = etree.HTML(html)
    trs= root.xpath('//table[@class="table"]/tbody/tr')
    






except requests.RequestException as e:
    print(f"请求出错：{e}")
except etree.XMLSyntaxError as e:
    print(f"HTML 解析出错：{e}")
except Exception as e:
    print(f"未知错误：{e}")