# system1_manager/tools/logistics_tools.py
import hashlib
from firebase_admin import firestore
from .schemas import (
    GetInventoryLevelsOutput,
    InventoryData,
    FindOptimalRouteOutput,
    RouteData,
)
from .firestore_client import get_firestore_client

# Seed values used only the very first time a resource is requested and no
# Firestore document exists for it yet.
_DEFAULT_SEED_UNITS = {
    "water": 10000,
    "food": 5000,
    "medical_supplies": 1500,
}

def get_inventory_levels(resource_type: str) -> GetInventoryLevelsOutput:
    """
    Checks the current inventory levels for a specified resource, backed by
    a real Firestore 'inventory' collection (auto-seeded on first use).

    Args:
        resource_type: The type of resource to check (e.g., 'water', 'food', 'medical_supplies').
    """
    print(f"--- Tool: Checking inventory for {resource_type} ---")
    db = get_firestore_client()
    doc_ref = db.collection("inventory").document(resource_type)
    snapshot = doc_ref.get()

    if not snapshot.exists:
        if resource_type not in _DEFAULT_SEED_UNITS:
            return GetInventoryLevelsOutput(
                status="error",
                error_message=f"Resource type '{resource_type}' not found.",
            )
        seed = {"units": _DEFAULT_SEED_UNITS[resource_type], "location": "main_warehouse"}
        doc_ref.set(seed)
        snapshot_data = seed
    else:
        snapshot_data = snapshot.to_dict()

    return GetInventoryLevelsOutput(status="success", data=InventoryData(**snapshot_data))


def decrement_inventory(resource_type: str, quantity: int, request_id: str | None = None) -> GetInventoryLevelsOutput:
    """
    Atomically decrements inventory after a dispatch is confirmed. Fails if
    there isn't enough stock, or if the originating relief request has been
    overridden (e.g. paused/cancelled) by a supervisor.

    Args:
        resource_type: The resource being dispatched (e.g., 'water').
        quantity: The number of units to remove from inventory.
        request_id: The Firestore ID of the originating relief request, if known.
    """
    db = get_firestore_client()

    if request_id:
        request_snapshot = db.collection("relief_requests").document(request_id).get()
        if request_snapshot.exists:
            status = request_snapshot.to_dict().get("status", "pending")
            if status != "pending":
                return GetInventoryLevelsOutput(
                    status="error",
                    error_message=f"Request '{request_id}' has been overridden (status: '{status}'). Dispatch halted.",
                )

    doc_ref = db.collection("inventory").document(resource_type)
    snapshot = doc_ref.get()

    if not snapshot.exists:
        return GetInventoryLevelsOutput(status="error", error_message=f"Resource type '{resource_type}' not found.")

    current_units = snapshot.to_dict().get("units", 0)
    if current_units < quantity:
        return GetInventoryLevelsOutput(
            status="error",
            error_message=f"Insufficient stock: requested {quantity}, only {current_units} available.",
        )

    doc_ref.update({"units": firestore.Increment(-quantity)})
    updated = doc_ref.get().to_dict()
    print(f"--- Tool: Decremented {quantity} units of {resource_type}; {updated['units']} remain ---")
    return GetInventoryLevelsOutput(status="success", data=InventoryData(**updated))


def confirm_dispatch(resource_type: str, quantity: int, destination: str, request_id: str | None = None) -> str:
    """
    Confirms final dispatch of a validated, inventory-decremented shipment
    and records it in Firestore. Refuses if the relief request has been
    overridden.

    Args:
        resource_type: The resource being dispatched.
        quantity: The number of units dispatched.
        destination: Where the shipment is going.
        request_id: The Firestore ID of the originating relief request, if known.
    """
    db = get_firestore_client()

    if request_id:
        request_ref = db.collection("relief_requests").document(request_id)
        request_snapshot = request_ref.get()
        if request_snapshot.exists:
            status = request_snapshot.to_dict().get("status", "pending")
            if status != "pending":
                return f"Dispatch refused: request '{request_id}' has been overridden (status: '{status}')."
            request_ref.update({"status": "dispatched"})

    print(f"--- Tool: Dispatched {quantity} units of {resource_type} to {destination} ---")
    return f"Successfully dispatched {quantity} units of {resource_type} to {destination}."


def find_optimal_route(origin: str, destination: str, vehicle: str) -> FindOptimalRouteOutput:
    """
    Calculates a route between an origin and a destination for a specific
    vehicle. NOTE: this is a deterministic simulation, not a real mapping
    API call (e.g. Google Maps) - that's a reasonable future upgrade but
    adds real cost/complexity beyond this project's current scope. The
    distance is derived from the actual location names, so different
    routes genuinely produce different (but reproducible) results, rather
    than one constant number for every request.

    Args:
        origin: The starting point of the route.
        destination: The destination point of the route.
        vehicle: The type of vehicle (e.g., 'truck', 'drone').
    """
    print(f"--- Tool: Calculating route from {origin} to {destination} for a {vehicle} ---")
    seed = f"{origin.lower()}->{destination.lower()}"
    digest = hashlib.sha256(seed.encode()).hexdigest()
    distance_km = 20 + (int(digest[:8], 16) % 280)
    speed_kmph = 70.0 if vehicle.lower() == "truck" else 110.0
    estimated_time_hours = round(distance_km / speed_kmph, 2)

    route_data = RouteData(
        distance_km=float(distance_km),
        estimated_time_hours=estimated_time_hours,
        waypoints=[origin, "waypoint_alpha", "waypoint_beta", destination],
    )
    return FindOptimalRouteOutput(status="success", data=route_data)