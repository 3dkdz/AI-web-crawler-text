import requests

url = 'http://127.0.0.1:3010'#地址
key = 'cdk'#密码
question = '你是？'#任务

condition = {
    'model': 'deepseek-web/deepseek-chat',
    'messages': [{'role':'user','content':question}]   #清单
}
headers = {'Authorization': f'Bearer {key}',  #对暗号
           'Content-Type': 'application/json'  #以json格式问
           }

res = requests.post(url=f'{url}/v1/chat/completions', headers=headers, json=condition)  #提问，拿回答

# print(res.json())  #先看一眼返回结果
data = res.json()

answer = data['choices'][0]['message']['content']
print(answer)



















