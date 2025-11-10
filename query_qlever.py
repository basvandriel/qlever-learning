#!/usr/bin/env python3
"""
Qlever SPARQL Query Script

A comprehensive script to query a Qlever SPARQL database with both typed and untyped approaches.

Prerequisites:
    pip install SPARQLWrapper pandas

Usage:
    python query_qlever.py
"""

from SPARQLWrapper import SPARQLWrapper, JSON
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, TypeVar, Generic


# SPARQL Result Dataclasses
@dataclass
class SPARQLVariable:
    """Represents a SPARQL variable with its value and type information."""
    name: str
    value: str
    datatype: str = None
    lang: str = None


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


@dataclass
class QleverClient:
    """Client for querying Qlever SPARQL endpoints with typed and untyped support."""

    endpoint_url: str = "http://localhost:7001"

    def __post_init__(self):
        """Initialize the SPARQL wrapper."""
        self.endpoint = SPARQLWrapper(self.endpoint_url)
        self.endpoint.setReturnFormat(JSON)

    def query(self, sparql_query: str) -> dict:
        """
        Execute a SPARQL query and return raw JSON results.

        Args:
            sparql_query: The SPARQL query string

        Returns:
            Query results as a dictionary
        """
        self.endpoint.setQuery(sparql_query)

        try:
            return self.endpoint.query().convert()
        except Exception as e:
            print(f"Query failed: {e}")
            return {}

    def query_typed(self, sparql_query: str, result_class: type) -> QueryResult:
        """
        Execute a SPARQL query and return typed results.

        Args:
            sparql_query: SELECT SPARQL query
            result_class: The dataclass to use for results

        Returns:
            Typed query results
        """
        raw_results = self.query(sparql_query)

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

    def query_to_dataframe(self, sparql_query: str) -> pd.DataFrame:
        """
        Execute a SELECT query and return results as a pandas DataFrame.

        Args:
            sparql_query: SELECT SPARQL query

        Returns:
            Results as a pandas DataFrame
        """
        results = self.query(sparql_query)

        if not results or "results" not in results:
            return pd.DataFrame()

        bindings = results["results"]["bindings"]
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


def main():
    """Main function demonstrating both typed and untyped query approaches."""

    print("🔍 Qlever SPARQL Query")
    print("=" * 30)

    # Initialize client
    client = QleverClient()

    # Basic query: Get all books with their titles
    query = """
    PREFIX ex: <http://example.org/>
    SELECT ?book ?title
    WHERE {
        ?book ex:title ?title .
    }
    ORDER BY ?title
    """

    # Approach 1: Typed results using dataclasses
    print("\n📚 Approach 1: Typed Results")
    typed_results = client.query_typed(query, BookTitleResult)
    if typed_results.results:
        for result in typed_results.results:
            print(f"Book: {result.book}, Title: {result.title}")
        print(f"Total results: {typed_results.count}")
    else:
        print("No results found")

    # Approach 2: Untyped results as DataFrame
    print("\n� Approach 2: DataFrame Results")
    df = client.query_to_dataframe(query)
    if not df.empty:
        print(df.to_string(index=False))
    else:
        print("No results found")

    print("\n✅ Query completed!")


if __name__ == "__main__":
    main()
