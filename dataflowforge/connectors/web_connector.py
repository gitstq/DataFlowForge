"""Web URL/HTML connector for DataFlowForge.

Fetches content from web URLs and extracts text from HTML pages.
"""

import re
import urllib.request
import urllib.error
from html.parser import HTMLParser
from typing import Any, Optional

from dataflowforge.connectors.base import BaseConnector
from dataflowforge.utils.helpers import generate_id
from dataflowforge.utils.logger import get_logger

logger = get_logger(__name__)


class _HTMLTextExtractor(HTMLParser):
    """Simple HTML parser that extracts visible text content."""

    def __init__(self) -> None:
        """Initialize the text extractor."""
        super().__init__()
        self._text_parts: list[str] = []
        self._skip_tags = {"script", "style", "head", "meta", "link", "noscript"}
        self._current_tag: str = ""

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        """Track the current tag being processed.

        Args:
            tag: The HTML tag name.
            attrs: Tag attributes.
        """
        self._current_tag = tag.lower()
        # Add space for block-level elements
        if tag.lower() in ("p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr"):
            self._text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        """Reset the current tag.

        Args:
            tag: The HTML tag name.
        """
        self._current_tag = ""

    def handle_data(self, data: str) -> None:
        """Collect text data, skipping script/style content.

        Args:
            data: Text content from the HTML.
        """
        if self._current_tag not in self._skip_tags:
            text = data.strip()
            if text:
                self._text_parts.append(text)

    def get_text(self) -> str:
        """Get the extracted text.

        Returns:
            Concatenated text content from the HTML.
        """
        raw = " ".join(self._text_parts)
        # Clean up whitespace
        raw = re.sub(r"\n\s*\n", "\n\n", raw)
        raw = re.sub(r" +", " ", raw)
        return raw.strip()


class WebConnector(BaseConnector):
    """Connector for fetching content from web URLs.

    Supports fetching HTML pages and extracting text content.
    Can also fetch raw text from URLs.

    Attributes:
        config: Connector configuration dictionary.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """Initialize the web connector.

        Args:
            config: Configuration dictionary with keys:
                - url (str): URL to fetch.
                - urls (list[str]): List of URLs to fetch (alternative to 'url').
                - extract_text (bool): Whether to extract text from HTML (default: True).
                - timeout (int): Request timeout in seconds (default: 30).
                - headers (dict): Additional HTTP headers.
                - user_agent (str): Custom User-Agent string.
        """
        super().__init__(config)
        self.url = config.get("url", "")
        self.urls = config.get("urls", [])
        self.extract_text = config.get("extract_text", True)
        self.timeout = config.get("timeout", 30)
        self.headers = config.get("headers", {})
        self.user_agent = config.get(
            "user_agent",
            "DataFlowForge/1.0 (https://github.com/dataflowforge)",
        )

    def read(self) -> list[dict[str, Any]]:
        """Fetch content from web URLs.

        Returns:
            A list of dictionaries, each containing 'url', 'content', and 'title'.

        Raises:
            ValueError: If no URL is configured.
        """
        urls_to_fetch = self.urls if self.urls else [self.url]
        if not urls_to_fetch or not urls_to_fetch[0]:
            raise ValueError("No URL configured for web connector")

        records: list[dict[str, Any]] = []
        for url in urls_to_fetch:
            try:
                record = self._fetch_url(url)
                records.append(record)
            except Exception as e:
                logger.warning(f"Failed to fetch {url}: {e}")
                records.append({
                    "id": generate_id("web"),
                    "url": url,
                    "content": "",
                    "title": "",
                    "error": str(e),
                })

        self._metadata = {
            "source": "web",
            "urls": urls_to_fetch,
            "record_count": len(records),
        }
        logger.info(f"Fetched {len(records)} web pages")
        return records

    def _fetch_url(self, url: str) -> dict[str, Any]:
        """Fetch a single URL and extract content.

        Args:
            url: The URL to fetch.

        Returns:
            A dictionary with 'id', 'url', 'content', and 'title'.
        """
        request = urllib.request.Request(url)
        request.add_header("User-Agent", self.user_agent)

        # Add custom headers
        for key, value in self.headers.items():
            request.add_header(key, str(value))

        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            content_type = response.headers.get("Content-Type", "")
            raw_content = response.read()

            # Try to decode as UTF-8, fall back to latin-1
            try:
                text = raw_content.decode("utf-8")
            except UnicodeDecodeError:
                text = raw_content.decode("latin-1")

        # Extract text from HTML if enabled
        if self.extract_text and "text/html" in content_type:
            extractor = _HTMLTextExtractor()
            extractor.feed(text)
            extracted = extractor.get_text()
            title = self._extract_title(text)
        else:
            extracted = text
            title = ""

        return {
            "id": generate_id("web"),
            "url": url,
            "content": extracted,
            "title": title,
            "format": "html" if "text/html" in content_type else "text",
            "size": len(raw_content),
        }

    def _extract_title(self, html: str) -> str:
        """Extract the title from an HTML page.

        Args:
            html: Raw HTML content.

        Returns:
            The page title, or an empty string if not found.
        """
        match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""

    def write(self, data: list[dict[str, Any]]) -> int:
        """Write is not supported for the web connector.

        Args:
            data: Data to write (ignored).

        Returns:
            Always 0.

        Raises:
            NotImplementedError: Always raised.
        """
        raise NotImplementedError("Web connector does not support writing. Use a file or database sink instead.")
