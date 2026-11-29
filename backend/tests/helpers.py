def make_user(c, name="J", topics=None):
    """Creates a guest learner and signs the test client in as them."""
    body = {"name": name}
    if topics is not None:
        body["topics"] = topics
    data = c.post("/users", json=body).json()
    c.headers["Authorization"] = f"Bearer {data['token']}"
    return data["id"]
