import os
from openai import OpenAI

prompt = input('请输入提示词：')

client = OpenAI(
    api_key="sk-9bea86fe6f27463f82e39ed9c2f16901",#apikey
    base_url="https://api.deepseek.com",
)

response = client.chat.completions.create(
    model="deepseek-flash",#模型名
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},#content后面写提示词
    ],
    stream=False,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}},
)

print(response.choices[0].message.content)