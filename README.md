# Qlever Learning

This repository contains sample data for learning how to use Qlever, a fast SPARQL database.

## Sample Data

I've created a small sample dataset about books in `qlever-indices/olympics/books.ttl` with some triples about classic novels and their authors.

## Building an Index

To build an index for this data:

```bash
docker run -it --rm -v $(pwd)/qlever-indices/olympics:/index --entrypoint bash adfreiburg/qlever -c "cd /index && IndexBuilderMain -F ttl -f books.ttl -i books -s books.settings.json | tee books.index-log.txt"
```

### What is Index Building?

Building an index transforms your RDF data into an optimized format for fast SPARQL queries. Qlever creates multiple index permutations (SPO, POS, OSP, etc.) that store the same triples in different sorted orders, enabling efficient lookups regardless of which part of a triple your query starts with.

This preprocessing step compresses the data and builds the foundation for Qlever's fast query performance - queries that would take minutes on raw RDF data execute in milliseconds on indexed data.

## Starting the Server

To start the Qlever server:

```bash
cd qlever-indices/olympics
docker run --rm --user root -v $(pwd):/data -w /data -p 7001:7001 adfreiburg/qlever -c "ServerMain -i books -p 7001"
```

## Web Interface (QLever UI)

The QLever UI provides a user-friendly web interface for querying your data using the official Docker image `adfreiburg/qlever-ui`.

### Running the Web Interface

The web interface is running at: **http://localhost:8000**

To start it manually (if needed):
```bash
docker run -d -p 8000:7000 -v "$(pwd)/qlever-ui-db:/app/db" --name qleverui adfreiburg/qlever-ui
```

- **Username:** admin
- **Password:** admin123

To configure a SPARQL endpoint:
1. Open your web browser and go to http://localhost:8000
2. Click on "QLever UI Admin" (cog icon) or go directly to http://localhost:8000/admin/
3. Log in with username `admin` and password `admin123`
4. Go to "Backend Information" → "Edit this backend"
5. Set the SPARQL endpoint URL to: `http://host.docker.internal:7001`
6. Save the configuration

## Querying

You can also query directly via HTTP:

```bash
curl -Gs http://localhost:7001 --data-urlencode "query=SELECT * WHERE { ?s ?p ?o } LIMIT 10"
```
