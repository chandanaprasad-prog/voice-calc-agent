"""WebSearcher tool for retrieving real-time data from the web."""

import re
from typing import Any, Dict, Optional
from datetime import datetime

try:
    from googlesearch import search as google_search
except ImportError:
    google_search = None

import requests
from bs4 import BeautifulSoup

from src.logger import setup_logger

logger = setup_logger(__name__)


class WebSearcher:
    """
    Performs web searches to retrieve real-time data.

    Supports Google search for finding current prices, conversion rates,
    and other real-time information.
    """

    def __init__(self) -> None:
        """Initialize the web searcher with search history."""
        self._search_history: list[Dict[str, Any]] = []

    def search(self, query: str, num_results: int = 3) -> Dict[str, Any]:
        """
        Perform a web search and extract relevant information.

        Args:
            query: Search query string.
            num_results: Number of results to retrieve.

        Returns:
            Dict with search results and extracted data.
        """
        logger.info(f"Searching web for: {query}")

        try:
            # Use simple Google search
            search_results = []

            if google_search:
                try:
                    urls = list(google_search(query, num_results=num_results, lang="en"))
                    for url in urls:
                        search_results.append({
                            "url": url,
                            "title": self._get_page_title(url)
                        })
                except Exception as e:
                    logger.warning(f"Google search library failed: {e}")

            # If no results, provide a fallback message
            if not search_results:
                logger.warning("No search results found")
                result_data = {
                    "success": True,
                    "query": query,
                    "message": "Search completed but no specific results were retrieved. "
                               "Please check the query or try a different search term.",
                    "results": [],
                    "extracted_value": None
                }
            else:
                result_data = {
                    "success": True,
                    "query": query,
                    "results": search_results,
                    "extracted_value": None
                }

            # Record search
            search_record = {
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "results_count": len(search_results),
                "success": True
            }
            self._search_history.append(search_record)

            return result_data

        except Exception as e:
            error_msg = f"Search failed: {str(e)}"
            logger.error(error_msg)

            return {
                "success": False,
                "query": query,
                "error": error_msg,
                "results": []
            }

    def _get_page_title(self, url: str) -> str:
        """
        Extract the title from a web page.

        Args:
            url: URL of the page.

        Returns:
            Page title or URL if extraction fails.
        """
        try:
            response = requests.get(url, timeout=5, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            soup = BeautifulSoup(response.content, 'html.parser')
            title = soup.find('title')
            return title.string if title else url
        except Exception as e:
            logger.debug(f"Failed to extract title from {url}: {e}")
            return url

    def extract_price(self, text: str) -> Optional[float]:
        """
        Extract a price value from text.

        Args:
            text: Text potentially containing a price.

        Returns:
            Extracted price as float or None.
        """
        # Look for currency patterns like $1,234.56 or 1234.56
        patterns = [
            r'\$\s*([0-9,]+\.?[0-9]*)',  # Dollar sign format
            r'([0-9,]+\.?[0-9]*)\s*(?:USD|dollars?)',  # USD suffix
            r'€\s*([0-9,]+\.?[0-9]*)',  # Euro sign
            r'£\s*([0-9,]+\.?[0-9]*)',  # Pound sign
            r'([0-9,]+\.?[0-9]*)'  # Just numbers
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                price_str = match.group(1).replace(',', '')
                try:
                    return float(price_str)
                except ValueError:
                    continue

        return None

    def extract_conversion_rate(self, text: str) -> Optional[float]:
        """
        Extract a conversion rate from text.

        Args:
            text: Text potentially containing a conversion rate.

        Returns:
            Extracted rate as float or None.
        """
        # Look for patterns like "1 USD = 0.92 EUR" or "rate: 0.92"
        patterns = [
            r'=\s*([0-9]+\.?[0-9]*)',
            r'rate:?\s*([0-9]+\.?[0-9]*)',
            r'([0-9]+\.?[0-9]*)\s*(?:EUR|GBP|INR|JPY)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    continue

        return None

    def get_search_history(self) -> list[Dict[str, Any]]:
        """
        Get the history of all web searches.

        Returns:
            List of search records.
        """
        return self._search_history.copy()

    def clear_history(self) -> None:
        """Clear the search history."""
        self._search_history.clear()
        logger.info("Search history cleared")
