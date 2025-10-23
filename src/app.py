from fastapi import FastAPI, Request
from ariadne import make_executable_schema, load_schema_from_path
from ariadne.asgi import GraphQL
from loguru import logger

from .resolvers import type_defs_bindings
from .db import neo4j

type_defs = load_schema_from_path("schema.graphql")
schema = make_executable_schema(type_defs, *type_defs_bindings)

app = FastAPI(title="Serveur GraphQL (Neo4j)")

@app.on_event("startup")
def on_startup():
    logger.info("Starting GraphQL server…")

@app.on_event("shutdown")
def on_shutdown():
    logger.info("Closing Neo4j driver…")
    neo4j.close()

graphql_app = GraphQL(schema, debug=True)

@app.api_route("/graphql", methods=["GET", "POST"])
async def graphql(request: Request):
    return await graphql_app.handle_request(request)
