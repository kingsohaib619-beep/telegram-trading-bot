# Telegram Trading Signal Bot

بوت Telegram لتحليل أزواج العملات وإعطاء BUY / SELL / WAIT اعتماداً على:
- EMA 9 / 21 / 50
- RSI
- MACD
- Bollinger Bands
- Momentum للشمعة الأخيرة

## 1) إنشاء Telegram Bot

افتح BotFather في Telegram:
1. `/newbot`
2. اختر اسم البوت.
3. اختر username ينتهي بـ `bot`.
4. انسخ Bot Token.

## 2) Twelve Data

أنشئ API Key في Twelve Data وضعه في `.env`.

## 3) التشغيل محلياً

Python 3.10+ مطلوب.

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

Linux/macOS:
```bash
source .venv/bin/activate
```

ثم:

```bash
pip install -r requirements.txt
```

انسخ `.env.example` إلى `.env` وضع المفاتيح.

Windows PowerShell:
```powershell
copy .env.example .env
```

Linux/macOS:
```bash
cp .env.example .env
```

ثم:

```bash
python bot.py
```

## 4) GitHub

```bash
git init
git add .
git commit -m "Initial Telegram trading bot"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

لا ترفع ملف `.env`.

## 5) مهم بخصوص الاستضافة

البوت يستخدم long polling، لذلك يحتاج خدمة تشغله باستمرار مثل VPS أو خدمة استضافة تدعم Worker/Background Process.

GitHub وحده لا يشغّل البوت بشكل دائم.

## 6) طريقة الاستخدام

أرسل `/start` ثم:
- اختر الزوج
- اختر الفريم
- اختر مدة الصفقة
- اضغط تحليل السوق

سيعيد:
BUY أو SELL أو WAIT + Score + أسباب الإشارة.

## ملاحظات

- مدة الصفقة حالياً اختيارية داخل البوت ولا تنفذ صفقة تلقائياً.
- لا يوجد تسجيل دخول إلى Pocket Option.
- لا يوجد تنفيذ صفقات أو إدارة أموال تلقائية.
- يجب اختبار الاستراتيجية على حساب تجريبي وبيانات تاريخية قبل الاعتماد عليها.
- Score ليس احتمال ربح حقيقياً، بل درجة توافق المؤشرات.
