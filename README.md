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

### Adding New Data

To add new data to an existing Qlever database, you have two main options:

**Option 1: Rebuild the Index (Recommended for small datasets)**
1. Add your new RDF triples to the existing data file(s)
2. Rebuild the index using the same command as above
3. Restart the server with the new index

**Option 2: Maintain Separate Indices**
- Keep different datasets in separate files/directories
- Build separate indices for each dataset
- Configure Qlever to query across multiple indices (advanced setup)

**Production Considerations (Zero Downtime):**
For production databases where downtime isn't acceptable:
- **Blue-Green Deployment**: Run two Qlever instances - keep the current one active while building and testing the new index on a separate instance, then switch traffic
- **Rolling Updates**: If your infrastructure supports it, build the new index on a separate server and perform a rolling replacement
- **Incremental Updates**: Check Qlever's advanced features for online index updates or delta loading capabilities
- **Read Replicas**: Maintain multiple read-only replicas and update them sequentially

**Production Considerations (Zero Downtime):**
For production databases where downtime isn't acceptable:
- **Blue-Green Deployment**: Run two Qlever instances - keep the current one active while building and testing the new index on a separate instance, then switch traffic
- **Rolling Updates**: If your infrastructure supports it, build the new index on a separate server and perform a rolling replacement
- **Incremental Updates**: Check Qlever's advanced features for online index updates or delta loading capabilities
- **Read Replicas**: Maintain multiple read-only replicas and update them sequentially

For incremental updates on large datasets, consider Qlever's advanced features or consult the official documentation for update strategies.

### Qlever's Update Characteristics

**Qlever is primarily a read-optimized SPARQL database**, not designed for frequent real-time updates like transactional databases (PostgreSQL, MongoDB). It's better suited for:**

✅ **Analytical workloads** - Complex SPARQL queries on large datasets  
✅ **Research/academic data** - Knowledge graphs that change infrequently  
✅ **Archival data** - Historical datasets with periodic updates  
✅ **Search applications** - Fast lookups and text search  

❌ **Not ideal for:**
- Frequent real-time inserts/updates
- Transactional applications requiring ACID properties
- Applications needing immediate data visibility after writes

**Update Strategy**: Batch loading with periodic index rebuilds rather than individual record updates.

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

### Python Script

Use the included `query_qlever.py` script for programmatic access:

```bash
# Install dependencies
pip install SPARQLWrapper pandas

# Run the basic query example
python query_qlever.py
```

The script demonstrates a basic SPARQL query to retrieve books and their titles from your Qlever database.

### Direct HTTP Queries

You can also query directly via HTTP:

```bash
curl -Gs http://localhost:7001 --data-urlencode "query=SELECT * WHERE { ?s ?p ?o } LIMIT 10"
```
