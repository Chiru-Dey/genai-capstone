# system1_manager/tools/schemas.py
from pydantic import BaseModel, Field
from typing import List, Literal

# --- Base Tool Output Schema ---

class ToolOutput(BaseModel):
    status: Literal["success", "error"]
    error_message: str | None = None

# --- Inventory Tool Schemas ---

class InventoryData(BaseModel):
    units: int = Field(..., description="The number of units available.")
    location: str = Field(..., description="The location of the inventory.")

class GetInventoryLevelsOutput(ToolOutput):
    data: InventoryData | None = None

# --- Routing Tool Schemas ---

class RouteData(BaseModel):
    distance_km: float = Field(..., description="The total distance of the route in kilometers.")
    estimated_time_hours: float = Field(..., description="The estimated travel time in hours.")
    waypoints: List[str] = Field(..., description="A list of waypoints from origin to destination.")

class FindOptimalRouteOutput(ToolOutput):
    data: RouteData | None = None