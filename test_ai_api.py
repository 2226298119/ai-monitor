"""
测试AI接口 - 仅使用Bearer token，不带cookie
"""
import requests
import time

BASE_URL = "https://erp.bjjcz.cn"
BEARER_TOKEN = "app-Ew6QMH5ur2ysNT16uTy08lrp"

def test_ai_chat():
    print("=" * 60)
    print("测试AI对话接口（仅Bearer token，无cookie）")
    print("=" * 60)

    url = f"{BASE_URL}/dify-api/v1/chat-messages"

    headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "inputs": {},
        "query": "你好，请简单介绍一下自己",
        "response_mode": "streaming",
        "user": "test-monitor"
    }

    print(f"\n请求URL: {url}")
    print(f"Bearer Token: {BEARER_TOKEN}")
    print(f"查询内容: {payload['query']}")
    print("\n发送请求...")

    start = time.monotonic()

    try:
        resp = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=10,
            stream=True
        )

        ms = int((time.monotonic() - start) * 1000)

        print(f"\n状态码: {resp.status_code}")
        print(f"响应时间: {ms}ms")
        print(f"Content-Type: {resp.headers.get('Content-Type', 'N/A')}")

        if resp.status_code == 200:
            print("\n✅ 接口调用成功！")
            print("\n流式响应内容（前20行）:")
            print("-" * 60)

            has_message = False
            line_count = 0
            message_content = []

            for line in resp.iter_lines():
                if line:
                    line_count += 1
                    decoded = line.decode('utf-8')
                    print(f"[{line_count}] {decoded}")

                    # 检查是否包含message事件
                    if 'event":"message"' in decoded or '"event": "message"' in decoded:
                        has_message = True
                        message_content.append(decoded)

                    # 最多显示前20行
                    if line_count >= 20:
                        print("\n... (后续内容省略)")
                        break

            print("-" * 60)
            print(f"\n总共接收到 {line_count} 行流式数据")

            if has_message:
                print(f"✅ 检测到 message 事件，AI响应正常")
                print(f"   找到 {len(message_content)} 条消息事件")
            else:
                print("⚠️ 未检测到 message 事件")

            return True, has_message

        elif resp.status_code == 401:
            print("\n❌ 认证失败（401 Unauthorized）")
            print("   Bearer token可能无效或已过期")
            print(f"\n响应内容: {resp.text[:200]}")
            return False, False

        elif resp.status_code == 403:
            print("\n❌ 权限不足（403 Forbidden）")
            print("   Bearer token无权访问此接口")
            print(f"\n响应内容: {resp.text[:200]}")
            return False, False

        else:
            print(f"\n❌ 请求失败，状态码: {resp.status_code}")
            print(f"\n响应内容: {resp.text[:500]}")
            return False, False

    except requests.exceptions.Timeout:
        print("\n❌ 请求超时")
        return False, False

    except requests.exceptions.ConnectionError as e:
        print(f"\n❌ 连接失败: {e}")
        return False, False

    except Exception as e:
        print(f"\n❌ 异常: {e}")
        import traceback
        traceback.print_exc()
        return False, False

if __name__ == "__main__":
    success, has_message = test_ai_chat()

    print("\n" + "=" * 60)
    print("测试总结:")
    print("=" * 60)

    if success and has_message:
        print("✅ Bearer token可以直接使用，无需登录")
        print("   建议：监测程序可以直接使用Bearer token")
    elif success and not has_message:
        print("⚠️ 接口返回200但无有效消息")
        print("   建议：检查返回数据格式")
    else:
        print("❌ Bearer token无法直接使用")
        print("   建议：监测程序需要先登录获取AdminToken")

    print("=" * 60)
