"""Business rules of service requests."""

from datetime import UTC, datetime
from uuid import uuid4

from app.errors import AppError
from app.requests.models import RequestStatus, ServiceRequest, ServiceRequestCreate
from app.requests.repository import RequestRepository

NOT_FOUND = 404


def create_request(data: ServiceRequestCreate, repository: RequestRepository) -> ServiceRequest:
    """Create an open request with a generated id and creation date, and store it."""
    item = ServiceRequest(
        id=str(uuid4()),
        title=data.title,
        description=data.description,
        status="open",
        created_at=datetime.now(UTC).isoformat(),
    )
    return repository.add(item)


def list_requests(
    repository: RequestRepository, status_filter: RequestStatus | None = None
) -> list[ServiceRequest]:
    """Return requests newest first, optionally only those with the given status.

    Ties on created_at go to the request saved later.
    """
    saved_in_order = enumerate(repository.list_all())
    matching = [
        (index, item)
        for index, item in saved_in_order
        if status_filter is None or item.status == status_filter
    ]
    matching.sort(
        key=lambda entry: (datetime.fromisoformat(entry[1].created_at), entry[0]), reverse=True
    )
    return [item for _, item in matching]


def get_request(request_id: str, repository: RequestRepository) -> ServiceRequest:
    """Return the request with exactly this id; raise a 404 error if it does not exist."""
    item = repository.get(request_id)
    if item is None:
        raise AppError(NOT_FOUND, "Request not found")
    return item
