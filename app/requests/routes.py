"""HTTP routes of service requests."""

from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from app.errors import AppError
from app.requests import service
from app.requests.models import RequestStatus, ServiceRequest, ServiceRequestCreate
from app.requests.repository import repository

router = APIRouter(prefix="/requests", tags=["requests"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_request(body: ServiceRequestCreate) -> ServiceRequest:
    return service.create_request(body, repository)


@router.get("")
def list_requests(
    request: Request,
    status_filter: Annotated[
        RequestStatus | None,
        Query(
            alias="status",
            description="Only return requests with exactly this status. Must not be repeated.",
        ),
    ] = None,
) -> list[ServiceRequest]:
    # A scalar query parameter silently keeps the last value, so repetition is checked here.
    if len(request.query_params.getlist("status")) > 1:
        raise AppError(status.HTTP_400_BAD_REQUEST, "status: must not be repeated")
    return service.list_requests(repository, status_filter)
