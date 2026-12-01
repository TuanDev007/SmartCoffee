"""
Kết nối LLM cho trợ lý Moki: gọi Ollama (qwen3:8b) qua HTTP, nhận câu trả lời dần dần (streaming).

Mọi chỗ khác chỉ gọi hàm `chat_dan_dan`. Sau này đổi sang LLM cloud thì chỉ sửa file này.
Dùng urllib có sẵn của Python nên không cần cài thêm thư viện.
"""

import json
import os
import urllib.error
import urllib.request

MODEL = os.environ.get("MOKI_MODEL", "qwen3:8b")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
GIAY_CHO_TOI_DA = 180  # laptop chạy model 8B có thể chậm


class LoiLLM(Exception):
    """Không gọi được model; thông điệp hiện thẳng cho chủ quán."""


def chat_dan_dan(messages: list, tools: list | None):
    """Gửi hội thoại cho model, trả về dần từng mẩu "message" ngay khi model sinh ra.

    Mỗi mẩu là dict có thể chứa:
      - "content": một đoạn chữ
      - "tool_calls": [{"function": {"name": ..., "arguments": {...}}}] khi model muốn gọi tool
    tools=None: không gửi danh sách tool, buộc model trả lời bằng chữ.
    Đây là generator (dùng yield): nơi gọi lặp qua nó để nhận từng mẩu.
    """
    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": True,
        "think": False,  # tắt chế độ "suy nghĩ" của qwen3 để trả lời ngay
        "options": {"temperature": 0.2},  # thấp -> ổn định, ít bịa
    }
    if tools:
        payload["tools"] = tools

    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=GIAY_CHO_TOI_DA) as resp:
            # Mỗi dòng là một JSON, vd {"message": {"content": "Dạ"}, "done": false}
            for dong in resp:
                if not dong.strip():
                    continue
                data = json.loads(dong)
                if data.get("error"):
                    raise LoiLLM(f"Ollama báo lỗi: {data['error']}")
                yield data.get("message", {})
                if data.get("done"):
                    break
    except urllib.error.HTTPError as loi:
        raise LoiLLM(f"Ollama báo lỗi {loi.code}. Kiểm tra model '{MODEL}' đã tải chưa (ollama list).")
    except urllib.error.URLError:
        raise LoiLLM("Không kết nối được Ollama. Hãy mở ứng dụng Ollama rồi thử lại.")
    except TimeoutError:
        raise LoiLLM("Model trả lời quá lâu, anh/chị thử hỏi lại nhé.")
