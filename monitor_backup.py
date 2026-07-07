"""
monitor.py — 多网站健康检测

当前检测目标：
  1. ERP系统      https://erp.bjjcz.cn      四层检测
  2. 激光云平台   https://www.laser-cloud.cn  登录检测
  3. AI客服系统   https://erp.bjjcz.cn      AI对话检测

推送规则：
  - 企业微信：每次都发，正常绿色，慢响应橙色，异常红色
  - 邮件/Server酱：仅异常时发

异常定义：接口调用失败、超时、返回非成功状态码
慢响应定义：成功但响应时间超过 SLOW_MS（默认8000ms）
"""

import os
import sys
import time
import socket
import smtplib
from datetime import datetime, date
from email.mime.text import MIMEText
import requests

TIMEOUT        = int(os.environ.get("TIMEOUT", "8"))
SLOW_MS        = int(os.environ.get("SLOW_MS", "8000"))
AI_TIMEOUT     = int(os.environ.get("AI_TIMEOUT", "60"))  # AI响应超时时间（秒）
AI_SLOW_MS     = int(os.environ.get("AI_SLOW_MS", "30000"))  # AI慢响应阈值（毫秒）

ERP_USERNAME   = os.environ.get("ERP_USERNAME", "")
ERP_PASSWORD   = os.environ.get("ERP_PASSWORD", "")
LC_USERNAME    = os.environ.get("LC_USERNAME", "")
LC_PASSWORD    = os.environ.get("LC_PASSWORD", "")
AI_BEARER_TOKEN = os.environ.get("AI_BEARER_TOKEN", "app-Ew6QMH5ur2ysNT16uTy08lrp")

WECOM_WEBHOOK  = os.environ.get("WECOM_WEBHOOK", "")
SERVERCHAN_KEY = os.environ.get("SERVERCHAN_KEY", "")
NOTIFY_EMAIL   = os.environ.get("NOTIFY_EMAIL", "")
QQ_AUTH_CODE   = os.environ.get("QQ_AUTH_CODE", "")
EMAIL_SENDER   = os.environ.get("EMAIL_SENDER", "")


# ── 通用检测函数 ──────────────────────────────────────────────

def check_tcp(host, port):
    start = time.monotonic()
    try:
        sock = socket.create_connection((host, port), timeout=TIMEOUT)
        sock.close()
        ms = int((time.monotonic() - start) * 1000)
        return {"layer": "连通层", "ok": True, "ms": ms, "detail": f"TCP {host}:{port} 连通"}
    except socket.timeout:
        return {"layer": "连通层", "ok": False, "ms": -1, "detail": "TCP 连接超时"}
    except socket.gaierror:
        return {"layer": "连通层", "ok": False, "ms": -1, "detail": "DNS 解析失败"}
    except Exception as e:
        return {"layer": "连通层", "ok": False, "ms": -1, "detail": f"连接失败: {e}"}


def check_page(url):
    start = time.monotonic()
    try:
        resp = requests.get(url, timeout=TIMEOUT, allow_redirects=True)
        ms = int((time.monotonic() - start) * 1000)
        ok = resp.status_code == 200 and len(resp.text) > 100
        detail = f"HTTP {resp.status_code}" if ok else f"HTTP {resp.status_code}（内容异常）"
        return {"layer": "页面层", "ok": ok, "ms": ms, "detail": detail}
    except requests.exceptions.Timeout:
        return {"layer": "页面层", "ok": False, "ms": -1, "detail": "请求超时"}
    except Exception as e:
        return {"layer": "页面层", "ok": False, "ms": -1, "detail": str(e)}


def skip_layer(name, reason=""):
    return {"layer": name, "ok": True, "ms": -1, "detail": f"跳过{('（' + reason + '）') if reason else ''}"}


def skip_fail(name, reason=""):
    return {"layer": name, "ok": False, "ms": -1, "detail": f"跳过（{reason}）"}


# ── ERP 检测 ──────────────────────────────────────────────────

