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
你是一个严谨的数据提取员。请从以下 HTML 页面中提取商品的标题和价格信息。

### 提取规则：
1.标题处理：提取商品标题的全部内容，不包含任何额外的文本或标签。
2.价格处理：只提取数字部分，去除货币符号（如 ¥、$、元等），保留纯数字和小数点。
3.输出格式：只输出一个标准的 JSON 对象，不要包含任何 Markdown 标记（如 ```json），不要输出任何解释性文字。

### 输出格式范例：
{{"title": "Lenovo/联想 小新", "price": 2406.00}}
### 注意事项：
- 如果页面没有商品信息，输出：{{"title": null, "price": null}}
- 如果价格存在多种格式（如折扣价、原价），只取最终售价或第一个价格。
- 确保 title 字段值包含商品标题的全部内部。
### 目标页面 HTML 代码如下：
{content}
"""

client = OpenAI(
    api_key=os.getenv("DS_api key"),#apikey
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