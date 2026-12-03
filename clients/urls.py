from django.urls import path
from .api.views import ClientCreateView, DocumentCreateView, SearchView

urlpatterns = [
    path("clients", ClientCreateView.as_view(), name="client-create"),
    path(
        "clients/<uuid:client_id>/documents",
        DocumentCreateView.as_view(),
        name="document-create",
    ),
    path("search", SearchView.as_view(), name="search"),
]