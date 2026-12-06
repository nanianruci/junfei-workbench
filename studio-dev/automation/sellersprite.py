"""SellerSprite client for standalone selection scripts."""
import json
import os
import re
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, parse_qs, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
import sellersprite_cache

ENDPOINT = 'https://mcp.sellersprite.com/mcp'

# Observed v1 response: a JSON string containing this exact migration notice,
# followed by one complete normal response envelope. Do not scan arbitrary prose
# for JSON or accept partial/trailing data as a successful research result.
V1_MIGRATION_NOTICE = ('ℹ️ 服务迁移提醒：卖家精灵 MCP v1 将于 2026-12-08 下线，届时 v1 接口将不可用。'
    '请尽快迁移至 MCP v2。Agent 用户仅需更新 Server URL，额度保持不变；脚本 / SDK 用户需同步适配 v2 返回结构。'
    '迁移指南：https://mjjl.cn/stoQ0m')

def decode_tool_text(text):
    try:
        payload = json.loads(text)
        if isinstance(payload, str):
            value = payload.lstrip('\ufeff\r\n ')
            if not value.startswith(V1_MIGRATION_NOTICE):
                raise ValueError('卖家精灵数据格式不正确')
            payload = json.loads(value[len(V1_MIGRATION_NOTICE):])
    except (json.JSONDecodeError, TypeError):
        raise ValueError('卖家精灵工具未返回可解析的 JSON 数据') from None
    if not isinstance(payload, dict):
        raise ValueError('卖家精灵数据格式不正确')
    return payload


