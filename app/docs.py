"""Serves the OpenAPI spec and a Swagger UI page."""
import os

from flask import Blueprint, Response, send_file

docs_bp = Blueprint("docs", __name__)

SPEC_PATH = os.path.join(os.path.dirname(__file__), "..", "openapi.yaml")

SWAGGER_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Inventory API Docs</title>
  <meta charset="utf-8">
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({ url: "/openapi.yaml", dom_id: "#swagger-ui" });
  </script>
</body>
</html>"""


@docs_bp.get("/openapi.yaml")
def openapi_spec():
    return send_file(SPEC_PATH, mimetype="application/yaml")


@docs_bp.get("/docs")
def swagger_ui():
    return Response(SWAGGER_HTML, mimetype="text/html")
