# Nevis Search API

A Django REST API for creating clients, attaching text documents to them, and searching across both. Client search matches text. Document search can also retrieve related content, such as a utility bill for the query `address proof`.

## Hosted demo

Use `https://nevis.tennisratio.com` as the base URL. The hosted demo requires HTTP Basic authentication. Use the username `reviewer` and the password provided separately. In Postman, select **Basic Auth** in the **Authorization** tab.

Open [Swagger UI](https://nevis.tennisratio.com/docs/) with the same credentials to send requests from your browser. Expand an endpoint, choose **Try it out**, and select **Execute**.

For a quick check, run **GET /search** with `q=somemail`. The demo returns the sample client **Some One**.

To try the full workflow, create a client and attach a document using the requests in the [API reference](#api-reference), then run the example searches. Use the hosted base URL for all three requests.

To run the same search from a terminal, use the command for your shell and enter the reviewer password when prompted.

Windows PowerShell

```powershell
curl.exe --user reviewer -H "Accept: application/json" "https://nevis.tennisratio.com/search?q=somemail"
```

macOS or Linux

```sh
curl --user reviewer -H "Accept: application/json" "https://nevis.tennisratio.com/search?q=somemail"
```

## Run locally

Prerequisites are a running Docker engine with Linux container support and the Docker Compose plugin. Ports `8000` and `5433` must be available on the host. From the repository root, run:

```sh
docker compose up -d --build --wait --wait-timeout 120
```

The API is available at `http://127.0.0.1:8000`. The first image build needs internet access to install the Python packages and download the embedding model. The API container runs database migrations and warms up the bundled model before it accepts requests. Compose waits for both services to be healthy. The local Compose setup uses Django's development server and binds the host ports to loopback.

To stop the project and keep the database volume:

```sh
docker compose down
```

## API reference

The [OpenAPI 3.1 specification](openapi.yaml) describes both the hosted and local endpoints.

Use `Content-Type: application/json` for POST bodies and `Accept: application/json` for JSON responses. Routes have no trailing slash. The examples below use sample IDs and timestamps. Copy the `id` returned by your client creation request into the document URL.

| Method and path | Input | Success | Client errors |
| --- | --- | --- | --- |
| `POST /clients` | Required `first_name`, `last_name`, and `email`. Optional `description` and `social_links`, a list of strings. | `201` with the created client. | `400` for invalid input. |
| `POST /clients/{id}/documents` | Client UUID in the path. Required `title` and `content` strings in the body. | `201` with the created document. | `400` for an invalid body. `404` if the client ID is invalid or the client does not exist. |
| `GET /search?q=...` | Required, nonblank `q` query parameter. | `200` with an array of matching clients and documents. An empty array indicates no matches. | `400` if `q` is missing or blank. |

### Create a client

```http
POST /clients HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
Accept: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@neviswealth.com"
}
```

`201 Created`

```json
{
  "id": "2478dba1-0046-492b-ba49-bff591d8b077",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@neviswealth.com",
  "description": "",
  "social_links": []
}
```

### Attach a document

```http
POST /clients/2478dba1-0046-492b-ba49-bff591d8b077/documents HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
Accept: application/json

{
  "title": "Utility bill",
  "content": "This utility bill lists electricity charges for the residence at 42 Baker Street."
}
```

`201 Created`

```json
{
  "id": "eb4c817a-1cff-40d7-9730-c600e22df150",
  "client_id": "2478dba1-0046-492b-ba49-bff591d8b077",
  "title": "Utility bill",
  "content": "This utility bill lists electricity charges for the residence at 42 Baker Street.",
  "created_at": "2026-12-03T17:46:42.513324Z"
}
```

### Search

Each result has `type: "client"` or `type: "document"` and the fields returned by the corresponding POST endpoint. Client results appear first in name order. Document results follow, with the closest vectors first. Each group is limited to 20 results.

```http
GET /search?q=NevisWealth HTTP/1.1
Host: 127.0.0.1:8000
Accept: application/json
```

`200 OK`

```json
[
  {
    "type": "client",
    "id": "2478dba1-0046-492b-ba49-bff591d8b077",
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@neviswealth.com",
    "description": "",
    "social_links": []
  }
]
```

```http
GET /search?q=address%20proof HTTP/1.1
Host: 127.0.0.1:8000
Accept: application/json
```

`200 OK`

```json
[
  {
    "type": "document",
    "id": "eb4c817a-1cff-40d7-9730-c600e22df150",
    "client_id": "2478dba1-0046-492b-ba49-bff591d8b077",
    "title": "Utility bill",
    "content": "This utility bill lists electricity charges for the residence at 42 Baker Street.",
    "created_at": "2026-12-03T17:46:42.513324Z"
  }
]
```

On this sample data, `GET /search?q=chocolate%20cake` returns `200 OK` with `[]`.

## How search works

- Clients are matched by case-insensitive substring on full name, email or description.
- Document content is embedded once when the document is created. At search time, a case-insensitive substring match in the content is included directly. Otherwise PostgreSQL selects documents with cosine distance at most `0.78` from the query embedding, using `pgvector`.
- The [model](https://huggingface.co/sentence-transformers/multi-qa-MiniLM-L6-cos-v1) produces 384-dimensional vectors and runs on CPU. The image pins a model revision and includes its files. The running API loads the model from the image and runs inference locally.
- The distance cutoff was chosen on a small demo corpus. It separates the two expected semantic matches from nearby irrelevant ones on that corpus. Search quality depends on the text and query, especially for typos and documents longer than the model's input window.

## Tests

```sh
docker compose up -d --wait db
docker compose run --rm --build api python manage.py test clients
```

The suite covers both creation endpoints, validation, missing clients, client search fields, document ranking, cutoff filtering, mixed results and empty searches. Django uses a separate PostgreSQL test database. The tests substitute known vectors for model calls so the HTTP, ORM and `pgvector` behavior can be checked deterministically. To exercise the real model, run the API in Compose and use the create-and-search examples above.
