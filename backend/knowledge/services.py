"""
Knowledge-base search.

A small, dependency-free keyword search that understands Arabic spelling
variants (hamza forms, ta marbuta, diacritics, Arabic-Indic digits).
It is good enough for a few hundred FAQ articles. If the knowledge base
grows to thousands of articles, replace `KnowledgeService.search` with a
vector / full-text search and keep the same return shape.
"""

import re

from knowledge.models import KnowledgeArticle

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

# Very common words that carry no search meaning.
_STOP_WORDS = {
    "في", "من", "على", "الى", "عن", "ده", "دي", "هل", "ما", "ايه", "اية",
    "انا", "عايز", "عاوز", "عايزه", "ازاي", "كيف", "لو", "او", "ان", "هو",
    "هي", "مع", "بس", "يا", "the", "a", "an", "is", "to", "of", "my", "i",
    "how", "do", "can", "what", "for", "and", "or", "in", "on",
}


def normalize(text):
    """Lower-case and unify Arabic letter variants."""
    if not text:
        return ""

    text = str(text).translate(_ARABIC_DIGITS).casefold()
    text = _DIACRITICS.sub("", text)
    text = (
        text.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ى", "ي")
        .replace("ة", "ه")
        .replace("ؤ", "و")
        .replace("ئ", "ي")
    )
    return _NON_WORD.sub(" ", text)


def tokenize(text):
    tokens = []

    for token in normalize(text).split():
        # Strip the Arabic definite article so "الباقة" matches "باقة".
        if token.startswith("ال") and len(token) > 4:
            token = token[2:]

        # Strip a trailing possessive "ي" so "رصيدي" matches "رصيد".
        if token.endswith("ي") and len(token) > 4:
            token = token[:-1]

        if len(token) > 1 and token not in _STOP_WORDS:
            tokens.append(token)

    return tokens


def score_article(query_tokens, *, title, question, answer, keywords):
    """Return a relevance score (0 means no match)."""
    if not query_tokens:
        return 0

    keyword_tokens = set(tokenize(keywords))
    title_tokens = set(tokenize(title))
    question_tokens = set(tokenize(question))
    answer_tokens = set(tokenize(answer))

    score = 0

    for token in set(query_tokens):
        if token in keyword_tokens:
            score += 4
        if token in title_tokens:
            score += 3
        if token in question_tokens:
            score += 2
        if token in answer_tokens:
            score += 1

    return score


class KnowledgeService:
    MIN_SCORE = 3

    @classmethod
    def search(cls, query, language=None, limit=3):
        """
        Return the best matching active articles as plain dicts.

        Articles in the customer's language are preferred, but articles in
        another language are still returned if they are the only match.
        """
        query_tokens = tokenize(query)

        if not query_tokens:
            return []

        results = []

        for article in KnowledgeArticle.objects.filter(is_active=True):
            score = score_article(
                query_tokens,
                title=article.title,
                question=article.question,
                answer=article.answer,
                keywords=article.keywords,
            )

            if score < cls.MIN_SCORE:
                continue

            if language and article.language == language:
                score += 1

            results.append((score, article))

        results.sort(key=lambda item: (-item[0], item[1].id))

        return [
            {
                "id": article.id,
                "title": article.title,
                "category": article.category,
                "question": article.question,
                "answer": article.answer,
            }
            for _, article in results[:limit]
        ]
