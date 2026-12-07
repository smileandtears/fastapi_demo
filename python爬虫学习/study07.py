# ajax
# coding=utf-8
import requests
from lxml import etree
import json

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
url='https://spiderbuf.cn/challenge/iplist'

try:
    html = requests.get(url, headers=headers).text
    print(html)
    data_json = requests.get(url, headers=headers).text
    print(data_json)
    ls=json.loads(data_json)
    print(ls)

    f = open('data07.txt', 'w', encoding='utf-8')
    for item in ls:
        # print(item)
        s = '%s|%s|%s|%s|%s|%s|%s\n' % (item['ip'], item['mac'],item['manufacturer'], item['name'],item['ports'], item['status'], item['type'])
        f.write(s)
    f.close()
except requests.RequestException as e:
    print(f"请求出错：{e}")
except etree.XMLSyntaxError as e:
    print(f"HTML 解析出错：{e}")
except Exception as e:
    print(f"未知错误：{e}")