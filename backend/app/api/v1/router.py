from fastapi import APIRouter

from app.api.v1 import admin, auth, catalog, configurator, health, me, orders, shop
from app.security.ratelimit import rate_limit

# a wide limit on everything, tighter ones sit on auth, search, checkout and saves
api_router = APIRouter(dependencies=[rate_limit("api")])
for module in (health, auth, me, catalog, shop, configurator, orders, admin):
    api_router.include_router(module.router)
