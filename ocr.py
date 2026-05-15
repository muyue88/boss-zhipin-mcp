"""OCR via MiniMax Vision API — extract text from resume screenshots."""

import base64
import httpx

from config import MINIMAX_API_KEY, MINIMAX_GROUP_ID

_client = httpx.AsyncClient(timeout=60.0) if MINIMAX_API_KEY else None


async def ocr_image(image_bytes: bytes) -> str:
    """Extract text from an image using MiniMax Vision.

    Args:
        image_bytes: PNG image bytes

    Returns:
        Extracted text content
    """
    if not _client or not MINIMAX_API_KEY:
        return "[OCR 不可用：未设置 MINIMAX_API_KEY]"

    b64 = base64.b64encode(image_bytes).decode("utf-8")

    prompt = """请提取这张简历截图中的所有文字内容，保持原始结构和层级。直接输出文字，不要添加任何解释。"""

    try:
        response = await _client.post(
            "https://api.minimax.chat/v1/text/chatcompletion_v2",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {MINIMAX_API_KEY}",
                "x-api-key": MINIMAX_API_KEY,
            },
            json={
                "model": "abab6.5s-chat",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{b64}"
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                "max_tokens": 4096,
                "temperature": 0.3,
                "group_id": MINIMAX_GROUP_ID,
            },
        )

        if response.status_code == 200:
            result = response.json()
            choices = result.get("choices", [])
            if choices and len(choices) > 0:
                message = choices[0].get("message", {})
                content = message.get("content", [])
                if content and len(content) > 0:
                    if isinstance(content[0], dict):
                        return content[0].get("text", "[OCR 解析失败]")
                    return str(content[0])
            return "[OCR 未返回内容]"

        return f"[OCR 请求失败: {response.status_code}] - {response.text}"

    except Exception as e:
        return f"[OCR 异常: {str(e)}]"
