from django.db.models import Q, Value
from django.db.models.functions import Concat
from pgvector.django import CosineDistance

from .embeddings import embed_query
from .models import Client, Document


RESULT_LIMIT = 20
MAX_DOCUMENT_DISTANCE = 0.78


def search_clients(query: str):
    return (
        Client.objects.annotate(
            full_name=Concat("first_name", Value(" "), "last_name"),
        )
        .filter(
            Q(full_name__icontains=query)
            | Q(email__icontains=query)
            | Q(description__icontains=query)
        )
        .order_by("last_name", "first_name", "id")[:RESULT_LIMIT]
    )


def search_documents(query: str):
    query_embedding = embed_query(query)
    return (
        Document.objects.annotate(
            distance=CosineDistance("embedding", query_embedding),
        )
        .filter(
            Q(content__icontains=query)
            | Q(distance__lte=MAX_DOCUMENT_DISTANCE)
        )
        .order_by("distance", "id")[:RESULT_LIMIT]
    )