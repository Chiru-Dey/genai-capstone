import json
import os
import firebase_admin
from firebase_admin import credentials, firestore

def get_firestore_client():
    if not firebase_admin._apps:
        raw = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
        if not raw:
            raise RuntimeError(
                "FIREBASE_SERVICE_ACCOUNT_JSON is not set. Paste the contents "
                "of your Firebase service account key JSON into this env var."
            )
        cred = credentials.Certificate(json.loads(raw))
        firebase_admin.initialize_app(cred)
    return firestore.client()