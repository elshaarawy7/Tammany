# FirstAidApi

API بيرجع المستشفيات والعيادات القريبة من موقع المستخدم، باستخدام بيانات OpenStreetMap (مجانية).

## المتطلبات
- .NET 10 SDK (أو .NET 8 فما فوق)
- اتصال بالإنترنت (البيانات من سيرفر Overpass العام)

## التشغيل
نفّذ الأمر: dotnet run
بعدها يظهر: Now listening on: http://localhost:5295

## التوثيق والتجربة
Scalar: http://localhost:5295/scalar/v1

## الـ Endpoint
GET /api/facilities/nearby

- lat: خط العرض (مطلوب)
- lng: خط الطول (مطلوب)
- radiusMeters: نصف القطر بالمتر من 1 إلى 20000 (الافتراضي 5000)
- type: hospital أو doctor (الافتراضي hospital)

مثال:
http://localhost:5295/api/facilities/nearby?lat=24.0889&lng=32.8998&type=hospital

## ملاحظات
- البيانات من OpenStreetMap، وممكن تكون ناقصة (العناوين وأرقام التليفون غالباً فاضية في أسوان).
- سيرفر Overpass العام ممكن يرجع 502 وقت الازدحام، والكود بيعيد المحاولة تلقائياً.
- النتايج بتتخزن في الكاش 10 دقايق.
- ملف sample-response.json فيه مثال لرد ناجح.

## الأخطاء
- 400 Bad Request: إحداثيات أو نصف قطر غلط.
- 502 Bad Gateway: Overpass مش متاح حالياً.