def check_erp():
    BASE = "https://erp.bjjcz.cn"
    layers = []

    r1 = check_tcp("erp.bjjcz.cn", 443)
    layers.append(r1)
    if not r1["ok"]:
        layers += [skip_fail("页面层", "连通失败"), skip_fail("登录层", "连通失败"), skip_fail("业务层", "连通失败")]
        return {"name": "ERP系统", "base_url": BASE, "layers": layers}

    layers.append(check_page(f"{BASE}/index.html"))

    # 登录
    start = time.monotonic()
    token = None
    try:
        resp = requests.post(
            f"{BASE}/login",
            json={"username": ERP_USERNAME, "password": ERP_PASSWORD},
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )
        ms = int((time.monotonic() - start) * 1000)
        body = resp.json()
        token = (body.get("data") or {}).get("adminToken")
        ok = body.get("code") == 0 and bool(token)
        detail = f"登录成功 HTTP {resp.status_code}" if ok else f"登录失败 code={body.get('code')} msg={body.get('msg')}"
        layers.append({"layer": "登录层", "ok": ok, "ms": ms, "detail": detail})
    except requests.exceptions.Timeout:
        layers.append({"layer": "登录层", "ok": False, "ms": -1, "detail": "登录超时"})
    except Exception as e:
        layers.append({"layer": "登录层", "ok": False, "ms": -1, "detail": str(e)})

    # 业务层
    if token:
        today = date.today().strftime("%Y-%m-%d")
        start = time.monotonic()
        try:
            resp = requests.get(
                f"{BASE}/examine/attendanceSign/getUserSignDetail/{today}",
                headers={"Admin-Token": token, "Content-Type": "application/json"},
                timeout=TIMEOUT,
            )
            ms = int((time.monotonic() - start) * 1000)
            body = resp.json()
            ok = body.get("code") == 0
            detail = f"考勤查询成功 HTTP {resp.status_code}" if ok else f"考勤查询失败 code={body.get('code')}"
            layers.append({"layer": "业务层", "ok": ok, "ms": ms, "detail": detail})
        except requests.exceptions.Timeout:
            layers.append({"layer": "业务层", "ok": False, "ms": -1, "detail": "请求超时"})
        except Exception as e:
            layers.append({"layer": "业务层", "ok": False, "ms": -1, "detail": str(e)})
        # 登出
        try:
            requests.post(f"{BASE}/loginOut", headers={"Admin-Token": token}, timeout=5)
        except Exception:
            pass
    else:
        layers.append(skip_fail("业务层", "登录失败无 token"))

    return {"name": "ERP系统", "base_url": BASE, "layers": layers}


# ── 激光云检测 ────────────────────────────────────────────────

def check_laser_cloud():
    BASE = "https://www.laser-cloud.cn"
    layers = []

    r1 = check_tcp("www.laser-cloud.cn", 443)
    layers.append(r1)
    if not r1["ok"]:
        layers += [skip_fail("页面层", "连通失败"), skip_fail("登录层", "连通失败")]
        return {"name": "激光云平台", "base_url": BASE, "layers": layers}

    layers.append(check_page(f"{BASE}/"))

    # 登录
    start = time.monotonic()
    try:
        resp = requests.post(
            f"{BASE}/public/login",
            json={
                "userName": LC_USERNAME,
                "password": LC_PASSWORD,
                "i18n": "zhCN",
                "lang": "zhCN",
            },
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )
        ms = int((time.monotonic() - start) * 1000)
        body = resp.json()
        token = (body.get("data") or {}).get("token")
        ok = body.get("code") == 0 and bool(token)
        detail = f"登录成功 HTTP {resp.status_code}" if ok else f"登录失败 code={body.get('code')} msg={body.get('msg')}"
        layers.append({"layer": "登录层", "ok": ok, "ms": ms, "detail": detail})
        # 暂无登出接口，token 自然过期
    except requests.exceptions.Timeout:
        layers.append({"layer": "登录层", "ok": False, "ms": -1, "detail": "登录超时"})
    except Exception as e:
        layers.append({"layer": "登录层", "ok": False, "ms": -1, "detail": str(e)})

    return {"name": "激光云平台", "base_url": BASE, "layers": layers}


# ── AI客服检测 ────────────────────────────────────────────────

