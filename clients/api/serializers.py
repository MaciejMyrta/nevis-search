from django.db import models
from rest_framework import serializers

from clients.models import Client, Document


class StrictCharField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class StrictTextModelSerializer(serializers.ModelSerializer):
    serializer_field_mapping = {
        **serializers.ModelSerializer.serializer_field_mapping,
        models.CharField: StrictCharField,
        models.TextField: StrictCharField,
    }


class ClientSerializer(StrictTextModelSerializer):
    class Meta:
        model = Client
        fields = (
            "id",
            "first_name",
            "last_name",
            "email",
            "description",
            "social_links",
        )
        read_only_fields = ("id",)

    def validate_social_links(self, value):
        if not isinstance(value, list) or not all(
            isinstance(link, str) for link in value
        ):
            raise serializers.ValidationError("Expected a list of strings.")
        return value


class DocumentSerializer(StrictTextModelSerializer):
    client_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Document
        fields = ("id", "client_id", "title", "content", "created_at")
        read_only_fields = ("id", "created_at")


class SearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField()
