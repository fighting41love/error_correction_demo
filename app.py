"""中文错别字纠正 Demo - Flask 后端"""

import os
import json
import uuid
import re

from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB

ALLOWED_EXTENSIONS = {"txt", "docx", "pdf"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# 文件内容提取
# ---------------------------------------------------------------------------

def extract_text_from_txt(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def extract_text_from_docx(filepath):
    from docx import Document

    doc = Document(filepath)
    return "\n".join(p.text for p in doc.paragraphs)


def extract_text_from_pdf(filepath):
    from PyPDF2 import PdfReader

    reader = PdfReader(filepath)
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n".join(pages)


EXTRACTORS = {
    "txt": extract_text_from_txt,
    "docx": extract_text_from_docx,
    "pdf": extract_text_from_pdf,
}


# ---------------------------------------------------------------------------
# Mock 错别字识别引擎（后续替换为真实大模型 API）
# ---------------------------------------------------------------------------

# 常见中文错别字映射表，用于 mock 演示
TYPO_DATABASE = {
    "的地得": [
        {"wrong": "我高兴的跳起来", "correct": "我高兴地跳起来", "type": "的地得误用",
         "explanation": '「地」用于修饰动词，「的」用于修饰名词'},
        {"wrong": "她安静的看书", "correct": "她安静地看书", "type": "的地得误用",
         "explanation": '「地」用于修饰动词'},
        {"wrong": "跑的很快", "correct": "跑得很快", "type": "的地得误用",
         "explanation": '「得」用于补语前'},
    ],
    "同音字": [
        {"wrong": "一如继往", "correct": "一如既往", "type": "同音字混淆",
         "explanation": '「既」表示已经，「继」表示继续'},
        {"wrong": "再接再励", "correct": "再接再厉", "type": "同音字混淆",
         "explanation": '「厉」表示磨砺，「励」表示鼓励'},
        {"wrong": "破釜沉州", "correct": "破釜沉舟", "type": "同音字混淆",
         "explanation": '「舟」指船，不是地名'},
        {"wrong": "走头无路", "correct": "走投无路", "type": "同音字混淆",
         "explanation": '「投」表示投奔'},
        {"wrong": "默默无蚊", "correct": "默默无闻", "type": "同音字混淆",
         "explanation": '「闻」表示听闻'},
        {"wrong": "迫不急待", "correct": "迫不及待", "type": "同音字混淆",
         "explanation": '「及」表示来得及'},
        {"wrong": "按步就班", "correct": "按部就班", "type": "同音字混淆",
         "explanation": '「部」指部署安排'},
        {"wrong": "谈笑风声", "correct": "谈笑风生", "type": "同音字混淆",
         "explanation": '「生」指产生'},
        {"wrong": "世外桃园", "correct": "世外桃源", "type": "同音字混淆",
         "explanation": '「源」指源头、源流'},
        {"wrong": "食不裹腹", "correct": "食不果腹", "type": "同音字混淆",
         "explanation": '「果」表示充实、饱'},
        {"wrong": "甘败下风", "correct": "甘拜下风", "type": "同音字混淆",
         "explanation": '「拜」表示拜服'},
        {"wrong": "人才倍出", "correct": "人才辈出", "type": "同音字混淆",
         "explanation": '「辈」表示一批一批'},
    ],
    "形近字": [
        {"wrong": "已经截止", "correct": "已经截止", "type": "正确", "explanation": ""},
        {"wrong": "珊栏", "correct": "栅栏", "type": "形近字混淆",
         "explanation": '「栅」与「珊」字形相近但含义不同'},
        {"wrong": "辩论", "correct": "辩论", "type": "正确", "explanation": ""},
        {"wrong": "针贬时弊", "correct": "针砭时弊", "type": "形近字混淆",
         "explanation": '「砭」是古代治病用的石针'},
    ],
    "语法": [
        {"wrong": "我和他互相厮打对方", "correct": "我和他互相厮打", "type": "语义重复",
         "explanation": '「互相」已包含双方，不需再加「对方」'},
        {"wrong": "大约有五十人左右", "correct": "大约有五十人", "type": "语义重复",
         "explanation": '「大约」和「左右」重复表达'},
    ],
}


def mock_typo_check(text):
    """Mock 错别字检测：在文本中查找预定义的错别字模式"""
    results = []
    for _category, entries in TYPO_DATABASE.items():
        for entry in entries:
            if entry["type"] == "正确":
                continue
            wrong = entry["wrong"]
            # 在文本中搜索错误文本
            start = 0
            while True:
                idx = text.find(wrong, start)
                if idx == -1:
                    break
                results.append({
                    "offset": idx,
                    "length": len(wrong),
                    "original": wrong,
                    "suggestion": entry["correct"],
                    "type": entry["type"],
                    "explanation": entry["explanation"],
                })
                start = idx + len(wrong)

    # 按位置排序
    results.sort(key=lambda x: x["offset"])
    return results


def call_llm_for_correction(text):
    """
    调用大模型进行错别字识别。

    当前为 Mock 模式。替换为真实 API 时，修改此函数即可。
    预期的返回格式:
    [
        {
            "offset": int,       # 错误文本在原文中的起始位置
            "length": int,       # 错误文本长度
            "original": str,     # 原始错误文本
            "suggestion": str,   # 修改建议
            "type": str,         # 错误类型
            "explanation": str,  # 说明
        },
        ...
    ]
    """
    # ---- Mock 模式 ----
    return mock_typo_check(text)

    # ---- 真实 API 模式（示例） ----
    # import requests
    #
    # API_URL = os.environ.get("LLM_API_URL", "https://api.example.com/v1/chat/completions")
    # API_KEY = os.environ.get("LLM_API_KEY", "")
    #
    # prompt = f"""请检查以下中文文本中的错别字、用词不当和语法错误。
    # 对于每一个错误，请返回 JSON 数组，每个元素包含:
    # - original: 原始错误文本
    # - suggestion: 修改建议
    # - type: 错误类型（同音字混淆/形近字混淆/的地得误用/语义重复/其他）
    # - explanation: 简短说明
    #
    # 文本内容:
    # {text}
    #
    # 请仅返回 JSON 数组，不要包含其他内容。"""
    #
    # resp = requests.post(
    #     API_URL,
    #     headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
    #     json={
    #         "model": "your-model-name",
    #         "messages": [{"role": "user", "content": prompt}],
    #         "temperature": 0.1,
    #     },
    #     timeout=60,
    # )
    # resp.raise_for_status()
    # content = resp.json()["choices"][0]["message"]["content"]
    # # 解析 LLM 返回的 JSON
    # match = re.search(r'\[.*\]', content, re.DOTALL)
    # if match:
    #     items = json.loads(match.group())
    #     # 补充 offset/length 信息
    #     for item in items:
    #         idx = text.find(item["original"])
    #         item["offset"] = idx if idx != -1 else -1
    #         item["length"] = len(item["original"])
    #     return [item for item in items if item["offset"] != -1]
    # return []


# ---------------------------------------------------------------------------
# API 路由
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "未选择文件"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "未选择文件"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"不支持的文件格式，请上传 {', '.join(ALLOWED_EXTENSIONS)} 文件"}), 400

    # 保存文件
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    file.save(filepath)

    # 提取文本
    try:
        extractor = EXTRACTORS.get(ext)
        if not extractor:
            return jsonify({"error": "不支持的文件格式"}), 400
        text = extractor(filepath)
    except Exception as e:
        return jsonify({"error": f"文件解析失败: {str(e)}"}), 500
    finally:
        # 清理上传文件
        if os.path.exists(filepath):
            os.remove(filepath)

    if not text.strip():
        return jsonify({"error": "文件内容为空"}), 400

    return jsonify({"text": text, "filename": file.filename})


@app.route("/api/check", methods=["POST"])
def check_text():
    data = request.get_json()
    if not data or "text" not in data:
        return jsonify({"error": "缺少文本内容"}), 400

    text = data["text"]
    if not text.strip():
        return jsonify({"error": "文本内容为空"}), 400

    try:
        corrections = call_llm_for_correction(text)
    except Exception as e:
        return jsonify({"error": f"错别字检测失败: {str(e)}"}), 500

    return jsonify({
        "corrections": corrections,
        "total": len(corrections),
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
