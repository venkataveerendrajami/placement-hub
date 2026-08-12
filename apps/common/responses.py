"""
Standard API response envelope used across the whole project.

Success:
    {"success": true, "message": "...", "data": {...}}

Error:
    {"success": false, "message": "...", "errors": {...}}
"""
from rest_framework.response import Response


def success_response(message="Operation successful", data=None, status=200, extra=None):
    payload = {"success": True, "message": message, "data": data if data is not None else {}}
    if extra:
        payload.update(extra)
    return Response(payload, status=status)


def error_response(message="Operation failed", errors=None, status=400):
    payload = {"success": False, "message": message, "errors": errors if errors is not None else {}}
    return Response(payload, status=status)
