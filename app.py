import os
import time
import random
import itertools
from flask import Flask, render_template_string, request

# -----------------------------------------------------------------------------
# إعدادات المسارات والثوابت (نفس الكود الأصلي)
# -----------------------------------------------------------------------------
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CHUNK_LEN = 5
WAIT_SECONDS = 30 * 60  # نصف ساعة كاملة (1800 ثانية)

POSSIBLE_DIRS = [
    "/storage/emulated/0/الاعداد الاولية/combinations_project/letters_chunks",
    os.path.join("الاعداد الاولية", "combinations_project", "letters_chunks"),
    os.path.join("combinations_project", "letters_chunks"),
    "combinations_project",
    "letters_chunks",
    ".",
]

# -----------------------------------------------------------------------------
# دوال مساعدة للبحث عن الملفات (مطابقة للكود الأصلي)
# -----------------------------------------------------------------------------
def find_letter_file(ch: str) -> str:
    for base in POSSIBLE_DIRS:
        candidate = os.path.join(base, f"{ch}.txt")
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError(f"لم يتم العثور على الملف {ch}.txt في المسارات المعتادة.")

def find_letters_folder() -> str:
    for base in POSSIBLE_DIRS:
        if os.path.exists(os.path.join(base, "A.txt")):
            return base
    raise FileNotFoundError("لم يتم العثور على مجلد ملفات الحروف (A.txt ... Z.txt).")

# -----------------------------------------------------------------------------
# منطق التشفير (من n.py)
# -----------------------------------------------------------------------------
def pick_random_combo_stream(file_path: str) -> str:
    total = 0
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            for token in line.split():
                if token.strip("()\n\r\t "):
                    total += 1

    if total == 0:
        raise ValueError(f"الملف فارغ: {file_path}")

    target_idx = random.randrange(total)

    with open(file_path, "r", encoding="utf-8") as f:
        stream = (
            token.strip("()\n\r\t ")
            for line in f
            for token in line.split()
            if token.strip("()\n\r\t ")
        )
        return next(itertools.islice(stream, target_idx, target_idx + 1))

def encrypt_text(text: str, letters_dir: str) -> str:
    result = []
    for ch in text:
        if ch == " ":
            result.append("#")
            continue

        ch_upper = ch.upper()
        if not ("A" <= ch_upper <= "Z"):
            raise ValueError(f"الحرف '{ch}' غير مدعوم (يُسمح بالحروف A-Z والمسافات فقط).")

        path = os.path.join(letters_dir, f"{ch_upper}.txt")
        combo = pick_random_combo_stream(path)
        result.append(combo)

    return "".join(result)

# -----------------------------------------------------------------------------
# منطق فك التشفير (من m.py)
# -----------------------------------------------------------------------------
def find_letter_for_chunk(chunk: str, letters_dir: str) -> str:
    target_with_parens = f"({chunk})"

    for ch in LETTERS:
        file_path = os.path.join(letters_dir, f"{ch}.txt")
        if not os.path.exists(file_path):
            continue

        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                if target_with_parens in line or chunk in line:
                    tokens = (t.strip("()\n\r\t ") for t in line.split())
                    if chunk in tokens:
                        return ch

    raise ValueError(f"لم يتم العثور على التشفير '{chunk}' في أي ملف من ملفات الحروف!")

def decrypt_text(cipher_text: str, letters_dir: str) -> str:
    clean_cipher = cipher_text.strip("\r\n").upper()

    if not clean_cipher:
        raise ValueError("النص المشفر فارغ!")

    decrypted_chars = []
    i = 0
    n = len(clean_cipher)

    while i < n:
        if clean_cipher[i] == "#":
            decrypted_chars.append(" ")
            i += 1
            continue

        chunk = clean_cipher[i : i + CHUNK_LEN]
        if len(chunk) < CHUNK_LEN or "#" in chunk:
            raise ValueError(f"مقطع غير مكتمل أو غير صالح عند الموضع {i}: '{chunk}'")

        matched_letter = find_letter_for_chunk(chunk, letters_dir)
        decrypted_chars.append(matched_letter)
        i += CHUNK_LEN

    return "".join(decrypted_chars)

