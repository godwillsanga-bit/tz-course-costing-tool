import base64
import io
import pandas as pd
import requests
import streamlit as st

def _gh_headers():
    token = st.secrets.get("GITHUB_TOKEN", "")
    return {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"} if token else {}

def load_from_github_or_default(repo_path: str, fallback_fn) -> pd.DataFrame:
    repo = st.secrets.get("GITHUB_REPO", "godwillsanga-bit/tz-course-costing-tool")
    url = f"https://github.com{repo}/contents/{repo_path}"
    try:
        r = requests.get(url, headers=_gh_headers(), timeout=5)
        if r.status_code == 200:
            raw_csv = base64.b64decode(r.json()["content"]).decode("utf-8")
            return pd.read_csv(io.StringIO(raw_csv))
    except Exception:
        pass
    return fallback_fn()

def save_df_to_github(df: pd.DataFrame, repo_path: str, commit_msg: str) -> bool:
    repo = st.secrets.get("GITHUB_REPO", "")
    headers = _gh_headers()
    if not repo or not headers:
        return False
    url = f"https://github.com{repo}/contents/{repo_path}"
    sha = None
    get_r = requests.get(url, headers=headers, timeout=5)
    if get_r.status_code == 200:
        sha = get_r.json().get("sha")
    b64_content = base64.b64encode(df.to_csv(index=False).encode("utf-8")).decode("utf-8")
    payload = {"message": commit_msg, "content": b64_content}
    if sha:
        payload["sha"] = sha
    put_r = requests.put(url, headers=headers, json=payload, timeout=8)
    return put_r.status_code in (200, 201)
