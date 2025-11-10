#!/usr/bin/env python3
"""
Qlever SPARQL Query Client

A clean, SOLID-designed client for querying Qlever SPARQL databases with specialized clients
following Interface Segregation Principle. Each client has only the methods it needs.

SOLID Principles Applied:
- Single Responsibility: Each class has one clear responsibility
- Open/Closed: Open for extension through specialized clients
- Liskov Substitution: Subtypes are substitutable
- Interface Segregation: Focused clients with minimal interfaces
- Dependency Inversion: Depends on abstractions, not concretions

Prerequisites:
    pip install SPARQLWrapper pandas

Usage:
    python query_qlever.py
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, TypeVar, Generic, Protocol, Optional
from SPARQLWrapper import SPARQLWrapper, JSON
import pandas as pd


# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# Configuration
@dataclass
class QleverConfig:
    """Configuration for Qlever client."""
    endpoint_url: str = "http://localhost:7001"
    timeout: int = 30
    return_format: str = JSON


# Domain Models
@dataclass
class SPARQLVariable:
    """Represents a SPARQL variable with its value and type information."""
    name: str
    value: str
    datatype: Optional[str] = None
    lang: Optional[str] = None


@dataclass
class SPARQLBinding:
    """Represents a single binding in SPARQL results."""
    variables: Dict[str, SPARQLVariable]


@dataclass
class SPARQLResult:
    """Container for SPARQL query results."""
    bindings: List[SPARQLBinding]
    variables: List[str]


@dataclass
class BookTitleResult:
    """Specific result type for book title queries."""
    book: str
    title: str


T = TypeVar('T')


@dataclass
class QueryResult(Generic[T]):
    """Generic container for typed query results."""
    results: List[T]
    count: int


# Protocols/Interfaces
class SPARQLExecutor(Protocol):
    """Interface for executing SPARQL queries."""

    def execute(self, query: str) -> Dict:
        """Execute a SPARQL query and return raw results."""
        ...


# Concrete Implementations
class SPARQLWrapperExecutor:
    """Concrete implementation of SPARQL execution using SPARQLWrapper."""

    def __init__(self, config: QleverConfig):
        self.config = config
        self._wrapper = SPARQLWrapper(config.endpoint_url)
        self._wrapper.setReturnFormat(config.return_format)
        self._wrapper.setTimeout(config.timeout)

    def execute(self, query: str) -> Dict:
        """Execute SPARQL query with proper error handling."""
        try:
            logger.info(f"Executing SPARQL query: {query[:50]}...")
            self._wrapper.setQuery(query)
            result = self._wrapper.query().convert()
            logger.info("Query executed successfully")
            return result
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise SPARQLQueryError(f"Failed to execute query: {e}") from e


# Base Client
class BaseSPARQLClient:
    """Base SPARQL client providing core query execution functionality."""

    def __init__(self, config: Optional[QleverConfig] = None):
        self.config = config or QleverConfig()
        self.executor: SPARQLExecutor = SPARQLWrapperExecutor(self.config)

    def query_raw(self, sparql_query: str) -> Dict:
        """
        Execute a raw SPARQL query.

        Args:
            sparql_query: The SPARQL query string

        Returns:
            Raw query results as dictionary
        """
        return self.executor.execute(sparql_query)


# Specialized Clients
class TypedQueryClient:
    """
    Client specialized for typed SPARQL query results.

    Single Responsibility: Handle typed result parsing and conversion.
    Interface Segregation: Only provides typed query functionality.
    """

    def __init__(self, base_client: BaseSPARQLClient):
        self.base_client = base_client

    def query_typed(self, sparql_query: str, result_class: type) -> QueryResult:
        """
        Execute a SPARQL query and return typed results.

        Args:
            sparql_query: SELECT SPARQL query
            result_class: The dataclass to use for results

        Returns:
            Typed query results
        """
        raw_results = self.base_client.query_raw(sparql_query)
        return self._parse_typed_results(raw_results, result_class)

    def _parse_typed_results(self, raw_results: Dict, result_class: type) -> QueryResult:
        """Parse raw results into typed QueryResult."""
        if not raw_results or "results" not in raw_results:
            return QueryResult([], 0)

        bindings = raw_results["results"]["bindings"]
        if not bindings:
            return QueryResult([], 0)

        results = []
        for binding in bindings:
            # Create SPARQLVariable objects
            variables = {}
            for var_name, var_data in binding.items():
                variables[var_name] = SPARQLVariable(
                    name=var_name,
                    value=var_data.get("value", ""),
                    datatype=var_data.get("datatype"),
                    lang=var_data.get("xml:lang")
                )

            # Create result object using the provided class
            kwargs = {}
            for field_name in result_class.__dataclass_fields__.keys():
                if field_name in variables:
                    kwargs[field_name] = variables[field_name].value

            if kwargs:
                results.append(result_class(**kwargs))

        return QueryResult(results, len(results))


class DataFrameQueryClient:
    """
    Client specialized for pandas DataFrame SPARQL query results.

    Single Responsibility: Handle DataFrame result conversion.
    Interface Segregation: Only provides DataFrame query functionality.
    """

    def __init__(self, base_client: BaseSPARQLClient):
        self.base_client = base_client

    def query_dataframe(self, sparql_query: str) -> pd.DataFrame:
        """
        Execute a SELECT query and return results as DataFrame.

        Args:
            sparql_query: SELECT SPARQL query

        Returns:
            Results as pandas DataFrame
        """
        raw_results = self.base_client.query_raw(sparql_query)
        return self._parse_dataframe_results(raw_results)

    def _parse_dataframe_results(self, raw_results: Dict) -> pd.DataFrame:
        """Parse raw results into DataFrame."""
        if not raw_results or "results" not in raw_results:
            return pd.DataFrame()

        bindings = raw_results["results"]["bindings"]
        if not bindings:
            return pd.DataFrame()

        # Extract data
        data = []
        for binding in bindings:
            row = {}
            for var_name, var_data in binding.items():
                if "value" in var_data:
                    row[var_name] = var_data["value"]
            data.append(row)

        return pd.DataFrame(data)


class RawQueryClient:
    """
    Client specialized for raw SPARQL query results.

    Single Responsibility: Provide direct access to raw query results.
    Interface Segregation: Only provides raw query functionality.
    """

    def __init__(self, base_client: BaseSPARQLClient):
        self.base_client = base_client

    def query_raw(self, sparql_query: str) -> Dict:
        """
        Execute a raw SPARQL query.

        Args:
            sparql_query: The SPARQL query string

        Returns:
            Raw query results as dictionary
        """
        return self.base_client.query_raw(sparql_query)


# Custom Exceptions
class SPARQLQueryError(Exception):
    """Exception raised for SPARQL query errors."""
    pass


def main():
    """Main function demonstrating clean specialized SOLID-designed Qlever clients."""

    logger.info("Starting Qlever SPARQL Query Demo with Clean Specialized Clients")

    # Configuration
    config = QleverConfig(
        endpoint_url="http://localhost:7001",
        timeout=30
    )

    # Create base client (shared by all specialized clients)
    base_client = BaseSPARQLClient(config)

    # Initialize specialized clients (Interface Segregation in action!)
    typed_client = TypedQueryClient(base_client)
    dataframe_client = DataFrameQueryClient(base_client)
    raw_client = RawQueryClient(base_client)

    # Basic query: Get all books with their titles
    query = """
    PREFIX ex: <http://example.org/>
    SELECT ?book ?title
    WHERE {
        ?book ex:title ?title .
    }
    ORDER BY ?title
    """

    try:
        # Approach 1: Typed results using specialized client
        logger.info("Executing typed query with TypedQueryClient")
        typed_results = typed_client.query_typed(query, BookTitleResult)
        if typed_results.results:
            print("\n📚 Approach 1: Typed Results (Specialized Client)")
            for result in typed_results.results:
                print(f"Book: {result.book}, Title: {result.title}")
            print(f"Total results: {typed_results.count}")
        else:
            print("No results found")

        # Approach 2: DataFrame results using specialized client
        logger.info("Executing DataFrame query with DataFrameQueryClient")
        df = dataframe_client.query_dataframe(query)
        if not df.empty:
            print("\n📊 Approach 2: DataFrame Results (Specialized Client)")
            print(df.to_string(index=False))
        else:
            print("No results found")

        # Approach 3: Raw results using specialized client
        logger.info("Executing raw query with RawQueryClient")
        raw_results = raw_client.query_raw(query)
        print(f"\n🔧 Approach 3: Raw Results (Specialized Client)")
        print(f"Keys: {list(raw_results.keys())}")

        # Demonstrate that specialized clients don't have methods they don't need
        print("\n🎯 Interface Segregation Benefits:")
        print(f"TypedQueryClient has {len([m for m in dir(typed_client) if not m.startswith('_')])} public methods")
        print(f"DataFrameQueryClient has {len([m for m in dir(dataframe_client) if not m.startswith('_')])} public methods")
        print(f"RawQueryClient has {len([m for m in dir(raw_client) if not m.startswith('_')])} public methods")
        print("✨ Clean, focused clients with no legacy baggage!")

        logger.info("All specialized client queries completed successfully")
        print("\n✅ All specialized SOLID-designed queries completed!")

    except SPARQLQueryError as e:
        logger.error(f"SPARQL query failed: {e}")
        print(f"❌ Query failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()
