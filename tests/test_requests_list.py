"""Tests for H2: list requests with optional status filter (GET /requests)."""

from collections.abc import Iterator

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


def _save(
    id: str,
    status: RequestStatus = "open",
    created_at: str = "2024-01-01T10:00:00+00:00",
) -> ServiceRequest:
    return repository.add(
        ServiceRequest(
            id=id,
            title=f"Title {id}",
            description=f"Description {id}",
            status=status,
            created_at=created_at,
        )
    )


def _ids(res: httpx2.Response) -> list[str]:
    assert res.status_code == 200
    body = res.json()
    assert isinstance(body, list)
    return [item["id"] for item in body]


def _assert_error(res: httpx2.Response) -> None:
    assert res.status_code == 400
    assert res.headers["content-type"].startswith("application/json")
    error = res.json()["error"]
    assert isinstance(error, str)
    assert error.strip() != ""


def test_c1_returns_all_requests_with_their_stored_fields(client: TestClient) -> None:
    saved = [
        _save("a", "open", "2024-01-01T10:00:00+00:00"),
        _save("b", "in_progress", "2024-01-02T10:00:00+00:00"),
        _save("c", "closed", "2024-01-03T10:00:00+00:00"),
    ]

    res = client.get(URL)

    assert res.status_code == 200
    body = res.json()
    assert isinstance(body, list)
    assert len(body) == 3
    by_id = {item["id"]: item for item in body}
    for item in saved:
        returned = by_id[item.id]
        assert set(returned) == FIELDS
        assert returned == item.model_dump()


def test_c2_returns_empty_array_when_there_are_no_requests(client: TestClient) -> None:
    res = client.get(URL)

    assert res.status_code == 200
    assert res.json() == []


def test_c3_orders_newest_first_regardless_of_saving_order(client: TestClient) -> None:
    _save("middle", created_at="2024-01-02T10:00:00+00:00")
    _save("oldest", created_at="2024-01-01T10:00:00+00:00")
    _save("newest", created_at="2024-01-03T10:00:00+00:00")

    assert _ids(client.get(URL)) == ["newest", "middle", "oldest"]


def test_c3_compares_created_at_as_datetime_not_as_text(client: TestClient) -> None:
    # As text, ".500000" sorts after "+00:00", which would put the older request first.
    _save("newer", created_at="2024-01-01T10:00:01+00:00")
    _save("older", created_at="2024-01-01T10:00:00.500000+00:00")

    assert _ids(client.get(URL)) == ["newer", "older"]


def test_c4_tie_on_created_at_puts_the_request_saved_later_first(client: TestClient) -> None:
    same = "2024-01-01T10:00:00+00:00"
    _save("saved-first", created_at=same)
    _save("saved-second", created_at=same)

    assert _ids(client.get(URL)) == ["saved-second", "saved-first"]


def test_c5_includes_requests_of_every_status_without_filter(client: TestClient) -> None:
    _save("a", "open", "2024-01-01T10:00:00+00:00")
    _save("b", "in_progress", "2024-01-02T10:00:00+00:00")
    _save("c", "closed", "2024-01-03T10:00:00+00:00")

    res = client.get(URL)

    assert sorted(_ids(res)) == ["a", "b", "c"]
    assert {item["status"] for item in res.json()} == {"open", "in_progress", "closed"}


@pytest.mark.parametrize("status", ["open", "in_progress", "closed"])
def test_c6_filters_by_exact_status(client: TestClient, status: str) -> None:
    _save("open-1", "open", "2024-01-01T10:00:00+00:00")
    _save("progress-1", "in_progress", "2024-01-02T10:00:00+00:00")
    _save("closed-1", "closed", "2024-01-03T10:00:00+00:00")

    res = client.get(URL, params={"status": status})

    expected = {"open": "open-1", "in_progress": "progress-1", "closed": "closed-1"}[status]
    assert _ids(res) == [expected]
    assert [item["status"] for item in res.json()] == [status]


def test_c7_returns_empty_array_for_valid_status_without_matches(client: TestClient) -> None:
    _save("a", "open")
    _save("b", "open", "2024-01-02T10:00:00+00:00")

    res = client.get(URL, params={"status": "closed"})

    assert res.status_code == 200
    assert res.json() == []


def test_c8_filtered_result_keeps_newest_first_order(client: TestClient) -> None:
    _save("open-middle", "open", "2024-01-02T10:00:00+00:00")
    _save("closed-newest", "closed", "2024-01-05T10:00:00+00:00")
    _save("open-oldest", "open", "2024-01-01T10:00:00+00:00")
    _save("progress", "in_progress", "2024-01-04T10:00:00+00:00")
    _save("open-newest", "open", "2024-01-03T10:00:00+00:00")

    res = client.get(URL, params={"status": "open"})

    assert _ids(res) == ["open-newest", "open-middle", "open-oldest"]


def test_c9_rejects_unknown_status(client: TestClient) -> None:
    _save("a", "open")

    _assert_error(client.get(URL, params={"status": "foo"}))


@pytest.mark.parametrize("status", ["OPEN", "Open", " open", "open ", "IN_PROGRESS"])
def test_c10_rejects_status_with_wrong_case_or_spaces(client: TestClient, status: str) -> None:
    _save("a", "open")
    _save("b", "in_progress", "2024-01-02T10:00:00+00:00")

    _assert_error(client.get(URL, params={"status": status}))


def test_c10_rejects_status_with_leading_space_sent_encoded(client: TestClient) -> None:
    _save("a", "open")

    _assert_error(client.get(f"{URL}?status=%20open"))


def test_c11_rejects_empty_status_instead_of_returning_full_list(client: TestClient) -> None:
    _save("a", "open")

    _assert_error(client.get(f"{URL}?status="))


def test_c12_rejects_repeated_status(client: TestClient) -> None:
    _save("a", "open")
    _save("b", "closed", "2024-01-02T10:00:00+00:00")

    _assert_error(client.get(f"{URL}?status=open&status=closed"))


def test_c13_ignores_unknown_query_parameters(client: TestClient) -> None:
    _save("a", "open", "2024-01-01T10:00:00+00:00")
    _save("b", "closed", "2024-01-02T10:00:00+00:00")

    res = client.get(f"{URL}?foo=bar")

    assert _ids(res) == ["b", "a"]


def test_c14_created_request_appears_in_both_lists_with_same_values(client: TestClient) -> None:
    _save("other-closed", "closed")
    created = client.post(URL, json={"title": "Laptop", "description": "Need one"})
    assert created.status_code == 201

    all_items = client.get(URL)
    open_items = client.get(URL, params={"status": "open"})

    assert created.json() in all_items.json()
    assert created.json() in open_items.json()
    assert [item["id"] for item in open_items.json()] == [created.json()["id"]]
