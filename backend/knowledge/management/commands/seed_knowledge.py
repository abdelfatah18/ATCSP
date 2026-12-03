from django.core.management.base import BaseCommand

from knowledge.models import KnowledgeArticle

# SAMPLE DATA. Replace the answers with your company's real policies
# (from the admin panel) before going live.
ARTICLES = [
    {
        "title": "تجديد الباقة",
        "category": "packages",
        "question": "ازاي أجدد باقتي؟",
        "answer": (
            "تقدر تجدد باقتك بالرصيد الموجود في حسابك، وأنا أقدر أجددها "
            "لك هنا في الشات بعد ما تأكد لي. لازم يكون رصيدك كافي لسعر "
            "الباقة وحسابك نشط."
        ),
        "keywords": "تجديد باقة تجديد الباقة اجدد جدد باقتي renew package",
    },
    {
        "title": "الاستعلام عن الرصيد",
        "category": "balance",
        "question": "ازاي أعرف رصيدي؟",
        "answer": "اسألني هنا وأنا أقولك رصيدك الحالي فورًا.",
        "keywords": "رصيد الرصيد balance كام رصيدي",
    },
    {
        "title": "الإنترنت بطيء أو مقطوع",
        "category": "network",
        "question": "الإنترنت عندي بطيء أو مش شغال",
        "answer": (
            "جرّب الخطوات دي بالترتيب: 1) شغّل وضع الطيران 10 ثواني ثم "
            "أطفئه. 2) أعد تشغيل الموبايل. 3) اتأكد إن باقتك لسه فيها "
            "بيانات متبقية. 4) اتأكد إن البيانات (Mobile Data) مفعّلة. "
            "لو المشكلة مستمرة سجّلت لك شكوى ونتابعها."
        ),
        "keywords": "انترنت النت بطيء بطئ مقطوع شبكة سرعة ضعيفه network slow internet",
    },
    {
        "title": "خلصت الباقة قبل معادها",
        "category": "packages",
        "question": "باقتي خلصت قبل موعد التجديد، أعمل إيه؟",
        "answer": (
            "لو بياناتك أو دقايقك خلصت قبل موعد التجديد تقدر تجدد الباقة "
            "بدري لو رصيدك كافي. تجديد الباقة بيعيد البيانات والدقايق "
            "ويحدّث موعد التجديد."
        ),
        "keywords": "خلصت انتهت باقه البيانات الدقايق مخلصه قبل المعاد",
    },
    {
        "title": "تقديم شكوى",
        "category": "complaints",
        "question": "عايز أقدم شكوى",
        "answer": (
            "تقدر تحكيلي المشكلة وأنا أسجّل لك شكوى رسمية، وفريقنا "
            "بيتابعها. اكتب لي عنوان مختصر وتفاصيل المشكلة."
        ),
        "keywords": "شكوى شكاوي complaint اشتكي مشكله",
    },
    {
        "title": "الحساب موقوف",
        "category": "account",
        "question": "حسابي موقوف، ليه؟",
        "answer": (
            "لما الحساب يكون موقوف مش بقدر أجدد الباقة من الشات. "
            "هحوّلك لموظف خدمة عملاء يراجع سبب الإيقاف ويساعدك."
        ),
        "keywords": "موقوف ايقاف suspended حساب معلق",
    },
    {
        "title": "التحدث مع موظف",
        "category": "support",
        "question": "عايز أكلم موظف خدمة عملاء",
        "answer": (
            "تمام، هحوّلك لموظف خدمة عملاء. هتدخل في قائمة الانتظار "
            "وأول موظف متاح هيرد عليك في نفس المحادثة."
        ),
        "keywords": "موظف انسان خدمه العملاء تحويل human agent",
    },
    {
        "title": "الباقات المتاحة",
        "category": "packages",
        "question": "إيه الباقات المتاحة؟",
        "answer": "أقدر أعرض لك الباقات المتاحة حاليًا مع الأسعار والبيانات والدقايق.",
        "keywords": "باقات الباقات اسعار packages plans",
    },
]


class Command(BaseCommand):
    help = "Load sample knowledge-base articles (idempotent, matched by title)."

    def handle(self, *args, **options):
        created = 0

        for data in ARTICLES:
            _, was_created = KnowledgeArticle.objects.get_or_create(
                title=data["title"],
                defaults={**data, "language": "ar", "is_active": True},
            )
            created += int(was_created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Knowledge base ready: {created} new, "
                f"{len(ARTICLES) - created} already existed."
            )
        )
