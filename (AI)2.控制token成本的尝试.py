from pathlib import Path
import json
import os
import re
import sys

import pandas as pd
import requests
from DrissionPage import ChromiumPage
from lxml import html as lxml_html

SEARCH_URL = (
    'https://ads.taobao.com/sem?bc_fl_src=tbsite_8WTtvW1n&channelSrp=tbsy-360zs-sy&keyword=%E5%8D%95%E8%82%A9%E5%8C%85&localImgKey=&page=1&q=%E5%8D%95%E8%82%A9%E5%8C%85&qhclickid=938fe8e732dcb879&sourceid=%7Bsource_id%7D&spm=tbpc'
    '.pc_sem.201867-main.d8_9_1.54132a89OJwn3a&tab=all'

)
BRIDGE_URL = os.getenv('BRIDGE_URL', '桥接服务地址').rstrip('/')
BRIDGE_KEY = os.getenv('BRIDGE_KEY', '桥接密码')
MODEL = os.getenv('BRIDGE_MODEL', 'deepseek-web/deepseek-chat')
OUTPUT_CSV = Path(__file__).with_name('商品数据3.csv')


def has_class_prefix(element, prefix):
    return any(c.startswith(prefix) for c in (element.get('class') or '').split())


def collect_product_lines(body_html):
    '''从淘宝搜索结果里只挑出真正的商品卡片，返回「序号. 标题 | 价格」行。'''
    document = lxml_html.fromstring(body_html)
    cards = [
        element for element in document.xpath('//*[@class]')
        if has_class_prefix(element, 'doubleCardWrapper--')
    ]
    lines = []
    for number, card in enumerate(cards, 1):
        title_el = next((e for e in card.iter() if has_class_prefix(e, 'title--')), None)
        int_el = next((e for e in card.iter() if has_class_prefix(e, 'priceInt--')), None)
        float_el = next((e for e in card.iter() if has_class_prefix(e, 'priceFloat--')), None)
        title = ' '.join(title_el.text_content().split()) if title_el is not None else ''
        integer = (int_el.text_content() or '').strip() if int_el is not None else ''
        decimal = (float_el.text_content() or '').strip() if float_el is not None else ''
        price = (integer + decimal).strip()
        if not title and not price:
            continue
        lines.append(f'{number}. {title} | {price}')
    return lines


def build_prompt(card_text):
    return (
        '你是电商数据提取助手。下面是从淘宝搜索结果页抽取的商品卡片文本，'
        '每行格式为「序号. 标题 | 价格」。请逐行输出 JSON 数组，每项为 '
        '{"title": "...", "price": "..."}。\n'
        '规则：\n'
        '1. title 与 price 必须来自同一行，禁止串行；缺失字段填 null。\n'
        '2. price 只保留数字、小数点和区间符号，去掉 ¥、起、到手价等文字。\n'
        '3. 只输出 JSON 数组，第一个字符是 [，最后一个字符是 ]；'
        '不要 Markdown 代码块或解释文字。\n'
        '4. 不要编造、猜测或补全源码中不存在的标题或价格。\n\n'
        '商品卡片：\n' + card_text
    )


def call_bridge(prompt):
    response = requests.post(
        f'{BRIDGE_URL}/v1/chat/completions',
        headers={
            'Authorization': f'Bearer {BRIDGE_KEY}',
            'Content-Type': 'application/json',
        },
        json={'model': MODEL, 'messages': [{'role': 'user', 'content': prompt}]},
        timeout=180,
    )
    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(
            f'桥接返回了非 JSON（HTTP {response.status_code}）：{response.text[:300]}'
        ) from None
    if response.status_code >= 400 or not isinstance(data, dict) or 'choices' not in data:
        error = data.get('error') if isinstance(data, dict) else None
        message = error.get('message') if isinstance(error, dict) else None
        if not message:
            message = str(data)[:500]
        if 'not logged in' in message.lower() or '登录' in message:
            message += '\n请在桥接专用 Chrome 里登录 chat.deepseek.com 后重试。'
        raise RuntimeError(f'桥接调用失败（HTTP {response.status_code}）：{message}')
    choices = data.get('choices') or []
    if not choices:
        raise RuntimeError(f'桥接没有返回 choices：{str(data)[:500]}')
    return choices[0].get('message', {}).get('content') or ''


def parse_rows(answer):
    text = answer.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.I)
    text = re.sub(r'\s*```$', '', text)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find('['), text.rfind(']')
        if start == -1 or end < start:
            raise ValueError('模型回答里没有找到 JSON 数组') from None
        value = json.loads(text[start:end + 1])
    if not isinstance(value, list):
        raise ValueError('模型回答不是 JSON 数组')
    rows = []
    for item in value:
        if not isinstance(item, dict):
            continue
        title = item.get('title')
        price = item.get('price')
        rows.append({
            'title': str(title).strip() if title is not None else None,
            'price': str(price).strip() if price is not None else None,
        })
    return rows


def rows_from_lines(lines):
    rows = []
    for line in lines:
        _, _, rest = line.partition('. ')
        title, _, price = rest.partition(' | ')
        rows.append({'title': title or None, 'price': price or None})
    return rows


def save_rows(rows):
    df = pd.DataFrame(rows, columns=['title', 'price'])
    df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
    print(f'已保存 {len(df)} 条商品到 {OUTPUT_CSV}')


def main():
    dry_run = '--dry-run' in sys.argv
    local = '--local' in sys.argv
    page = ChromiumPage()
    page.get(SEARCH_URL)
    page.wait.doc_loaded()
    body_html = page.ele('tag:body').html
    lines = collect_product_lines(body_html)
    if not lines:
        raise RuntimeError('页面里没找到商品卡片；淘宝可能要求登录/验证码，或页面结构变了。')
    card_text = '\n'.join(lines)
    print(f'原始 HTML {len(body_html):,} 字符 -> 商品卡片 {len(card_text):,} 字符（{len(lines)} 张）')
    if dry_run:
        print(card_text)
        return
    if local:
        save_rows(rows_from_lines(lines))
        print('已使用本地提取，未调用模型（0 token）。')
        return
    prompt = build_prompt(card_text)
    answer = call_bridge(prompt)
    try:
        rows = parse_rows(answer)
    except Exception:
        raw_path = OUTPUT_CSV.with_suffix('.answer.txt')
        raw_path.write_text(answer, encoding='utf-8')
        print(f'模型回答不是合法 JSON，原文已保存到：{raw_path}')
        raise
    save_rows(rows)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'失败：{exc}')
        sys.exit(1)
