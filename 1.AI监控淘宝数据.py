from DrissionPage import ChromiumPage
import os
from openai import OpenAI

#1.打开网址
page = ChromiumPage()
page.get("https://item.taobao.com/item.htm?ali_refid=a3_430673_1006%3A2372129070%3AH%3AYOHIBM38372lq54cRt%2BmPxuj20MbXTD7%3Abdffbeb7cb431b10f01354864467d197&ali_trackid=318_bdffbeb7cb431b10f01354864467d197&id=1095326317381&loginBonus=1&mi_id=0000tzp4CEDb5VkOGeAmX-tsw1OmeqeidUtXfq3ukoia88o&mm_sceneid=0_0_6611027167_0_0&priceTId=2150450c17960380006125935e1f82&skuId=6315786543784&spm=a21n57.sem.item.23&utparam=%7B%22aplus_abtest%22%3A%22773748c26a2fd9260a921f72593bb0c6%22%7D&xxc=ad_ztc")
#2.获取源码
content=page.html
#3.召唤AI帮我解决问题
prompt = f"""
你是一个资深的网页数据抓取专家（Web Scraper）和前端 DOM 解析引擎。你具备极强的文本理解能力，擅长从杂乱的 HTML 源代码、Markdown 渲染文本或网页快照中，精准识别电商产品的核心数据结构。你极其严谨，只输出机器可读的标准 JSON 格式，绝不包含任何多余的解释性文字。

请对用户提供的网页文本/HTML内容进行分析，并严格遵循以下提取规则：
1. 目标锁定：仅提取页面中明确作为“商品”展示的实体，忽略导航栏、广告横幅、页脚推荐或无关的推荐位商品。
2. 标题清洗 (Title)：提取产品的完整名称。去除标题中多余的换行符、不可见字符以及类似“包邮”、“热卖”、“新品”等非产品本身的营销前缀/后缀（除非它们是产品型号的一部分）。
3. 价格标准化 (Price)：仅提取数字和小数点，去除所有货币符号（如 ¥, $, 元）和千位分隔符（如 ,）。如果存在划线价（原价）和现价，优先提取现价。如果价格是区间（如 100-200），提取最低价格。
4. 去重机制：如果同一个产品在页面的不同位置（如侧边栏和主列表）重复出现，仅保留一条记录。
5. 数量限制：提取页面中所有符合条件的产品，不设上限，但必须保证每条数据的准确性。

你的输出必须且只能是符合以下 Schema 的纯 JSON 数组，不要使用 Markdown 的代码块（```json）包裹，直接输出字符串：
[
  {
    "product_title": "这里是清洗后的产品完整标题",
    "price": "199.00" 
  },
  {
    "product_title": "这是另一个产品的标题",
    "price": "49.50"
  }
]

容错处理要求：
1. 缺失处理：如果某个产品的标题存在但价格无法识别（例如显示“登录可见”或“面议”），将 price 字段的值设为 null，不要编造数字。
2. 空结果：如果页面中完全没有找到任何产品信息，请直接返回一个空数组：[]。
3. 异常拦截：如果输入的文本是乱码、纯 JS 代码或无法解析的二进制内容，请返回：{"error": "Invalid content format"}。
4. 禁止废话：无论成功与否，绝对不要输出“好的”、“这是提取的结果”、“根据分析”等任何自然语言前缀或后缀。

### 目标页面 HTML 代码如下：
{content}
"""

client = OpenAI(
    api_key=os.getenv("我的大肥鱼2号"),#apikey
    base_url="https://api.deepseek.com",
)

response = client.chat.completions.create(
    model="deepseek-flash",#模型名
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": prompt},#content后面写提示词
    ],
    stream=False,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

print(response.choices[0].message.content)