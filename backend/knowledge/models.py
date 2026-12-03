from django.db import models


class KnowledgeArticle(models.Model):

    title = models.CharField(max_length=255)

    category = models.CharField(max_length=100)

    question = models.TextField()

    answer = models.TextField()

    keywords = models.TextField()

    language = models.CharField(
        max_length=10,
        default="ar"
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.title