"""REST API connector for DataFlowForge.

Supports calling REST APIs with configurable headers, authentication,
and request parameters.
"""

import json
import urllib.request
import urllib.error
import urllib.parse
from typing import Any, Optional

from dataflowforge.connectors.base import BaseConnector
from dataflowforge.utils.helpers import generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class APIConnector(BaseConnector):
    """Connector for reading from REST APIs.

    Supports GET and POST requests with configurable headers,
    authentication, and pagination.

    Attributes:
        config: Connector configuration dictionary.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the API connector.

        Args:
            config: Configuration dictionary with keys:
                - url (str): API endpoint URL.
                - method (str): HTTP method (GET, POST; default: GET).
                - headers (dict): Additional HTTP headers.
                - params (dict): Query parameters for GET requests.
                - body (dict): JSON body for POST requests.
                - auth_token (str): Bearer token for authentication.
                - timeout (int): Request timeout in seconds (default: 30).
                - response_path (str): Dot-separated path to extract data from response.
                - pagination (dict): Pagination configuration.
        """
        super().__init__(config)
        self.url = config.get("url", "")
        self.method = config.get("method", "GET").upper()
        self.headers = config.get("headers", {})
        self.params = config.get("params", {})
        self.body = config.get("body")
        self.auth_token = config.get("auth_token", "")
        self.timeout = config.get("timeout", 30)
        self.response_path = config.get("response_path", "")
        self.pagination = config.get("pagination", {})

    def read(self) -> list[dict[str, Any]]:
        """Call the REST API and return the response data.

        Returns:
            A list of dictionaries from the API response.

        Raises:
            ValueError: If no URL is configured.
            urllib.error.URLError: If the request fails.
        """
        if not self.url:
            raise ValueError("No URL configured for API connector")

        records: list[dict[str, Any]] = []

        if self.pagination:
            records = self._read_paginated()
        else:
            response_data = self._make_request(self.url)
            records = self._extract_records(response_data)

        self._metadata = {
            "source": "api",
            "url": self.url,
            "method": self.method,
            "record_count": len(records),
        }
        logger.info(f"Fetched {len(records)} records from API: {self.url}")
        return records

    def _make_request(self, url: str) -> Any:
        """Make an HTTP request to the given URL.

        Args:
            url: The URL to request.

        Returns:
            Parsed JSON response data.

        Raises:
            urllib.error.URLError: If the request fails.
        """
        # Build URL with query parameters
        if self.params and self.method == "GET":
            query_string = urllib.parse.urlencode(self.params)
            url = f"{url}?{query_string}" if "?" not in url else f"{url}&{query_string}"

        request = urllib.request.Request(url, method=self.method)

        # Set headers
        request.add_header("Content-Type", "application/json")
        request.add_header("Accept", "application/json")
        request.add_header(
            "User-Agent",
            "DataFlowForge/1.0 (https://github.com/dataflowforge)",
        )

        if self.auth_token:
            request.add_header("Authorization", f"Bearer {self.auth_token}")

        for key, value in self.headers.items():
            request.add_header(str(key), str(value))

        # Set body for POST requests
        data: Optional[bytes] = None
        if self.body and self.method == "POST":
            data = json.dumps(self.body).encode("utf-8")

        with urllib.request.urlopen(request, timeout=self.timeout, data=data) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8"))

    def _extract_records(self, response_data: Any) -> list[dict[str, Any]]:
        """Extract records from the API response.

        If response_path is configured, navigates the response structure
        to find the list of records.

        Args:
            response_data: Parsed JSON response.

        Returns:
            A list of record dictionaries.
        """
        data = response_data

        # Navigate response path
        if self.response_path:
            for key in self.response_path.split("."):
                if isinstance(data, dict):
                    data = data.get(key, [])
                elif isinstance(data, list) and key.isdigit():
                    idx = int(key)
                    data = data[idx] if idx < len(data) else []
                else:
                    return []

        # Ensure we have a list
        if isinstance(data, list):
            records = data
        elif isinstance(data, dict):
            records = [data]
        else:
            records = [{"value": data}]

        # Ensure all records have IDs
        for record in records:
            if isinstance(record, dict) and "id" not in record:
                record["id"] = generate_id("api")

        return records

    def _read_paginated(self) -> list[dict[str, Any]]:
        """Read all pages of a paginated API response.

        Supports offset-based and cursor-based pagination.

        Returns:
            A list of all records across all pages.
        """
        all_records: list[dict[str, Any]] = []
        page = self.pagination.get("start_page", 1)
        page_size = self.pagination.get("page_size", 100)
        max_pages = self.pagination.get("max_pages", 100)
        page_param = self.pagination.get("page_param", "page")
        size_param = self.pagination.get("size_param", "size")

        for _ in range(max_pages):
            params = dict(self.params)
            params[page_param] = page
            params[size_param] = page_size

            # Temporarily override params
            original_params = self.params
            self.params = params
            response_data = self._make_request(self.url)
            self.params = original_params

            records = self._extract_records(response_data)
            if not records:
                break

            all_records.extend(records)
            page += 1

        return all_records

    def write(self, data: list[dict[str, Any]]) -> int:
        """Write data to a REST API (POST/PUT).

        Args:
            data: A list of dictionaries to send.

        Returns:
            The number of records sent.

        Raises:
            NotImplementedError: If the method is not POST or PUT.
        """
        if self.method not in ("POST", "PUT"):
            raise NotImplementedError(
                f"API connector write requires POST or PUT method, got '{self.method}'"
            )

        count = 0
        for record in data:
            self.body = record
            try:
                self._make_request(self.url)
                count += 1
            except Exception as e:
                logger.warning(f"Failed to write record to API: {e}")

        self._metadata = {
            "sink": "api",
            "url": self.url,
            "method": self.method,
            "record_count": count,
        }
        logger.info(f"Wrote {count} records to API: {self.url}")
        return count
