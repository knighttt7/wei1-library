import json
from urllib import error, request

from django.conf import settings


class DeepSeekServiceError(Exception):
    pass


def _chat_completion(messages, *, response_format="text", temperature=0.7, max_tokens=1200):
    api_key = settings.DEEPSEEK_API_KEY
    if not api_key:
        raise DeepSeekServiceError("尚未配置 DEEPSEEK_API_KEY，暂时无法使用 AI 功能。")

    payload = {
        "model": settings.DEEPSEEK_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    if response_format == "json_object":
        payload["response_format"] = {"type": "json_object"}

    base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
    req = request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=60) as response:
            body = response.read().decode("utf-8")
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise DeepSeekServiceError(f"DeepSeek 请求失败：HTTP {exc.code}。{detail}") from exc
    except error.URLError as exc:
        raise DeepSeekServiceError(f"无法连接 DeepSeek 服务：{exc.reason}") from exc

    data = json.loads(body)
    choices = data.get("choices") or []
    if not choices:
        raise DeepSeekServiceError("DeepSeek 没有返回可用结果。")
    return choices[0]["message"]["content"]


def recommend_books(user_prompt, books):
    catalog = [
        {
            "title": book.title,
            "author": book.author,
            "category": book.category.name if book.category_id else "未分类",
            "available": book.available_quantity,
            "summary": book.ai_summary or book.description,
            "tags": book.ai_tags,
        }
        for book in books
    ]
    messages = [
        {
            "role": "system",
            "content": (
                "你是图书馆的智能荐书助手。请根据馆藏列表给出贴合需求的推荐。"
                "返回纯文本，先给一句总结，再列出 3 到 5 本书，每本包含书名和简短理由。"
            ),
        },
        {
            "role": "user",
            "content": f"用户需求：{user_prompt}\n\n馆藏列表：{json.dumps(catalog, ensure_ascii=False)}",
        },
    ]
    return _chat_completion(messages, response_format="text", temperature=0.6, max_tokens=900)


def generate_book_metadata(*, title, author, category_name="", description=""):
    messages = [
        {
            "role": "system",
            "content": (
                "你是图书馆编目助手。请输出 JSON，字段必须只有 summary、tags、pitch。"
                "summary 是 90 到 140 字中文推荐简介；tags 是 4 到 6 个中文标签数组；"
                "pitch 是一句适合首页展示的推荐短句。"
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {
                    "title": title,
                    "author": author,
                    "category": category_name,
                    "description": description,
                },
                ensure_ascii=False,
            ),
        },
    ]
    content = _chat_completion(messages, response_format="json_object", temperature=0.7, max_tokens=700)
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise DeepSeekServiceError("AI 返回内容不是有效 JSON，请稍后重试。") from exc
