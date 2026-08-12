"""
Ensures every error response (validation errors, auth errors, permission
errors, 404s, throttling, uncaught exceptions, etc.) is returned in the
project's standard envelope:

    {"success": false, "message": "...", "errors": {...}}
"""
import logging

from django.http import Http404
from rest_framework import exceptions as drf_exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)

    if response is None:
        # Unhandled exception — never leak internals, log it instead.
        logger.exception("Unhandled exception", exc_info=exc)
        return Response(
            {
                "success": False,
                "message": "An unexpected server error occurred.",
                "errors": {},
            },
            status=500,
        )

    message = "Request failed"
    if isinstance(exc, drf_exceptions.AuthenticationFailed):
        message = "Authentication failed"
    elif isinstance(exc, drf_exceptions.NotAuthenticated):
        message = "Authentication credentials were not provided"
    elif isinstance(exc, drf_exceptions.PermissionDenied):
        message = "You do not have permission to perform this action"
    elif isinstance(exc, drf_exceptions.ValidationError):
        message = "Validation failed"
    elif isinstance(exc, Http404) or isinstance(exc, drf_exceptions.NotFound):
        message = "Resource not found"
    elif isinstance(exc, drf_exceptions.Throttled):
        message = "Too many requests — please try again later"

    errors = response.data if isinstance(response.data, (dict, list)) else {"detail": response.data}

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return response
