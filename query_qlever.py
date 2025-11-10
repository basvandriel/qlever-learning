#!/usr/bin/env python3
"""
Qlever SPARQL Query Script

This script demonstrates how to query a Qlever SPARQL database using Python.
It includes a basic example query for the sample book data.

Prerequisites:
    pip install SPARQLWrapper pandas

Usage:
    python query_qlever.py
"""

from SPARQLWrapper import SPARQLWrapper, JSON
import pandas as pd
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class SPARQLVariable:
    """Represents a single SPARQL variable binding."""

    value: str
    type: str
    datatype: Optional[str] = None
    lang: Optional[str] = None


@dataclass
class SPARQLBinding:
    """Represents a single result binding (row)."""

    variables: Dict[str, SPARQLVariable]

    def get_value(self, var_name: str) -> Optional[str]:
        """Get the value of a variable by name."""
        var = self.variables.get(var_name)
        return var.value if var else None


@dataclass
class SPARQLResult:
    """Represents a complete SPARQL query result."""

    variables: List[str]
    bindings: List[SPARQLBinding]
    boolean: Optional[bool] = None  # For ASK queries

    @classmethod
    def from_dict(cls, result_dict: Dict) -> "SPARQLResult":
        """Create SPARQLResult from SPARQLWrapper result dictionary."""
        if "boolean" in result_dict:
            # ASK query result
            return cls(variables=[], bindings=[], boolean=result_dict["boolean"])

        # SELECT query result
        variables = result_dict.get("head", {}).get("vars", [])
        bindings = []

        for binding_dict in result_dict.get("results", {}).get("bindings", []):
            variables_dict = {}
            for var_name, var_data in binding_dict.items():
                variables_dict[var_name] = SPARQLVariable(
                    value=var_data.get("value", ""),
                    type=var_data.get("type", ""),
                    datatype=var_data.get("datatype"),
                    lang=var_data.get("xml:lang"),
                )
            bindings.append(SPARQLBinding(variables=variables_dict))

        return cls(variables=variables, bindings=bindings)


@dataclass
class QleverClient:
    """Client for querying Qlever SPARQL endpoints.

    Args:
        endpoint_url: URL of the Qlever SPARQL endpoint (default: http://localhost:7001)
    """

    endpoint_url: str = "http://localhost:7001"

    def __post_init__(self):
        """Initialize the SPARQL wrapper after dataclass initialization."""
        self.endpoint = SPARQLWrapper(self.endpoint_url)
        self.endpoint.setReturnFormat(JSON)

    def query(self, sparql_query: str) -> SPARQLResult:
        """
        Execute a SPARQL query.

        Args:
            sparql_query: The SPARQL query string

        Returns:
            Query results as a SPARQLResult dataclass
        """
        self.endpoint.setQuery(sparql_query)

        try:
            results = self.endpoint.query().convert()
            return SPARQLResult.from_dict(results)
        except Exception as e:
            print(f"Query failed: {e}")
            return SPARQLResult(variables=[], bindings=[])

    def query_to_dataframe(self, sparql_query: str) -> pd.DataFrame:
        """
        Execute a SELECT query and return results as a pandas DataFrame.

        Args:
            sparql_query: SELECT SPARQL query

        Returns:
            Results as a pandas DataFrame
        """
        result = self.query(sparql_query)

        if not result.bindings:
            return pd.DataFrame()

        # Extract data from SPARQLResult
        data = []
        for binding in result.bindings:
            row = {}
            for var_name in result.variables:
                var = binding.variables.get(var_name)
                row[var_name] = var.value if var else None
            data.append(row)

        return pd.DataFrame(data)


def main():
    """Main function with a basic query example."""

    print("🔍 Qlever SPARQL Query Example")
    print("=" * 40)

    # Initialize client
    client = QleverClient()

    # Basic query: Get all books with their titles
    print("\n📚 Books and their titles:")
    query = """
    PREFIX ex: <http://example.org/>
    SELECT ?book ?title
    WHERE {
        ?book ex:title ?title .
    }
    ORDER BY ?title
    """

    df = client.query_to_dataframe(query)
    if not df.empty:
        print(df.to_string(index=False))
    else:
        print("No results found")

    print("\n✅ Query completed!")


if __name__ == "__main__":
    main()
