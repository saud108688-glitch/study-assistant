# Study Assistant

A small local web app that lets you chat with Claude about your own course slides and past exams. Built as my first project with the Claude API.

## Features
- Upload-free workflow: put `slides.pdf` (and optionally `exam.pdf`) next to `app.py`
- Explains slides and exam questions in Arabic, with English technical terms
- Chat interface in the browser, with conversation memory

## Setup
1. Install Python 3.12+
2. Install the libraries: `pip install -r requirements.txt`
3. Get an API key from console.anthropic.com and save it as an environment variable named `ANTHROPIC_API_KEY`
4. Put your own `slides.pdf` (and optionally `exam.pdf`) in the project folder
5. Run: `python app.py`

The app opens at http://127.0.0.1:5000

## Notes
- The API is paid per use. Large PDFs cost more, so start with one chapter.
- Never commit your API key or your course files.

---

# مساعد المذاكرة

تطبيق ويب محلي صغير تسأل فيه Claude عن شرائح مادتك واختباراتك السابقة، ويجاوبك بالعربي مع المصطلحات التقنية بالإنجليزي.

## طريقة التشغيل
1. ثبّت Python
2. ثبّت المكتبات: `pip install -r requirements.txt`
3. احصل على مفتاح API من console.anthropic.com واحفظه في متغير بيئة باسم `ANTHROPIC_API_KEY`
4. ضع ملفاتك `slides.pdf` (و`exam.pdf` اختياري) في نفس مجلد `app.py`
5. شغّل: `python app.py`