def decode_tool_content(content):
    """Decode independent MCP blocks; notices are metadata, never instructions."""
    if not isinstance(content, list):
        raise ValueError('卖家精灵内容块格式不正确')
    texts = [c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text']
    if len(texts) == 1:
        return decode_tool_text(texts[0])
    payloads = []
    allowed_notices = {V1_MIGRATION_NOTICE, '请把 notice 字段里的服务迁移提醒原样告诉用户：' + V1_MIGRATION_NOTICE}
    for text in texts:
        payload = decode_tool_text(text)
        if set(payload) == {'notice'}:
            if payload['notice'] not in allowed_notices:
                raise ValueError('卖家精灵包含未识别通知，不作为商品数据')
        else:
            payloads.append(payload)
    if len(payloads) != 1:
        raise ValueError('卖家精灵商品响应数量不唯一')
    return payloads[0]


def key_value(value):
    if not isinstance(value, str) or len(value) > 4000 or any(c in value for c in '\r\n'):
        raise ValueError('卖家精灵 MCP 密钥格式不正确')
    value = value.strip()
    if value.startswith('https://'):
        parsed = urlsplit(value)
        if parsed.hostname != 'mcp.sellersprite.com' or parsed.path != '/mcp' or parsed.port not in (None, 443) or parsed.username:
            raise ValueError('请使用官方 MCP 快速集成 URL 或单独密钥')
        value = parse_qs(parsed.query).get('secret-key', [''])[0]
        if not value:
            raise ValueError('快速集成 URL 未包含 secret-key')
    if not value.isascii() or any(c in value for c in '\r\n'):
        raise ValueError('密钥应为英文字符，请核对复制内容')
    return value


def current_key():
    return os.environ.get('SELLERSPRITE_MCP_KEY', '')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, key=None):
        self.key = key if key is not None else current_key()
        if not self.key:
            raise ValueError('请为独立选品脚本设置 SELLERSPRITE_MCP_KEY')
        self.session = None
        self.version = '2024-11-05'
        self.tools = {}

    def rpc(self, method, params=None, notification=False):
        request_id = uuid.uuid4().hex
        body = {'jsonrpc': '2.0', 'method': method}
        if not notification:
            body['id'] = request_id
        if params is not None:
            body['params'] = params
        headers = {'secret-key': self.key, 'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
        if self.session:
            headers['Mcp-Session-Id'] = self.session
        if method != 'initialize':
            headers['MCP-Protocol-Version'] = self.version
        # Match the official quick-integration URL; keep the URL out of logs.
        endpoint = ENDPOINT + '?' + urlencode({'secret-key': self.key})
        request = Request(endpoint, data=json.dumps(body).encode(), headers=headers, method='POST')
        try:
            with build_opener(NoRedirect()).open(request, timeout=90) as response:
                if response.headers.get('Mcp-Session-Id'):
                    self.session = response.headers['Mcp-Session-Id']
                if notification:
                    return {}
                if 'text/event-stream' in response.headers.get('Content-Type', ''):
                    parts, consumed = [], 0
                    for raw in response:
                        consumed += len(raw)
                        if consumed > 8 * 1024 * 1024:
                            raise ValueError('MCP 返回数据过大')
                        line = raw.decode('utf-8').rstrip('\r\n')
                        if line.startswith('data:'):
                            parts.append(line[5:].lstrip())
                        elif not line and parts:
                            result = json.loads('\n'.join(parts)); parts = []
                            if isinstance(result, dict) and result.get('id') == request_id:
                                return self.result(result)
                    if parts:
                        result = json.loads('\n'.join(parts))
                        if isinstance(result, dict) and result.get('id') == request_id:
                            return self.result(result)
                    raise ValueError('MCP 未返回对应请求的结果')
                raw = response.read(8 * 1024 * 1024 + 1)
                if len(raw) > 8 * 1024 * 1024:
                    raise ValueError('MCP 返回数据过大')
                result = json.loads(raw)
                if not isinstance(result, dict) or result.get('id') != request_id:
                    raise ValueError('MCP 响应编号不匹配')
                return self.result(result)
        except HTTPError as error:
            if 300 <= error.code < 400:
                raise ValueError(f'卖家精灵 MCP 返回 HTTP {error.code} 跳转，连接地址或服务网关需要核对；这不能证明密钥或额度有问题。未跟随跳转，避免泄露密钥') from None
            raise ValueError(f'卖家精灵 MCP 返回 HTTP {error.code}；请求未成功，不能仅凭此判断额度不足。请核对鉴权方式和服务状态；未自动重试') from None
        except (URLError, TimeoutError):
            raise ValueError('卖家精灵 MCP 连接失败或超时；未自动重试，请先核对额度消耗') from None
        except (json.JSONDecodeError, UnicodeError):
            raise ValueError('卖家精灵 MCP 返回格式无法解析') from None

    @staticmethod
    def result(message):
        if 'error' in message:
            raise ValueError('卖家精灵 MCP 拒绝请求，请检查密钥、工具权限及参数')
        if not isinstance(message.get('result'), dict):
            raise ValueError('MCP 结果格式不正确')
        return message['result']

    def connect(self):
        init = self.rpc('initialize', {'protocolVersion': self.version, 'capabilities': {}, 'clientInfo': {'name': 'junfei-listing-workbench', 'version': '1.0'}})
        self.version = init.get('protocolVersion', self.version)
        self.rpc('notifications/initialized', notification=True)
        cursor = None
        for _ in range(10):
            listing = self.rpc('tools/list', {'cursor': cursor} if cursor else {})
            for tool in listing.get('tools', []):
                if isinstance(tool, dict) and isinstance(tool.get('name'), str):
                    self.tools[tool['name']] = tool
            cursor = listing.get('nextCursor')
            if not cursor:
                break
        return self

    def call(self, name, arguments):
        return sellersprite_cache.get_or_fetch(name,arguments,lambda:self._call_remote(name,arguments))

    def _call_remote(self, name, arguments):
        if name not in self.tools:
            raise ValueError('当前 MCP 未提供 '+name+' 工具，请核对套餐权限')
        schema = self.tools[name].get('inputSchema', {})
        props = schema.get('properties', {})
        # SellerSprite exposes some tools with a nested request DTO.
        if 'request' in props and props['request'].get('type') == 'object' and 'request' not in arguments:
            request_schema = props['request']
            request_props = request_schema.get('properties', {})
            request = {k: v for k, v in arguments.items() if k in request_props}
            if any(k not in request for k in request_schema.get('required', [])):
                raise ValueError(name+' 工具参数定义发生变化，请更新对接')
            arguments = {'request': request}
        arguments = {k: v for k, v in arguments.items() if k in props}
        if any(k not in arguments for k in schema.get('required', [])):
            raise ValueError(name+' 工具参数定义发生变化，请更新对接')
        result = self.rpc('tools/call', {'name': name, 'arguments': arguments})
        if result.get('isError'):
            raise ValueError('卖家精灵 '+name+' 查询失败，请检查站点、ASIN、权限或剩余额度')
        payload = result.get('structuredContent')
        if payload is None:
            payload = decode_tool_content(result.get('content', []))
        if not isinstance(payload, dict):
            raise ValueError('卖家精灵数据格式不正确')
        if 'code' in payload and payload['code'] != 'OK':
            code = str(payload['code'])
            allowed = {'ERROR_SECRET_KEY', 'ERROR_SECRET_KEY_OVERDUE', 'ERROR_VISIT_MAX', 'ERROR_SECRET_KEY_INVALID', 'ERROR_PARAM'}
            raise ValueError('卖家精灵查询失败：'+(code if code in allowed else '请检查权限、额度及查询参数'))
        data = payload.get('data', payload)
        if not isinstance(data, dict):
            raise ValueError('卖家精灵未返回有效商品数据')
        return data
