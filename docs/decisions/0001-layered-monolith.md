# ADR 0001: Layered monolith

Status: accepted. A typed FastAPI layered monolith keeps deployment and transactions simple while preserving route/service/persistence boundaries. Distributed workers are deferred until durability or scale requires them.
