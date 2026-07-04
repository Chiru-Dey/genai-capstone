# system3_supervisor/tools/supervisor_tools.py
import time
from google.cloud.firestore_v1.base_query import FieldFilter
from .firestore_client import get_firestore_client

class DashboardReader:
    """Reads real operational data from Firestore to answer supervisor questions."""
    def __init__(self):
        self.name = "LogisticsDashboardReader"
        self.description = "Use this tool to get summaries of current logistics operations."

    def summarize_needs(self, zone: str) -> str:
        """Real summary of pending needs in a zone, from actual relief_requests
        in Firestore (matched on exact location text)."""
        db = get_firestore_client()
        query = (
            db.collection("relief_requests")
            .where("location", "==", zone)
            .where(filter=FieldFilter("status", "==", "pending"))
        )
        docs = list(query.stream())

        if not docs:
            return f"No pending requests found for zone '{zone}'."

        need_counts = {}
        for doc in docs:
            data = doc.to_dict()
            need = data.get("need", "unknown")
            need_counts[need] = need_counts.get(need, 0) + data.get("count", 1)

        breakdown = ", ".join(f"{v} units of {k}" for k, v in need_counts.items())
        return f"Zone '{zone}': {len(docs)} pending requests - {breakdown}."

    def check_anomalies(self) -> str:
        """Scans real Firestore data: low inventory and requests pending too long."""
        db = get_firestore_client()
        problems = []

        for doc in db.collection("inventory").stream():
            units = doc.to_dict().get("units", 0)
            if units < 100:
                problems.append(f"Low inventory: '{doc.id}' has only {units} units left.")

        cutoff = int(time.time()) - 3600
        pending_docs = db.collection("relief_requests").where(filter=FieldFilter("status", "==", "pending")).stream()
        stale_count = sum(1 for doc in pending_docs if doc.to_dict().get("timestamp", 0) < cutoff)
        if stale_count:
            problems.append(f"{stale_count} request(s) have been pending for over an hour.")

        return "No anomalies found." if not problems else " ".join(problems)


class OverrideTool:
    """Applies a real, persisted override to a specific relief request in Firestore."""
    def __init__(self):
        self.name = "ManualOverrideTool"
        self.description = "Use this tool to send a manual override command to a specific relief request."

    def send_override_command(self, command: str, target: str) -> str:
        """
        Applies an override (e.g. 'PAUSE', 'CANCEL', 'EXPEDITE') to a relief
        request, identified by the request ID returned when it was logged.
        """
        db = get_firestore_client()
        doc_ref = db.collection("relief_requests").document(target)
        snapshot = doc_ref.get()

        if not snapshot.exists:
            return f"No relief request found with ID '{target}'. Override not applied."

        doc_ref.update({
            "status": command.lower(),
            "override_note": f"Manually overridden by supervisor at {int(time.time())}",
        })
        print(f"--- [Override Tool] Applied '{command}' to request {target} ---")
        return f"Successfully applied override '{command}' to request '{target}'."


dashboard_toolset = DashboardReader()
override_toolset = OverrideTool()