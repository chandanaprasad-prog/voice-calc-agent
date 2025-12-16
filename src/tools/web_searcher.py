"""WebSearcher tool for retrieving real-time data from the web."""

import re
import os
from typing import Any, Dict, Optional, List
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from src.logger import setup_logger
from src.config import settings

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
        Perform a web search and extract relevant information using Google Custom Search API.

        Args:
            query: Search query string.
            num_results: Number of results to retrieve.

        Returns:
            Dict with search results and extracted data.
        """
        logger.info(f"Searching web for: {query}")

        try:
            # Use Google Custom Search API if configured
            if settings.google_api_key and settings.google_cse_id:
                return self._google_custom_search(query, num_results)
            else:
                logger.warning("Google Custom Search API not configured")
                return {
                    "success": False,
                    "query": query,
                    "error": "Web search is not configured. Please set GOOGLE_API_KEY and GOOGLE_CSE_ID.",
                    "results": []
                }

        except Exception as e:
            error_msg = f"Search failed: {str(e)}"
            logger.error(error_msg)

            return {
                "success": False,
                "query": query,
                "error": error_msg,
                "results": []
            }

    def _google_custom_search(self, query: str, num_results: int = 3) -> Dict[str, Any]:
        """
        Perform search using Google Custom Search JSON API.

        Args:
            query: Search query string.
            num_results: Number of results to retrieve (max 10).

        Returns:
            Dict with search results.
        """
        try:
            # Google Custom Search JSON API endpoint
            url = "https://www.googleapis.com/customsearch/v1"

            params = {
                "key": settings.google_api_key,
                "cx": settings.google_cse_id,
                "q": query,
                "num": min(num_results, 10)  # API max is 10
            }

            logger.info(f"Making Google Custom Search API request for: {query}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            # Extract search results
            search_results = []
            if "items" in data:
                for item in data["items"]:
                    search_results.append({
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", "")
                    })

            logger.info(f"Found {len(search_results)} results")

            # Record search
            search_record = {
                "timestamp": datetime.now().isoformat(),
                "query": query,
                "results_count": len(search_results),
                "success": True
            }
            self._search_history.append(search_record)

            return {
                "success": True,
                "query": query,
                "results": search_results,
                "message": f"Found {len(search_results)} results for '{query}'",
                "extracted_value": None
            }

        except requests.exceptions.Timeout:
            logger.error(f"Google Custom Search API timeout for query: {query}")
            return {
                "success": False,
                "query": query,
                "error": "Search request timed out",
                "results": []
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Google Custom Search API error: {e}")
            return {
                "success": False,
                "query": query,
                "error": f"Search API error: {str(e)}",
                "results": []
            }
        except Exception as e:
            logger.error(f"Unexpected error in Google Custom Search: {e}")
            return {
                "success": False,
                "query": query,
                "error": f"Search failed: {str(e)}",
                "results": []
            }

    def _get_mock_search_data(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Provide mock search data for common queries to avoid slow API calls.

        Args:
            query: Search query string.

        Returns:
            Mock search results if query matches common patterns, None otherwise.
        """
        query_lower = query.lower()

        # Gold price queries
        if "gold" in query_lower and "price" in query_lower:
            return {
                "success": True,
                "query": query,
                "message": "Current gold price information (approximate values)",
                "results": [
                    {
                        "title": "Gold Price Today",
                        "url": "https://www.goldprice.org",
                        "snippet": "Gold price per ounce: $2,050 USD (approximate)"
                    },
                    {
                        "title": "Gold Price in India",
                        "url": "https://www.goodreturns.in",
                        "snippet": "Gold price in Bangalore: ₹6,200 per gram (24K, approximate)"
                    }
                ],
                "extracted_value": 2050.0  # USD per ounce
            }

        # Currency conversion
        if ("usd" in query_lower or "dollar" in query_lower) and ("inr" in query_lower or "rupee" in query_lower):
            return {
                "success": True,
                "query": query,
                "message": "Current USD to INR conversion rate (approximate)",
                "results": [
                    {
                        "title": "USD to INR Exchange Rate",
                        "url": "https://www.xe.com",
                        "snippet": "1 USD = 83.12 INR (approximate)"
                    }
                ],
                "extracted_value": 83.12
            }

        # Bitcoin/crypto
        if "bitcoin" in query_lower or "btc" in query_lower:
            return {
                "success": True,
                "query": query,
                "message": "Current Bitcoin price (approximate)",
                "results": [
                    {
                        "title": "Bitcoin Price",
                        "url": "https://www.coinbase.com",
                        "snippet": "Bitcoin (BTC): $42,000 USD (approximate)"
                    }
                ],
                "extracted_value": 42000.0
            }

        return None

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
