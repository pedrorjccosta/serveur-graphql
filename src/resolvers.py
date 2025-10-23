from ariadne import QueryType, ObjectType
from .db import neo4j

# ---------- helpers de mapeamento ----------

def map_person(rec):
    p = rec["p"]
    return {
        "id": rec.get("id") or rec.get("pid") or p.element_id,  # fallback
        "legacyId": p.get("id"),
        "name": p.get("name"),
        "firstname": p.get("firstname"),
        "lastname": p.get("lastname"),
        "birth": p.get("birth"),
        "death": p.get("death"),
        "birthplace": p.get("birthplace"),
        "deathplace": p.get("deathplace"),
    }

def map_place(rec):
    pl = rec["pl"]
    return {"id": rec.get("id") or pl.element_id, "name": pl.get("name")}

def map_year(rec):
    y = rec["y"]
    return {"id": rec.get("id") or y.element_id, "year": y.get("year")}

# ---------- root types ----------

query = QueryType()
person_t = ObjectType("Person")
place_t = ObjectType("Place")
year_t  = ObjectType("Year")

# ===== Query: Person =====

@query.field("person")
def resolve_person(*_, id):
    rows = neo4j.query("""
        MATCH (p:Person)
        WHERE elementId(p) = $id
        RETURN p AS p, elementId(p) AS id
    """, {"id": id})
    return map_person(rows[0]) if rows else None

@query.field("personByLegacyId")
def resolve_person_by_legacy_id(*_, legacyId):
    rows = neo4j.query("""
        MATCH (p:Person {id: $legacyId})
        RETURN p AS p, elementId(p) AS id
        LIMIT 1
    """, {"legacyId": legacyId})
    return map_person(rows[0]) if rows else None

