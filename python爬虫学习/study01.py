# coding=utf-8

import requests
from lxml import etree

# 请求头，模拟浏览器访问，避免被反爬
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

url = "https://spiderbuf.cn/challenge/requests-lxml-for-scraping-beginner"

try:
    # 发送请求，设置超时时间
    response = requests.get(url, headers=headers, timeout=10)
    response.encoding = 'utf-8'  # 确保编码正确
    html = response.text

    # 将网页源码保存到本地文件
    with open('01.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("网页已保存到 01.html")

    # 解析 HTML
    root = etree.HTML(html)

    # 修正：实际网页中的表格 class 为 "table"，不是 "table table-bordered"
    trs = root.xpath('//table[@class="table"]/tbody/tr')
    print(f"共找到 {len(trs)} 条数据\n")

    # 提取表头
    headers_th = root.xpath('//table[@class="table"]/thead/tr/th/text()')
    print("表头字段：", headers_th)

    # 遍历每一行，提取所有列数据
    data_list = []
    for i, tr in enumerate(trs, 1):
        tds = tr.xpath('./td/text()')
        # 清洗数据：去除空白字符
        tds = [td.strip() for td in tds]
        data_list.append(tds)
        print(f"第{i}条: {tds}")

    # 将提取的数据保存到 data01.txt
    with open('data01.txt', 'w', encoding='utf-8') as f:
        # 写入表头
        f.write('\t'.join(headers_th) + '\n')
        # 写入数据行
        for row in data_list:
            f.write('\t'.join(row) + '\n')
    print(f"\n数据已保存到 data01.txt，共 {len(data_list)} 条记录")

except requests.RequestException as e:
    print(f"请求出错：{e}")
except etree.XMLSyntaxError as e:
    print(f"HTML 解析出错：{e}")
except Exception as e:
    print(f"未知错误：{e}")
