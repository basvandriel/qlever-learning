# Qlever Learning

This repository contains sample data for learning how to use Qlever, a fast SPARQL database.

## Sample Data

### Movies Dataset (N-Quads)
A comprehensive movies dataset in `qlever-data/` with 84 triples:
- `movies.nq`: Core movie data with directors, actors, relationships
- `movies-ratings.nq`: Ratings, reviews, and awards
- `movies-production.nq`: Production companies, box office, franchises

### Books Dataset (Turtle)
A sample books dataset in `qlever-indices/olympics/books.ttl` with 20 triples about classic novels.

### Unified Index
**Recommended:** Combine both datasets into one powerful index! See `UNIFIED_INDEX.md` for complete documentation on building and querying unified indexes that span multiple datasets and formats.

## Building an Index

### Books Dataset
To build an index for the books data:

```bash
docker run -it --rm -v $(pwd)/qlever-indices/olympics:/index --entrypoint bash adfreiburg/qlever -c "cd /index && IndexBuilderMain -F ttl -f books.ttl -i books -s books.settings.json | tee books.index-log.txt"
```

### Movies Dataset
To build an index for the movies NQ files:

```bash
# Quick start - use the provided script
./load_movies.sh

# Or manually:
docker run --rm -it \
  -v "$(pwd)":/data \
  -p 7001:7001 \
  adfreiburg/qlever \
  IndexBuilderMain \
  -i movies \
  -f /data/movies.nq /data/movies-ratings.nq /data/movies-production.nq \
  -s /data/movies.settings.json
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

### Recommended: Unified Index (Books + Movies)
Run both datasets in one powerful server:

```bash
# Build unified index (books.ttl + movies .nq files)
docker run --rm -it -v "$(pwd)":/data --entrypoint bash adfreiburg/qlever \
  -c "cd /data && IndexBuilderMain \
    -f qlever-indices/olympics/books.ttl \
    -f qlever-data/movies.nq \
    -f qlever-data/movies-production.nq \
    -f qlever-data/movies-ratings.nq \
    -i unified"

# Start unified server
docker run --rm -it -v "$(pwd)":/data -p 7001:7001 --entrypoint bash adfreiburg/qlever \
  -c "cd /data && ServerMain -i unified -p 7001"
```

**Benefits:** Cross-dataset queries, one server to manage, mixed format support.

### Individual Datasets (Alternative)

#### Movies Only
```bash
./load_movies.sh
```

#### Books Only
```bash
docker run --rm -it -v "$(pwd)":/data -p 7002:7002 --entrypoint bash adfreiburg/qlever \
  -c "cd /data/qlever-indices/olympics && ServerMain -i books -p 7002"
```

See `UNIFIED_INDEX.md` for complete unified index documentation.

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

### Python Scripts

#### Movies Dataset Demo
Use the included `movies_demo.py` script to explore the movies dataset:

```bash
# Install dependencies
pip install SPARQLWrapper pandas

# Run the movies demo (requires Qlever server running)
python movies_demo.py
```

This script demonstrates:
- Basic SPARQL queries for movies, directors, and genres
- Typed queries with proper data type handling
- DataFrame queries for analysis
- Raw SPARQL result processing

#### Books Dataset
Use the included `query_qlever.py` script for the books dataset:

```bash
# Run the basic query example
python query_qlever.py
```

The script demonstrates a clean SPARQL query to retrieve books and their titles from your Qlever database.

### Direct HTTP Queries

You can query both datasets directly via HTTP:

```bash
# Query movies dataset
curl -Gs http://localhost:7001 --data-urlencode "query=SELECT * WHERE { ?s ?p ?o } LIMIT 10"

# Query books dataset
curl -Gs http://localhost:7002 --data-urlencode "query=SELECT * WHERE { ?s ?p ?o } LIMIT 10"
```
