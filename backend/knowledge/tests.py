from django.test import SimpleTestCase, TestCase

from knowledge.models import KnowledgeArticle
from knowledge.services import KnowledgeService, normalize, tokenize


class NormalizeTests(SimpleTestCase):
    def test_arabic_variants_match(self):
        self.assertEqual(normalize("أجدّد"), normalize("اجدد"))
        self.assertEqual(normalize("باقة"), normalize("باقه"))
        self.assertEqual(normalize("١٠٠"), "100")

    def test_definite_article_and_stop_words(self):
        self.assertEqual(tokenize("ازاي الباقة"), ["باقه"])


class SearchTests(TestCase):
    def setUp(self):
        KnowledgeArticle.objects.create(
            title="تجديد الباقة", category="p", question="ازاي أجدد باقتي؟",
            answer="من الشات", keywords="تجديد باقة renew",
        )
        KnowledgeArticle.objects.create(
            title="الإنترنت بطيء", category="n", question="النت بطيء",
            answer="أعد تشغيل الموبايل", keywords="انترنت بطيء شبكة",
        )
        KnowledgeArticle.objects.create(
            title="مخفي", category="n", question="تجديد", answer="x",
            keywords="تجديد", is_active=False,
        )

    def test_finds_best_article(self):
        results = KnowledgeService.search("عايز اجدد الباقه")
        self.assertEqual(results[0]["title"], "تجديد الباقة")

    def test_inactive_hidden_and_no_match_empty(self):
        titles = [r["title"] for r in KnowledgeService.search("تجديد")]
        self.assertNotIn("مخفي", titles)
        self.assertEqual(KnowledgeService.search("كرة قدم"), [])

    def test_empty_query(self):
        self.assertEqual(KnowledgeService.search(""), [])
