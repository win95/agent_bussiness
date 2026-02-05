Migration Specification: From Raw Cypher to pyneo4j-ogm in FastAPI

Project Goal / Objective
Migrate from direct Cypher queries (neo4j driver .run() / .execute_query()) to pyneo4j-ogm abstraction
Eliminate 80–95% of raw Cypher for CRUD, relationships, simple traversals
Keep raw Cypher only for advanced features (APOC, GDS, complex aggregations, full-text/vector search)
Keywords: async OGM, Cypher abstraction, reduce raw queries, Pythonic graph access

Preparation Phase
Audit codebase: Search for all raw Cypher usages (grep "run(", "execute_query", "session.run")
Classify queries: CRUD, MATCH + RETURN, relationship MERGE/CREATE, traversals, aggregations
Install dependencies: pip install pyneo4j-ogm neo4j
Keywords: codebase audit, grep Cypher, query classification
URL: PyPI page – https://pypi.org/project/pyneo4j-ogm/

Setup Central Database / Dependency Injection
Create global async driver + OGM instance (AsyncGraphDatabase.driver + OGM(driver))
Implement dependency: async def get_ogm_dep() → yield ogm
Use @asynccontextmanager for session management if needed
Keywords: async driver setup, dependency injection FastAPI, OGM initialization, bolt protocol
URL: Neo4j Python Driver async docs (reference) – https://neo4j.com/docs/python-manual/current/

Define Graph Models
Create folder models/graph/
Define NodeModel classes with Pydantic fields (index=True, unique=True)
Define relationships via RelationshipModel (direction OUT/IN, relation_type)
Use label if custom label needed
Keywords: NodeModel, RelationshipModel, Pydantic integration, index unique constraints
URL: PyPI project page (basic info) – https://pypi.org/project/pyneo4j-ogm/

Incremental Migration per Module/Service
Migrate CRUD operations first (create → .create(), find → .find_one() / .find_all())
Migrate relationships (connect/disconnect → .connect() / .disconnect(), .all())
Migrate filters/sorting/limit (filters={"field": {"$gt": value}}, .sort(), .limit())
Migrate traversals (depth=..., .find_all(filters=..., depth=2))
Keywords: incremental migration, CRUD mapping, relationship connect, traversal depth, Mongo-like filters
Branch strategy: feat/migrate-[module]-to-ogm

Hybrid Mode & Fallback Mechanism
In services: Use OGM for simple ops, fallback to raw session.run() for complex Cypher
Wrap raw queries in try/except or dedicated methods
Keywords: hybrid mode, fallback Cypher, session.run fallback

Testing & Validation
Write pytest-asyncio tests for each migrated function (mock OGM instances)
Use testcontainers-python + Neo4j Docker for integration tests
Profile queries: Check Neo4j Browser / query log for performance regression
Keywords: pytest-asyncio, testcontainers Neo4j, query profiling, consistency check
URL: Testcontainers Python – https://testcontainers.com/ (general)

Performance & Best Practices
Add indexes on frequently filtered fields (index=True in model)
Limit traversal depth to avoid explosion
Monitor connection pool (driver config)
Keywords: index optimization, depth limit, connection pool tuning

Cleanup & Refactoring Phase
Remove deprecated raw Cypher code after full coverage
Introduce Repository pattern (e.g., GraphUserRepository)
Update README / docs: "Graph Data Access – pyneo4j-ogm Guidelines"
Keywords: repository pattern, code cleanup, documentation update


Tools & References
Main library: pyneo4j-ogm (inspired by Beanie, async, Pydantic V2)
Related (for comparison): neomodel (sync OGM, more mature) – https://github.com/neo4j-contrib/neomodel
Neo4j Driver async: https://neo4j.com/docs/python-manual/current/
General Neo4j OGM concepts (Java version reference, useful for patterns): https://neo4j.com/docs/ogm-manual/current/