def check_ai_service():
    BASE = "https://erp.bjjcz.cn"
    layers = []

    r1 = check_tcp("erp.bjjcz.cn", 443)
    layers.append(r1)
    if not r1["ok"]:
        layers.append(skip_fail("AI对话层", "连通失败"))
        return {"name": "AI客服系统", "base_url": BASE, "layers": layers}

    # 策略：优先使用固定Bearer token，失败则尝试登录后使用AdminToken
    admin_token = None
    use_bearer = bool(AI_BEARER_TOKEN)

    # 如果配置了固定Bearer token，先尝试直接调用
    if use_bearer:
        start = time.monotonic()
        try:
            headers = {
                "Authorization": f"Bearer {AI_BEARER_TOKEN}",
                "Content-Type": "application/json"
            }
            payload = {
                "inputs": {},
                "query": "测试连接",
                "response_mode": "streaming",
                "user": "monitor-bot"
            }

            resp = requests.post(
                f"{BASE}/dify-api/v1/chat-messages",
                json=payload,
                headers=headers,
                timeout=TIMEOUT,
                stream=True
            )

            ms = int((time.monotonic() - start) * 1000)

            # 如果Bearer token认证失败（401/403），尝试登录方案
            if resp.status_code in [401, 403]:
                use_bearer = False
            elif resp.status_code != 200:
                layers.append({
                    "layer": "AI对话层",
                    "ok": False,
                    "ms": ms,
                    "detail": f"HTTP {resp.status_code} 接口异常"
                })
                return {"name": "AI客服系统", "base_url": BASE, "layers": layers}
            else:
                # 成功，验证流式响应 - 检查整个workflow是否完成
                has_message = False
                has_workflow_finished = False
                line_count = 0
                message_contents = []

                print("\n  [AI流式响应内容]:")

                for line in resp.iter_lines():
                    if line:
                        line_count += 1
                        decoded = line.decode('utf-8')

                        # 检查是否有消息内容
                        if 'event":"message"' in decoded or '"event": "message"' in decoded:
                            has_message = True
                            # 完整打印message事件（包含AI回复内容）
                            print(f"    [{line_count}] ✓ message事件: {decoded}")
                            message_contents.append(decoded)
                        else:
                            # 其他事件简短显示
                            preview = decoded[:100] + "..." if len(decoded) > 100 else decoded
                            print(f"    [{line_count}] {preview}")

                        # 检查workflow是否完成
                        if 'event":"workflow_finished"' in decoded or '"event": "workflow_finished"' in decoded:
                            has_workflow_finished = True
                            print(f"    ✓ workflow_finished 事件已接收")
                            break

                        # 最多读取50行，确保能读到workflow_finished
                        if line_count >= 50:
                            print(f"    ! 已读取50行，停止读取")
                            break

                print(f"  [总计读取 {line_count} 行，包含 {len(message_contents)} 条消息]")

                # 判断成功标准：有消息内容 且 workflow完成
                if has_workflow_finished and has_message:
                    detail = f"AI链路完整（Bearer）workflow完成 HTTP {resp.status_code}"
                    ok = True
                elif has_message and not has_workflow_finished:
                    detail = f"AI有响应但workflow未完成（读取{line_count}行）"
                    ok = False
                else:
                    detail = f"AI未正常响应（无消息事件）"
                    ok = False

                layers.append({"layer": "AI对话层", "ok": ok, "ms": ms, "detail": detail})
                return {"name": "AI客服系统", "base_url": BASE, "layers": layers}

        except requests.exceptions.Timeout:
            layers.append({"layer": "AI对话层", "ok": False, "ms": -1, "detail": "AI请求超时"})
            return {"name": "AI客服系统", "base_url": BASE, "layers": layers}
        except Exception as e:
            # Bearer方式失败，尝试登录方案
            use_bearer = False

    # 如果Bearer token不可用或失败，使用登录方案
    if not use_bearer:
        # 登录获取AdminToken（复用ERP登录逻辑）
        try:
            resp = requests.post(
                f"{BASE}/login",
                json={"username": ERP_USERNAME, "password": ERP_PASSWORD},
                headers={"Content-Type": "application/json"},
                timeout=TIMEOUT,
            )
            body = resp.json()
            admin_token = (body.get("data") or {}).get("adminToken")
            if not admin_token:
                layers.append({
                    "layer": "AI对话层",
                    "ok": False,
                    "ms": -1,
                    "detail": f"登录失败（需要AdminToken）code={body.get('code')}"
                })
                return {"name": "AI客服系统", "base_url": BASE, "layers": layers}
        except Exception as e:
            layers.append({
                "layer": "AI对话层",
                "ok": False,
                "ms": -1,
                "detail": f"登录失败: {str(e)}"
            })
            return {"name": "A