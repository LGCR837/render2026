import os
import requests
from flask import Flask, request, Response, abort
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

app = Flask(__name__)

# 首页
@app.route('/')
def index():
    return 'Hello World\nHello LGCR837'

# 代理路由
@app.route('/proxy/<path:url>')
def proxy(url):
    target_url = url

    try:
        resp = requests.get(target_url, stream=True, timeout=10)
    except Exception as e:
        abort(500, description=f"Failed to fetch URL: {e}")

    content_type = resp.headers.get('Content-Type', '')
    encoding = resp.encoding or 'utf-8'

    if 'text/html' in content_type:
        html = resp.text
        soup = BeautifulSoup(html, 'html.parser')

        # 处理 href 属性
        for tag in soup.find_all(href=True):
            original = tag['href']
            new_url = rewrite_url(original, target_url)
            if new_url:
                tag['href'] = new_url

        # 处理 src 属性
        for tag in soup.find_all(src=True):
            original = tag['src']
            new_url = rewrite_url(original, target_url)
            if new_url:
                tag['src'] = new_url

        # 处理 form 的 action 属性
        for tag in soup.find_all(action=True):
            original = tag['action']
            new_url = rewrite_url(original, target_url)
            if new_url:
                tag['action'] = new_url

        modified_html = str(soup)
        return Response(modified_html, status=resp.status_code, content_type='text/html; charset=utf-8')
    else:
        headers = {}
        if 'Content-Type' in resp.headers:
            headers['Content-Type'] = resp.headers['Content-Type']
        return Response(resp.raw, status=resp.status_code, headers=headers)

def rewrite_url(original, base_url):
    if not original or original.startswith('#') or original.startswith('javascript:') or original.startswith('mailto:'):
        return None

    absolute = urljoin(base_url, original)
    parsed = urlparse(absolute)
    if parsed.scheme not in ('http', 'https'):
        return None

    return f'/proxy/{absolute}'

if __name__ == '__main__':
    # 读取环境变量 PORT（Render 会自动设置），默认为 5000 用于本地调试
    port = int(os.environ.get('PORT', 5000))
    # 必须监听 0.0.0.0 才能接受外部请求
    app.run(host='0.0.0.0', port=port, debug=True)  # 生产环境可关闭 debug