@query.field("persons")
def resolve_persons(*_, limit=50, skip=0, q=None):
    if q:
        rows = neo4j.query("""
            MATCH (p:Person)
            WHERE
              toLower(coalesce(p.firstname,'')) CONTAINS toLower($q)
              OR toLower(coalesce(p.lastname,'')) CONTAINS toLower($q)
              OR toLower(coalesce(p.name,'')) CONTAINS toLower($q)
            RETURN p AS p, elementId(p) AS id
            ORDER BY p.lastname, p.firstname
            SKIP $skip LIMIT $limit
        """, {"q": q, "skip": skip, "limit": limit})
    else:
        rows = neo4j.query("""
            MATCH (p:Person)
            RETURN p AS p, elementId(p) AS id
            ORDER BY p.lastname, p.firstname
            SKIP $skip LIMIT $limit
        """, {"skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

# ===== Query: Place =====

@query.field("place")
def resolve_place(*_, id):
    rows = neo4j.query("""
        MATCH (pl:Place)
        WHERE elementId(pl) = $id
        RETURN pl AS pl, elementId(pl) AS id
    """, {"id": id})
    return map_place(rows[0]) if rows else None

@query.field("places")
def resolve_places(*_, limit=50, skip=0, q=None):
    if q:
        rows = neo4j.query("""
            MATCH (pl:Place)
            WHERE toLower(coalesce(pl.name,'')) CONTAINS toLower($q)
            RETURN pl AS pl, elementId(pl) AS id
            ORDER BY pl.name
            SKIP $skip LIMIT $limit
        """, {"q": q, "skip": skip, "limit": limit})
    else:
        rows = neo4j.query("""
            MATCH (pl:Place)
            RETURN pl AS pl, elementId(pl) AS id
            ORDER BY pl.name
            SKIP $skip LIMIT $limit
        """, {"skip": skip, "limit": limit})
    return [map_place(r) for r in rows]

# ===== Query: Year =====

@query.field("year")
def resolve_year(*_, id):
    rows = neo4j.query("""
        MATCH (y:Year)
        WHERE elementId(y) = $id
        RETURN y AS y, elementId(y) AS id
    """, {"id": id})
    return map_year(rows[0]) if rows else None

@query.field("years")
def resolve_years(*_, limit=50, skip=0, from_=None, to=None):
    params = {"skip": skip, "limit": limit}
    if from_ is not None and to is not None:
        cypher = """
            MATCH (y:Year)
            WHERE y.year >= $from AND y.year <= $to
            RETURN y AS y, elementId(y) AS id
            ORDER BY y.year
            SKIP $skip LIMIT $limit
        """
        params |= {"from": from_, "to": to}
    else:
        cypher = """
            MATCH (y:Year)
            RETURN y AS y, elementId(y) AS id
            ORDER BY y.year
            SKIP $skip LIMIT $limit
        """
    rows = neo4j.query(cypher, params)
    return [map_year(r) for r in rows]

# ---------- resolvers de campos (Person) ----------

@person_t.field("bornInYear")
def person_born_in_year(person, *_):
    rows = neo4j.query("""
        MATCH (p:Person)-[:BORN_IN]->(y:Year)
        WHERE elementId(p) = $id
        RETURN y AS y, elementId(y) AS id
        LIMIT 1
    """, {"id": person["id"]})
    return map_year(rows[0]) if rows else None

@person_t.field("diedInYear")
def person_died_in_year(person, *_):
    rows = neo4j.query("""
        MATCH (p:Person)-[:DEAD_IN]->(y:Year)
        WHERE elementId(p) = $id
        RETURN y AS y, elementId(y) AS id
        LIMIT 1
    """, {"id": person["id"]})
    return map_year(rows[0]) if rows else None

@person_t.field("bornAt")
def person_born_at(person, *_):
    rows = neo4j.query("""
        MATCH (p:Person)-[:BORN_AT]->(pl:Place)
        WHERE elementId(p) = $id
        RETURN pl AS pl, elementId(pl) AS id
        LIMIT 1
    """, {"id": person["id"]})
    return map_place(rows[0]) if rows else None

@person_t.field("diedAt")
def person_died_at(person, *_):
    rows = neo4j.query("""
        MATCH (p:Person)-[:DEAD_AT]->(pl:Place)
        WHERE elementId(p) = $id
        RETURN pl AS pl, elementId(pl) AS id
        LIMIT 1
    """, {"id": person["id"]})
    return map_place(rows[0]) if rows else None

@person_t.field("parents")
def person_parents(person, *_, limit=20, skip=0):
    rows = neo4j.query("""
        MATCH (c:Person)-[:IS_CHILD]->(par:Person)
        WHERE elementId(c) = $id
        RETURN par AS p, elementId(par) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": person["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

@person_t.field("father")
def person_father(person, *_, limit=2):
    rows = neo4j.query("""
        MATCH (dad:Person)-[:IS_FATHER]->(child:Person)
        WHERE elementId(child) = $id
        RETURN dad AS p, elementId(dad) AS id
        LIMIT $limit
    """, {"id": person["id"], "limit": limit})
    return [map_person(r) for r in rows]

@person_t.field("mother")
def person_mother(person, *_, limit=2):
    rows = neo4j.query("""
        MATCH (mom:Person)-[:IS_MOTHER]->(child:Person)
        WHERE elementId(child) = $id
        RETURN mom AS p, elementId(mom) AS id
        LIMIT $limit
    """, {"id": person["id"], "limit": limit})
    return [map_person(r) for r in rows]

@person_t.field("children")
def person_children(person, *_, limit=50, skip=0):
    rows = neo4j.query("""
        MATCH (p:Person)-[:IS_FATHER|:IS_MOTHER]->(c:Person)
        WHERE elementId(p) = $id
        RETURN c AS p, elementId(c) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": person["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

@person_t.field("spouses")
def person_spouses(person, *_, limit=20, skip=0):
    rows = neo4j.query("""
        MATCH (p:Person)-[:IS_SPOUSE]-(s:Person)
        WHERE elementId(p) = $id
        RETURN s AS p, elementId(s) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": person["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

# ---------- resolvers de campos (Place) ----------

@place_t.field("bornHere")
def place_born_here(place, *_, limit=50, skip=0):
    rows = neo4j.query("""
        MATCH (pers:Person)-[:BORN_AT]->(pl:Place)
        WHERE elementId(pl) = $id
        RETURN pers AS p, elementId(pers) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": place["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

@place_t.field("diedHere")
def place_died_here(place, *_, limit=50, skip=0):
    rows = neo4j.query("""
        MATCH (pers:Person)-[:DEAD_AT]->(pl:Place)
        WHERE elementId(pl) = $id
        RETURN pers AS p, elementId(pers) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": place["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

# ---------- resolvers de campos (Year) ----------

@year_t.field("births")
def year_births(year, *_, limit=50, skip=0):
    rows = neo4j.query("""
        MATCH (pers:Person)-[:BORN_IN]->(y:Year)
        WHERE elementId(y) = $id
        RETURN pers AS p, elementId(pers) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": year["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

@year_t.field("deaths")
def year_deaths(year, *_, limit=50, skip=0):
    rows = neo4j.query("""
        MATCH (pers:Person)-[:DEAD_IN]->(y:Year)
        WHERE elementId(y) = $id
        RETURN pers AS p, elementId(pers) AS id
        ORDER BY p.lastname, p.firstname
        SKIP $skip LIMIT $limit
    """, {"id": year["id"], "skip": skip, "limit": limit})
    return [map_person(r) for r in rows]

# ---------- export ----------

type_defs_bindings = [query, person_t, place_t, year_t]
