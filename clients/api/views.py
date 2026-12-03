from django.shortcuts import get_object_or_404
from rest_framework.generics import CreateAPIView
from clients.embeddings import embed_document
from clients.models import Client
from clients.search import search_clients, search_documents
from .serializers import ClientSerializer, DocumentSerializer, SearchQuerySerializer
from rest_framework.response import Response
from rest_framework.views import APIView


class ClientCreateView(CreateAPIView):
    serializer_class = ClientSerializer


class DocumentCreateView(CreateAPIView):
    serializer_class = DocumentSerializer

    def perform_create(self, serializer):
        client = get_object_or_404(Client, pk=self.kwargs["client_id"])
        embedding = embed_document(serializer.validated_data["content"])
        serializer.save(client=client, embedding=embedding)


class SearchView(APIView):
    def get(self, request):
        params = SearchQuerySerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        query = params.validated_data["q"]

        clients = ClientSerializer(search_clients(query), many=True).data
        documents = DocumentSerializer(search_documents(query), many=True).data

        return Response(
            [{"type": "client", **client} for client in clients]
            + [{"type": "document", **document} for document in documents]
        )
