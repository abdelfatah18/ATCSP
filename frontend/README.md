# ATCSP Frontend (React + Vite)

- **`/`** بوابة العملاء: دخول ← لوحة (الرصيد، الباقة، الإنترنت والدقايق، تجديد، الباقات، الشكاوى، محادثة).
- **`/staff`** بوابة موظفي خدمة العملاء: طابور الانتظار، استلام، رد، قفل.

بيكلّم Django API عن طريق proxy (`/api`).

## التشغيل
```bash
npm install
npm run dev          # http://localhost:5173
```
الباك إند لازم يكون شغال على `http://127.0.0.1:8000` (غيّره من `.env` ← `VITE_BACKEND_URL`).

## production
`npm run build` ثم قدّم `dist/` (مع reverse proxy يوجّه `/api` لـ Django ويرجّع `index.html` لأي مسار تاني، عشان `/staff` يشتغل).
