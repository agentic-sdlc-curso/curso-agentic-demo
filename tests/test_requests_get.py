"""Tests for H3: get a request by id (GET /requests/{id})."""

from collections.abc import Iterator
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.requests.models import RequestStatus, ServiceRequest
from app.requests.repository import repository

URL = "/requests"
FIELDS = {"id", "title", "description", "status", "created_at"}


@pytest.fixture(autouse=True)
def _empty_repository() -> Iterator[None]:
    repository.clear()
    yield
    repository.clear()


def _save(id: str, status: RequestStatus = "open") -> ServiceRequest:
    return repository.add(
        ServiceRequest(
            id=id,
            title=f"Title {id}",
            description=f"Description {id}",
            status=status,
            created_at="2024-01-01T10:00:00+00:00",
        )
    )


def _assert_error(res: httpx2.Response, status_code: int = 404) -> None:
    assert res.status_code == status_code
    assert res.headers["content-type"].startswith("application/json")
    error = res.json()["error"]
    assert isinstance(error, str)
    assert error.strip() != ""


def test_c1_returns_the_request_created_with_post(client: TestClient) -> None:
    created = client.post(URL, json={"title": "Laptop", "description": "A new laptop"})
    assert created.status_code == 201

    res = client.get(f"{URL}/{created.json()['id']}")

    assert res.status_code == 200
    body = res.json()
    assert set(body) == FIELDS
    for field in FIELDS:
        assert body[field] == created.json()[field]


def test_c2_returns_exactly_the_requested_one_among_several(client: TestClient) -> None:
    first, second, third = _save(str(uuid4())), _save(str(uuid4())), _save(str(uuid4()))

    res = client.get(f"{URL}/{second.id}")

    assert res.status_code == 200
    assert res.json() == second.model_dump()
    assert res.json() != first.model_dump()
    assert res.json() != third.model_dump()


@pytest.mark.parametrize("status", ["open", "in_progress", "closed"])
def test_c3_returns_request_in_any_status(client: TestClient, status: RequestStatus) -> None:
    saved = _save(str(uuid4()), status)

    res = client.get(f"{URL}/{saved.id}")

    assert res.status_code == 200
    assert res.json()["status"] == status


def test_c4_returns_404_for_unknown_valid_uuid(client: TestClient) -> None:
    _save(str(uuid4()))

    _assert_error(client.get(f"{URL}/{uuid4()}"))


def test_c5_returns_404_when_there_are_no_requests(client: TestClient) -> None:
    _assert_error(client.get(f"{URL}/{uuid4()}"))


@pytest.mark.parametrize("bad_id", ["abc", "123"])
def test_c6_returns_404_for_id_that_is_not_a_uuid(client: TestClient, bad_id: str) -> None:
    _save(str(uuid4()))

    _assert_error(client.get(f"{URL}/{bad_id}"))


def test_c7_id_comparison_is_case_sensitive(client: TestClient) -> None:
    saved = _save("abcdef12-3456-7890-abcd-ef1234567890")

    _assert_error(client.get(f"{URL}/{saved.id.upper()}"))
    assert client.get(f"{URL}/{saved.id}").status_code == 200


@pytest.mark.parametrize("template", ["%20{id}", "{id}%20", "%20{id}%20"])
def test_c8_id_is_not_trimmed(client: TestClient, template: str) -> None:
    saved = _save(str(uuid4()))

    _assert_error(client.get(f"{URL}/{template.format(id=saved.id)}"))


def test_c9_repeated_reads_are_identical_and_do_not_change_data(client: TestClient) -> None:
    saved = _save(str(uuid4()))
    _save(str(uuid4()), "closed")
    list_before = client.get(URL).json()

    first = client.get(f"{URL}/{saved.id}")
    second = client.get(f"{URL}/{saved.id}")

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() == saved.model_dump()
    assert client.get(URL).json() == list_before


def test_c10_ignores_unknown_query_parameters(client: TestClient) -> None:
    saved = _save(str(uuid4()))

    res = client.get(f"{URL}/{saved.id}", params={"foo": "bar"})

    assert res.status_code == 200
    assert res.json() == saved.model_dump()


def test_c11_openapi_documents_get_by_id_with_200_and_404(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/requests/{id}"]["get"]
    assert any(p["name"] == "id" and p["in"] == "path" for p in operation["parameters"])
    assert "200" in operation["responses"]
    ok_schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert ok_schema["$ref"].endswith("/ServiceRequest")
    error_schema = operation["responses"]["404"]["content"]["application/json"]["schema"]
    assert error_schema["$ref"].endswith("/ErrorResponse")
