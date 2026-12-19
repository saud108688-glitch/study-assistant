import anthropic
import base64
import os
import threading
import webbrowser

import bleach
import markdown
from flask import Flask, jsonify, request

client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"
SYSTEM = (
    "أنت مدرس يشرح لطالب هندسة برمجيات. اشرح بالعربي، واكتب المصطلحات التقنية "
    "بالإنجليزي بجانبها. اعتمد على شرائح المادة وورقة الاختبار المرفقة. "
    "نظّم الإجابة بعناوين Markdown وجداول عند الحاجة."
)

app = Flask(__name__)
messages = []


def load_docs():
    docs = []
    for path, title in [("slides.pdf", "شرائح المادة"), ("exam.pdf", "ورقة الاختبار")]:
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = base64.standard_b64encode(f.read()).decode("utf-8")
            docs.append({
                "type": "document",
                "source": {"type": "base64", "media_type": "application/pdf", "data": data},
                "title": title,
            })
    if docs:
        # يخزّن الملفات مؤقتًا عشان الأسئلة التالية تكون أرخص وأسرع
        docs[-1]["cache_control"] = {"type": "ephemeral"}
    return docs


DOCS = load_docs()

ALLOWED = bleach.sanitizer.ALLOWED_TAGS.union({
    "h1", "h2", "h3", "h4", "p", "pre", "code",
    "table", "thead", "tbody", "tr", "th", "td",
    "div", "span", "hr", "blockquote", "br",
})


def to_html(text):
    raw = markdown.markdown(text, extensions=["extra", "tables", "fenced_code", "sane_lists"])
    return bleach.clean(raw, tags=ALLOWED, attributes={"*": ["class", "id", "dir"]}, strip=True)


PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>مذاكرة</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root { --bg:#0b1020; --card:#141c30; --text:#e8edf8; --muted:#9ba9c4; --accent:#9b8cff; --border:#26334d; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--text); font-family:'Cairo',Tahoma,Arial,sans-serif; font-size:16px; line-height:2; }
header { background:linear-gradient(135deg,#202b49,#392d67); padding:18px 24px; border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; }
header h1 { margin:0; font-size:22px; color:white; }
#reset { background:transparent; color:#c5c9e8; border:1px solid var(--border); border-radius:10px; padding:6px 14px; cursor:pointer; font-family:inherit; }
#chat { max-width:900px; margin:20px auto 140px; padding:0 16px; }
.msg { padding:16px 22px; margin:14px 0; border-radius:16px; border:1px solid var(--border); }
.user { background:#202b49; white-space:pre-wrap; }
.bot { background:var(--card); }
h1,h2,h3,h4 { color:var(--accent); line-height:1.7; }
h2 { border-bottom:1px solid var(--border); padding-bottom:8px; }
strong { color:#c4baff; }
blockquote { background:#202b49; border-right:4px solid var(--accent); padding:10px 15px; margin:10px 0; border-radius:10px; }
table { width:100%; border-collapse:collapse; margin:16px 0; display:block; overflow-x:auto; }
th, td { border:1px solid var(--border); padding:10px; text-align:right; }
th { background:#252f4c; color:#c4baff; }
pre { direction:ltr; text-align:left; background:#080d19; padding:16px; border-radius:12px; overflow-x:auto; }
code { font-family:Consolas,monospace; color:#a9d6ff; }
hr { border:0; border-top:1px solid var(--border); }
#bar { position:fixed; bottom:0; left:0; right:0; background:var(--bg); border-top:1px solid var(--border); padding:14px; }
#bar .inner { max-width:900px; margin:auto; display:flex; gap:10px; }
#q { flex:1; background:var(--card); color:var(--text); border:1px solid var(--border); border-radius:14px; padding:12px 16px; font-family:inherit; font-size:16px; resize:none; height:56px; }
#send { background:var(--accent); color:#0b1020; border:0; border-radius:14px; padding:0 26px; font-family:inherit; font-weight:700; font-size:16px; cursor:pointer; }
#send:disabled { opacity:0.5; cursor:wait; }
</style>
</head>
<body>
<header><h1>📚 مساعد المذاكرة</h1><button id="reset">محادثة جديدة</button></header>
<div id="chat"></div>
<div id="bar"><div class="inner">
<textarea id="q" placeholder="اكتب سؤالك هنا... (Enter للإرسال، Shift+Enter لسطر جديد)"></textarea>
<button id="send">إرسال</button>
</div></div>
<script>
const chat = document.getElementById('chat');
const box = document.getElementById('q');
const btn = document.getElementById('send');

function add(cls, html) {
  const d = document.createElement('div');
  d.className = 'msg ' + cls;
  d.innerHTML = html;
  chat.appendChild(d);
  d.scrollIntoView({behavior: 'smooth', block: 'end'});
  return d;
}

async function send() {
  const q = box.value.trim();
  if (!q) return;
  box.value = '';
  btn.disabled = true;
  const u = add('user', '');
  u.textContent = q;
  const w = add('bot', '<i>⏳ جاري كتابة الرد...</i>');
  try {
    const r = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question: q})
    });
    const data = await r.json();
    w.innerHTML = data.html;
  } catch (e) {
    w.textContent = 'صار خطأ في الاتصال بالسيرفر.';
  }
  btn.disabled = false;
  box.focus();
}

btn.addEventListener('click', send);
box.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); }
});
document.getElementById('reset').addEventListener('click', async () => {
  await fetch('/reset', {method: 'POST'});
  chat.innerHTML = '';
});
</script>
</body>
</html>"""


@app.route("/")
def index():
    return PAGE


@app.route("/ask", methods=["POST"])
def ask():
    q = request.get_json().get("question", "").strip()
    if not q:
        return jsonify(html="<p>اكتب سؤالك أول.</p>")

    if not messages:
        content = DOCS + [{"type": "text", "text": q}]
    else:
        content = q
    messages.append({"role": "user", "content": content})

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM,
            messages=messages,
        )
    except Exception as e:
        messages.pop()
        return jsonify(html="<p><b>صار خطأ:</b></p><pre>" + str(e)[:500] + "</pre>")

    text = "".join(b.text for b in response.content if b.type == "text")
    messages.append({"role": "assistant", "content": text})
    return jsonify(html=to_html(text))


@app.route("/reset", methods=["POST"])
def reset():
    messages.clear()
    return jsonify(ok=True)


if __name__ == "__main__":
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(port=5000)