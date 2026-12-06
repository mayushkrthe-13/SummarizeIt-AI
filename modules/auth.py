import hashlib
import os
import secrets
from datetime import datetime
from pymongo import MongoClient
from pymongo.errors import PyMongoError
import streamlit as st

MAX_HISTORY_ITEMS = 10
_CLIENT = None


def _get_mongo_uri() -> str:
    uri = os.getenv("MONGO_URI", "").strip()
    if not uri:
        try:
            uri = str(st.secrets.get("MONGO_URI", "")).strip()
        except Exception:
            uri = ""
    return uri


def _get_users_collection():
    global _CLIENT
    uri = _get_mongo_uri()
    if not uri:
        raise RuntimeError(
            "MONGO_URI set nahi hai. Environment variable ya Streamlit Secrets mein MONGO_URI add karein."
        )
    if _CLIENT is None:
        _CLIENT = MongoClient(uri, serverSelectionTimeoutMS=15000)
    db = _CLIENT["summarizeit_ai"]
    return db["users"]


def _hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return f"{salt}${digest}"


def _verify_password(password: str, stored_value: str) -> bool:
    if "$" not in stored_value:
        return False
    salt, expected_digest = stored_value.split("$", 1)
    actual_digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    return secrets.compare_digest(actual_digest, expected_digest)


def load_data() -> dict:
    """Sabhi users ka dict return karta hai (existing app structure ke saath compatible)."""
    try:
        col = _get_users_collection()
        users_dict = {}
        for doc in col.find({}, {"_id": 0}):
            uname = doc.get("username")
            if uname:
                users_dict[uname] = {
                    "password_hash": doc.get("password_hash", ""),
                    "history": doc.get("history", [])[:MAX_HISTORY_ITEMS],
                }
        return {"users": users_dict}
    except PyMongoError as e:
        st.error(f"Database read error: {e}")
        return {"users": {}}


def save_data(data: dict):
    """Data dict ko MongoDB users collection mein sync karta hai."""
    col = _get_users_collection()
    users = data.get("users", {})
    for uname, info in users.items():
        col.update_one(
            {"username": uname},
            {
                "$set": {
                    "username": uname,
                    "password_hash": info.get("password_hash", ""),
                    "history": info.get("history", [])[:MAX_HISTORY_ITEMS],
                }
            },
            upsert=True,
        )


def register_user(username: str, password: str) -> tuple[bool, str]:
    clean_user = (username or "").strip()
    if not clean_user or not password:
        return False, "Username aur password dono zaroori hain."
    if len(clean_user) < 3:
        return False, "Username kam se kam 3 characters ka hona chahiye."
    if len(password) < 4:
        return False, "Password kam se kam 4 characters ka hona chahiye."

    try:
        col = _get_users_collection()
        if col.find_one({"username": clean_user}):
            return False, "Yeh username pehle se exist karta hai."

        col.insert_one(
            {
                "username": clean_user,
                "password_hash": _hash_password(password),
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "history": [],
            }
        )
        return True, "Account successfully create ho gaya!"
    except PyMongoError as e:
        return False, f"Database error: {e}"


def authenticate_user(username: str, password: str) -> tuple[bool, str]:
    clean_user = (username or "").strip()
    if not clean_user or not password:
        return False, "Please username aur password daalein."

    try:
        col = _get_users_collection()
        user_doc = col.find_one({"username": clean_user})
        if not user_doc:
            return False, "User nahi mila. Pehle Sign Up karein."
        if not _verify_password(password, user_doc.get("password_hash", "")):
            return False, "Galat password."
        return True, f"Welcome back, {clean_user}!"
    except PyMongoError as e:
        return False, f"Database connection error: {e}"


def get_user_history(username: str) -> list:
    if not username or username == "Guest":
        return []
    try:
        col = _get_users_collection()
        doc = col.find_one({"username": username}, {"history": 1, "_id": 0})
        if not doc:
            return []
        return doc.get("history", [])[:MAX_HISTORY_ITEMS]
    except PyMongoError:
        return []


def add_to_user_history(
    username: str,
    pdf_name: str,
    style: str,
    length: str,
    model_used: str,
    summary_text: str,
):
    if not username or username == "Guest":
        return
    try:
        col = _get_users_collection()
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "pdf_name": pdf_name,
            "style": style,
            "length": length,
            "model_used": model_used,
            "summary": summary_text,
        }
        doc = col.find_one({"username": username}, {"history": 1})
        existing = (doc or {}).get("history", [])
        updated = [entry] + existing
        updated = updated[:MAX_HISTORY_ITEMS]
        col.update_one({"username": username}, {"$set": {"history": updated}}, upsert=True)
    except PyMongoError as e:
        st.warning(f"History save nahi ho saki: {e}")


def delete_selected_history(username: str, indices_to_delete: list[int]):
    if not username or username == "Guest" or not indices_to_delete:
        return
    try:
        col = _get_users_collection()
        doc = col.find_one({"username": username}, {"history": 1})
        history = (doc or {}).get("history", [])
        remove_set = set(indices_to_delete)
        remaining = [item for idx, item in enumerate(history) if idx not in remove_set]
        col.update_one({"username": username}, {"$set": {"history": remaining}})
    except PyMongoError as e:
        st.warning(f"Delete error: {e}")


def clear_all_history(username: str):
    if not username or username == "Guest":
        return
    try:
        col = _get_users_collection()
        col.update_one({"username": username}, {"$set": {"history": []}})
    except PyMongoError as e:
        st.warning(f"Clear error: {e}")


def logout_user():
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.is_guest = False
    st.session_state.active_page = "Summarizer"
    st.session_state.last_result = None
    st.session_state.show_qa_box = False
    st.session_state.qa_answer = None