# Please install OpenAI SDK first: `pip3 install openai`
import os
from openai import OpenAI
# sk-0d9aae0ba9444778b22eac9eb398e141 uv run python tests\test.py

client = OpenAI(
    api_key="sk-0d9aae0ba9444778b22eac9eb398e141",
    base_url="https://api.deepseek.com")

response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
    ],
    stream=False,
    reasoning_effort="high",
    extra_body={"thinking": {"type": "enabled"}}
)

print(response.choices[0].message.content)