# system2_support/tools/firebase_logger.py
import time
from .firestore_client import get_firestore_client

class FirebaseReliefLogger:
    def __init__(self):
        self.name = "FirebaseReliefLogger"
        self.description = "Use this tool to log a new relief request from the public."

    def log_relief_request(self, location: str, need: str, count: int, contact: str) -> str:
        db = get_firestore_client()
        doc_ref = db.collection("relief_requests").document()
        doc_ref.set({
            "location": location,
            "need": need,
            "count": count,
            "contact": contact,
            "status": "pending",
            "timestamp": int(time.time()),
        })
        print(f"--- [Firebase Logger] Saved request {doc_ref.id} to Firestore ---")
        return f"Successfully logged request with ID: {doc_ref.id}"

firebase_log_toolset = FirebaseReliefLogger()