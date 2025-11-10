#!/usr/bin/env python3
"""
Qlever SPARQL Query Client

A SOLID-designed client for querying Qlever SPARQL databases with proper separation of concerns,
type safety, and extensibility.

SOLID Principles Applied:
- Single Responsibility: Each class has one clear responsibility
- Open/Closed: Open for extension through interfaces and factories
- Liskov Substitution: Subtypes are substitutable
- Interface Segregation: Focused interfaces for specific needs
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


class ResultParser(Protocol[T]):
    """Interface for parsing SPARQL results."""

    def parse(self, raw_results: Dict) -> T:
        """Parse raw SPARQL results into desired format."""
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


class TypedResultParser:
    """Parser for converting raw results to typed dataclass objects."""

    def __init__(self, result_class: type):
        self.result_class = result_class

    def parse(self, raw_results: Dict) -> QueryResult:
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
            for field_name in self.result_class.__dataclass_fields__.keys():
                if field_name in variables:
                    kwargs[field_name] = variables[field_name].value

            if kwargs:
                results.append(self.result_class(**kwargs))

        return QueryResult(results, len(results))


class DataFrameResultParser:
    """Parser for converting raw results to pandas DataFrame."""

    def parse(self, raw_results: Dict) -> pd.DataFrame:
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


# Custom Exceptions
class SPARQLQueryError(Exception):
    """Exception raised for SPARQL query errors."""
    pass


class QleverClient:
    """
    Main client for Qlever SPARQL operations.

    This is a facade that coordinates different components while maintaining
    single responsibility for client operations.
    """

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

    def query_typed(self, sparql_query: str, result_class: type) -> QueryResult:
        """
        Execute a SPARQL query and return typed results.
    
        Args:
            sparql_query: SELECT SPARQL query
            result_class: The dataclass to use for results

        Returns:
            Typed query results
        """
        raw_results = self.query_raw(sparql_query)
        parser = TypedResultParser(result_class)
        return parser.parse(raw_results)

    def query_dataframe(self, sparql_query: str) -> pd.DataFrame:
        """
        Execute a SELECT query and return results as DataFrame.

        Args:
            sparql_query: SELECT SPARQL query

        Returns:
            Results as pandas DataFrame
        """
        raw_results = self.query_raw(sparql_query)
        parser = DataFrameResultParser()
        return parser.parse(raw_results)


def main():
    """Main function demonstrating the SOLID-designed Qlever client."""

    logger.info("Starting Qlever SPARQL Query Demo")

    # Configuration
    config = QleverConfig(
        endpoint_url="http://localhost:7001",
        timeout=30
    )

    # Initialize client with dependency injection
    client = QleverClient(config)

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
        # Approach 1: Typed results using dataclasses (SOLID: Interface Segregation)
        logger.info("Executing typed query approach")
        typed_results = client.query_typed(query, BookTitleResult)
        if typed_results.results:
            print("\n📚 Approach 1: Typed Results (SOLID Design)")
            for result in typed_results.results:
                print(f"Book: {result.book}, Title: {result.title}")
            print(f"Total results: {typed_results.count}")
        else:
            print("No results found")

        # Approach 2: Untyped results as DataFrame (SOLID: Open/Closed)
        logger.info("Executing DataFrame query approach")
        df = client.query_dataframe(query)
        if not df.empty:
            print("\n📊 Approach 2: DataFrame Results (SOLID Design)")
            print(df.to_string(index=False))
        else:
            print("No results found")

        # Approach 3: Raw results (SOLID: Single Responsibility)
        logger.info("Executing raw query approach")
        raw_results = client.query_raw(query)
        print(f"\n🔧 Approach 3: Raw Results (Keys: {list(raw_results.keys())})")

        logger.info("All queries completed successfully")
        print("\n✅ All SOLID-designed queries completed!")

    except SPARQLQueryError as e:
        logger.error(f"SPARQL query failed: {e}")
        print(f"❌ Query failed: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()
