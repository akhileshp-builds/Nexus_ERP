"""Shared DRF response envelope, pagination, and exception handling."""

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import exception_handler


def success_response(
    data=None,
    *,
    meta: dict | None = None,
    status_code: int = status.HTTP_200_OK,
) -> Response:
    return Response(
        {
            "success": True,
            "data": data,
            "errors": None,
            "meta": meta or {},
        },
        status=status_code,
    )


def error_response(
    errors,
    *,
    meta: dict | None = None,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    return Response(
        {
            "success": False,
            "data": None,
            "errors": errors,
            "meta": meta or {},
        },
        status=status_code,
    )


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "success": True,
                "data": {
                    "count": self.page.paginator.count,
                    "next": self.get_next_link(),
                    "previous": self.get_previous_link(),
                    "results": data,
                },
                "errors": None,
                "meta": {},
            }
        )


def api_exception_handler(exc, context):
    """Wrap all DRF exceptions in the standard {success, data, errors, meta} envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    errors = response.data
    if isinstance(errors, dict) and "detail" in errors and len(errors) == 1:
        errors = {"detail": [str(errors["detail"])]}

    response.data = {
        "success": False,
        "data": None,
        "errors": errors,
        "meta": {},
    }
    return response
