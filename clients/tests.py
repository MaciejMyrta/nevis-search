from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
from uuid import uuid4
from .models import Client, Document


class ClientCreateTests(APITestCase):
    def setUp(self):
        self.url = reverse("client-create")
        self.payload = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@neviswealth.com",
        }

    def test_creates_client_with_required_fields(self):
        existing_client = Client.objects.create(
            first_name="Jane",
            last_name="Roe",
            email="jane.roe@example.com",
        )
        count_before = Client.objects.count()

        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        saved_client = Client.objects.get(pk=response.data["id"])
        self.assertNotEqual(saved_client.pk, existing_client.pk)
        self.assertEqual(Client.objects.count(), count_before + 1)
        self.assertEqual(saved_client.first_name, self.payload["first_name"])
        self.assertEqual(saved_client.last_name, self.payload["last_name"])
        self.assertEqual(saved_client.email, self.payload["email"])
        self.assertEqual(response.data["description"], "")
        self.assertEqual(response.data["social_links"], [])

    def test_rejects_missing_required_fields(self):
        for field in ("first_name", "last_name", "email"):
            with self.subTest(field=field):
                payload = self.payload.copy()
                del payload[field]

                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
                self.assertFalse(Client.objects.exists())

    def test_rejects_social_links_that_are_not_a_list_of_strings(self):
        for value in ("https://example.com", ["https://example.com", 123]):
            with self.subTest(social_links=value):
                payload = {**self.payload, "social_links": value}

                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("social_links", response.data)
                self.assertFalse(Client.objects.exists())

    def test_rejects_invalid_email_without_creating_client(self):
        count_before = Client.objects.count()
        payload = {**self.payload, "email": "wrong-email"}

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(Client.objects.count(), count_before)

    def test_rejects_numbers_in_text_fields(self):
        for field in ("first_name", "last_name", "description"):
            with self.subTest(field=field):
                payload = {**self.payload, field: 123}
                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
                self.assertFalse(Client.objects.exists())


DOCUMENT_EMBEDDING = [1.0] + [0.0] * 383


@patch("clients.api.views.embed_document", return_value=DOCUMENT_EMBEDDING)
class DocumentCreateTests(APITestCase):
    def setUp(self):
        self.owner = Client.objects.create(
            first_name="John",
            last_name="Doe",
            email="john.doe@neviswealth.com",
        )
        self.url = reverse("document-create", kwargs={"client_id": self.owner.pk})
        self.payload = {
            "title": "Utility bill",
            "content": "Monthly electricity charges for 42 Baker Street.",
        }

    def test_saves_document_with_client_and_embedding(self, embed_document_mock):
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["client_id"], str(self.owner.pk))
        self.assertNotIn("embedding", response.data)

        saved_document = Document.objects.get(pk=response.data["id"])
        self.assertEqual(saved_document.client_id, self.owner.pk)
        self.assertEqual(saved_document.content, self.payload["content"])
        self.assertEqual(list(saved_document.embedding), DOCUMENT_EMBEDDING)
        embed_document_mock.assert_called_once_with(self.payload["content"])

    def test_returns_404_for_missing_client(self, embed_document_mock):
        url = reverse("document-create", kwargs={"client_id": uuid4()})

        response = self.client.post(url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(Document.objects.exists())
        embed_document_mock.assert_not_called()

    def test_returns_json_404_for_invalid_client_id(self, embed_document_mock):
        url = reverse("document-create", kwargs={"client_id": "not-a-uuid"})

        response = self.client.post(
            url, self.payload, format="json", HTTP_ACCEPT="application/json"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIsInstance(response.json()["detail"], str)
        self.assertFalse(Document.objects.exists())
        embed_document_mock.assert_not_called()

    def test_rejects_blank_content(self, embed_document_mock):
        for content in ("", "   "):
            with self.subTest(content=content):
                payload = {**self.payload, "content": content}
                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("content", response.data)
                self.assertFalse(Document.objects.exists())

        embed_document_mock.assert_not_called()

    def test_rejects_numbers_in_text_fields(self, embed_document_mock):
        for field in ("title", "content"):
            with self.subTest(field=field):
                payload = {**self.payload, field: 123}
                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
                self.assertFalse(Document.objects.exists())

        embed_document_mock.assert_not_called()

    def test_rejects_missing_required_fields(self, embed_document_mock):
        for field in ("title", "content"):
            with self.subTest(field=field):
                payload = self.payload.copy()
                del payload[field]

                response = self.client.post(self.url, payload, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
                self.assertFalse(Document.objects.exists())

        embed_document_mock.assert_not_called()


UNRELATED_QUERY_EMBEDDING = [0.0, 0.0, 1.0] + [0.0] * 381


@patch("clients.search.embed_query", return_value=UNRELATED_QUERY_EMBEDDING)
class SearchTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = Client.objects.create(
            first_name="John",
            last_name="Doe",
            email="john.doe@neviswealth.com",
            description="Pension adviser who reviews tenancy contracts.",
        )
        cls.tenancy = Document.objects.create(
            client=cls.owner,
            title="Tenancy agreement",
            content="Signed residential tenancy agreement for 42 Baker Street.",
            embedding=[0.8, 0.6] + [0.0] * 382,
        )
        cls.bill = Document.objects.create(
            client=cls.owner,
            title="Utility bill",
            content="Monthly electricity charges for 42 Baker Street.",
            embedding=DOCUMENT_EMBEDDING,
        )
        Document.objects.create(
            client=cls.owner,
            title="Investment report",
            content="Quarterly portfolio performance and asset allocation.",
            embedding=[0.16, 0.9871] + [0.0] * 382,
        )

    def setUp(self):
        self.url = reverse("search")

    def test_finds_client_by_email_name_and_description(self, _embed_query_mock):
        for query in ("NevisWealth", "john doe", "Pension adviser"):
            with self.subTest(query=query):
                response = self.client.get(self.url, {"q": query})

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    [(item["type"], item["id"]) for item in response.data],
                    [("client", str(self.owner.pk))],
                )

    def test_ranks_semantic_matches_and_excludes_unrelated_document(
        self, embed_query_mock
    ):
        embed_query_mock.return_value = DOCUMENT_EMBEDDING

        response = self.client.get(self.url, {"q": "address proof"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [(item["type"], item["id"]) for item in response.data],
            [
                ("document", str(self.bill.pk)),
                ("document", str(self.tenancy.pk)),
            ],
        )
        embed_query_mock.assert_called_once_with("address proof")

    def test_returns_client_and_literal_document_match_together(
        self, _embed_query_mock
    ):
        response = self.client.get(self.url, {"q": "tenancy"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [(item["type"], item["id"]) for item in response.data],
            [
                ("client", str(self.owner.pk)),
                ("document", str(self.tenancy.pk)),
            ],
        )

    def test_returns_empty_list_when_nothing_matches(self, _embed_query_mock):
        response = self.client.get(self.url, {"q": "chocolate cake"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_rejects_missing_or_blank_query(self, embed_query_mock):
        for params in ({}, {"q": ""}, {"q": "   "}):
            with self.subTest(params=params):
                response = self.client.get(self.url, params)

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("q", response.data)

        embed_query_mock.assert_not_called()
