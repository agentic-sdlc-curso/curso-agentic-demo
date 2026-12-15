"""In-memory storage of service requests."""

from app.requests.models import ServiceRequest


class RequestRepository:
    def __init__(self) -> None:
        self._items: dict[str, ServiceRequest] = {}

    def add(self, item: ServiceRequest) -> ServiceRequest:
        self._items[item.id] = item
        return item

    def list_all(self) -> list[ServiceRequest]:
        """Return every stored request, in the order they were saved."""
        return list(self._items.values())

    def get(self, request_id: str) -> ServiceRequest | None:
        """Return the request with exactly this id, or None."""
        return self._items.get(request_id)

    def clear(self) -> None:
        self._items.clear()


repository = RequestRepository()