# -----------------------------------------------------------------------------
# تطبيق Flask
# -----------------------------------------------------------------------------
app = Flask(__name__)

# قالب HTML مدمج داخل الكود
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>نظام التشفير وفك التشفير</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f4f4f9;
            margin: 0;
            padding: 20px;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            width: 100%;
            max-width: 600px;
        }
        h1 {
            text-align: center;
            color: #333;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: bold;
            color: #555;
        }
        textarea {
            width: 100%;
            height: 100px;
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 5px;
            font-size: 16px;
            resize: vertical;
            box-sizing: border-box;
        }
        .btn-group {
            display: flex;
            gap: 10px;
            margin-top: 15px;
        }
        button {
            flex: 1;
            padding: 12px;
            font-size: 16px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.3s;
        }
        .btn-encrypt {
            background-color: #28a745;
            color: white;
        }
        .btn-encrypt:hover {
            background-color: #218838;
        }
        .btn-decrypt {
            background-color: #007bff;
            color: white;
        }
        .btn-decrypt:hover {
            background-color: #0056b3;
        }
        .result-box {
            margin-top: 20px;
            padding: 15px;
            background-color: #e9ecef;
            border-radius: 5px;
            word-break: break-all;
            min-height: 50px;
        }
        .result-label {
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
            display: block;
        }
        .error {
            color: #dc3545;
            margin-top: 10px;
            font-weight: bold;
        }
        .loading {
            color: #6c757d;
            font-style: italic;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>نظام التشفير الآمن</h1>
        
        <form method="POST" action="/">
            <label for="text">أدخل النص:</label>
            <textarea id="text" name="text" placeholder="اكتب النص هنا...">{{ input_text }}</textarea>
            
            <div class="btn-group">
                <button type="submit" name="action" value="encrypt" class="btn-encrypt">تشفير 🔒</button>
                <button type="submit" name="action" value="decrypt" class="btn-decrypt">فك التشفير 🔓</button>
            </div>
        </form>

        {% if error %}
            <div class="error">{{ error }}</div>
        {% endif %}

        {% if result is defined %}
            <div class="result-box">
                <span class="result-label">النتيجة:</span>
                <span id="result-text">{{ result }}</span>
            </div>
        {% endif %}
    </div>

    <script>
        // نسخ النتيجة تلقائياً عند النقر عليها (اختياري لتحسين التجربة)
        document.getElementById('result-text').addEventListener('click', function() {
            const range = document.createRange();
            range.selectNodeContents(this);
            const selection = window.getSelection();
            selection.removeAllRanges();
            selection.addRange(range);
            document.execCommand('copy');
            alert('تم نسخ النتيجة!');
        });
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    input_text = ""
    result = None
    error = None

    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        action = request.form.get('action')
        
        if not text:
            error = "الرجاء إدخال نص للتشفير أو فك التشفير."
            return render_template_string(HTML_TEMPLATE, input_text=text, result=result, error=error)

        try:
            letters_dir = find_letters_folder()
            
            if action == 'encrypt':
                # تشفير النص
                encrypted = encrypt_text(text, letters_dir)
                result = encrypted
                input_text = text # نحتفظ بالنص المدخل
            
            elif action == 'decrypt':
                # فك تشفير النص
                decrypted = decrypt_text(text, letters_dir)
                result = decrypted
                input_text = text # نحتفظ بالنص المدخل (المشفر)
            
            else:
                error = "اختر عملية: تشفير أو فك تشفير."

        except Exception as e:
            error = f"حدث خطأ: {str(e)}"

    return render_template_string(HTML_TEMPLATE, input_text=input_text, result=result, error=error)

if __name__ == '__main__':
    print("🚀 تم تشغيل السيرفر...")
    print("🌐 افتح المتصفح واذهب إلى: http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)