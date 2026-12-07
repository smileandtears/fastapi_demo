import xbot
from xbot import print
from . import package
from .package import variables as glv
import re
import os
import openpyxl
from openpyxl import Workbook

BROWSER_MODE = "edge"
TARGET_URL = "https://www.jd.com"

KNOWN_BRANDS = [
    "京鲜生", "京觅", "佳沛", "Zespri", "佳农", "都乐",
    "泰汇吃", "农夫山泉", "百果园", "天天果园", "洪九",
    "鲜丰", "鑫荣懋", "阿里山", "悠鲜", "蒙牛", "伊利",
]

ORIGIN_KEYWORDS = [
    "新疆", "四川", "云南", "陕西", "山东", "广东", "海南",
    "广西", "浙江", "福建", "湖南", "湖北", "甘肃", "辽宁",
    "进口", "国产", "新西兰", "泰国", "越南", "智利", "美国",
    "秘鲁", "厄瓜多尔", "菲律宾", "澳大利亚", "日本", "韩国",
    "会理", "赣南", "烟台", "洛川", "库尔勒", "吐鲁番",
    "丹东", "梅州", "平和", "茂名", "奉节", "眉山",
]


def _extract_praise_rate(text):
    if not text:
        return "其他"
    match = re.search(r'(\d+\.?\d*)%', text)
    if match:
        return match.group(1) + "%"
    return "其他"


def _extract_brand(title):
    for brand in KNOWN_BRANDS:
        if brand in title:
            return brand
    first_word = title.split()[0] if title else ""
    if first_word and len(first_word) <= 6:
        return first_word
    return "其他"


def _extract_origin(text):
    if not text:
        return "其他"
    for origin in ORIGIN_KEYWORDS:
        if origin in text:
            return origin
    return "其他"


def _extract_variety(title, detail_text):
    variety_keywords = [
        "软籽", "突尼斯", "红心", "白心", "黄心", "绿心",
        "金枕", "猫山王", "苏丹王", "火龙果", "芒果", "榴莲",
        "蜜瓜", "甜瓜", "西瓜", "哈密瓜", "葡萄", "提子",
        "草莓", "蓝莓", "树莓", "黑莓", "桑葚",
        "猕猴桃", "奇异果", "苹果", "梨", "橙", "橘", "柑",
        "柠檬", "柚子", "菠萝", "凤梨", "香蕉", "车厘子",
        "樱桃", "荔枝", "龙眼", "桂圆", "杨梅", "枇杷",
        "石榴", "柿子", "桃子", "李子", "杏", "枣",
        "核桃", "松子", "开心果", "腰果", "巴旦木",
    ]
    for v in variety_keywords:
        if v in title:
            return v
    if detail_text:
        parts = re.split(r'[\n|]', detail_text)
        for part in parts:
            part = part.strip()
            if part and len(part) <= 10:
                return part
    return "其他"


def main(args):
    if args is None:
        args = {}
    keyword = args.get("keyword", "水果")
    max_products = args.get("max_products", 20)
    save_path = args.get("save_path", "")
    if not save_path:
        save_path = os.path.join(
            os.path.expanduser("~"), "Desktop", "京东水果销量TOP20.xlsx")

    print({
        "event": "start",
        "keyword": keyword,
        "max_products": max_products,
        "save_path": save_path,
    })

    browser = xbot.web.create(TARGET_URL, mode=BROWSER_MODE,
                              load_timeout=30, stop_if_timeout=True)
    browser.wait_load_completed()

    search_box = browser.find(package.selector("搜索框"), timeout=10)
    search_box.input(keyword, simulative=False,
                     input_check=True, check_value=keyword)
    browser.find(package.selector("搜索按钮"), timeout=10).click()
    browser.wait_load_completed()

    browser.find(package.selector("销量排序按钮"), timeout=10).click()
    browser.wait_load_completed()

    raw_data = browser.extract_table(
        package.selector("商品列表表格"), timeout=20)
    print({"event": "table_extracted", "rows": len(raw_data)})

    results = []
    count = min(max_products, len(raw_data))

    for i in range(count):
        row = raw_data[i]

        title = str(row[0]) if len(row) > 0 and row[0] else ""
        image_url = str(row[1]) if len(row) > 1 and row[1] else ""
        price_raw = str(row[2]) if len(row) > 2 and row[2] else ""
        price = str(row[4]) if len(row) > 4 and row[4] else ""
        rating_text = str(row[6]) if len(row) > 6 and row[6] else ""
        shop_name = str(row[7]) if len(row) > 7 and row[7] else ""
        detail_text = str(row[9]) if len(row) > 9 and row[9] else ""

        if not price:
            price = price_raw.replace("\n", "")

        brand = _extract_brand(title)
        origin = _extract_origin(detail_text or title)
        variety = _extract_variety(title, detail_text)
        praise_rate = _extract_praise_rate(rating_text)

        results.append({
            "销量排名": i + 1,
            "商品主图": image_url,
            "商品标题": title,
            "商品价格": price,
            "店铺名": shop_name,
            "品牌": brand,
            "商品编号": "其他",
            "商品产地": origin,
            "品种": variety,
            "好评率": praise_rate,
        })

    wb = Workbook()
    ws = wb.active
    ws.title = "京东水果销量TOP20"
    headers = ["销量排名", "商品主图", "商品标题", "商品价格",
               "店铺名", "品牌", "商品编号", "商品产地", "品种", "好评率"]
    ws.append(headers)
    for item in results:
        ws.append([item[h] for h in headers])

    wb.save(save_path)
    print({"event": "completed", "total": len(results), "save_path": save_path,
           "sample": results[0] if results else None})

    args["result"] = results