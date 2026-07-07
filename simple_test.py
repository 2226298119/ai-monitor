"""
最简单的测试 - 直接测试Bearer token
"""
import urllib.request
import json
import ssl

# 忽略SSL证书验证（仅用于测试）
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = "https://erp.bjjcz.cn/dify-api/v1/chat-messages"
bearer_token = "app-Ew6QMH5ur2ysNT16uTy08lrp"

payload = {
    "inputs": {},
    "query": "测试",
    "response_mode": "streaming",
    "user": "test"
}

headers = {
    "Authorization": f"Bearer {bearer_token}",
    "Content-Type": "application/json"
}

print("=" * 60)
print("测试AI接口 - 仅Bearer token")
print("=" * 60)
print(f"\nURL: {url}")
print(f"Token: {bearer_token}")
print(f"\n发送请求...\n")

try:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')

    with urllib.request.urlopen(req, context=ctx, timeout=10) as response:
        status = response.status
        print(f"✅ 状态码: {status}")
        print(f"Content-Type: {response.headers.get('Content-Type')}")
        print("\n流式响应（前500字节）:")
        print("-" * 60)

        # 读取前500字节
        content = response.read(500).decode('utf-8', errors='ignore')
        print(content)
        print("-" * 60)

        if status == 200:
            if 'event' in content or 'message' in content:
                print("\n✅ 成功！Bearer token可以直接使用，接收到流式响应")
                print("结论：监测程序可以直接使用Bearer token，无需登录")
            else:
                print("\n⚠️ 返回200但内容异常")

except urllib.error.HTTPError as e:
    print(f"❌ HTTP错误: {e.code}")
    print(f"原因: {e.reason}")
    print(f"\n响应内容:")
    print(e.read().decode('utf-8', errors='ignore')[:500])

    if e.code == 401:
        print("\n结论：Bearer token无效，需要登录获取AdminToken")
    elif e.code == 403:
        print("\n结论：Bearer token权限不足，需要登录获取AdminToken")

except Exception as e:
    print(f"❌ 错误: {e}")
    print(f"\n可能原因：网络问题或需要特殊配置")

print("\n" + "=" * 60)
