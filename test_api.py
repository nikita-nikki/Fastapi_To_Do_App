"""
Comprehensive test script for the FastAPI To-Do App.
Tests all endpoints: registration, login, CRUD, search, pagination, sharing, admin.
"""
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"
results = []


def req(method, path, data=None, token=None):
    """Helper to make HTTP requests."""
    url = f"{BASE}{path}"
    body = json.dumps(data).encode() if data else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        resp = urllib.request.urlopen(r)
        code = resp.status
        text = resp.read().decode()
        return code, json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        code = e.code
        text = e.read().decode()
        return code, json.loads(text) if text else {}


def test(name, passed):
    status = "PASS" if passed else "FAIL"
    results.append((name, status))
    print(f"  [{status}] {name}")


print("=" * 60)
print("  FASTAPI TO-DO APP - ENDPOINT TESTS")
print("=" * 60)

# ── 1. Register Users ──────────────────────────────────────
print("\n--- User Registration ---")

code, user1 = req("POST", "/api/users/register", {
    "username": "alice", "email": "alice@test.com", "password": "pass123"
})
test("Register alice", code == 201 and user1["username"] == "alice")

code, user2 = req("POST", "/api/users/register", {
    "username": "bob", "email": "bob@test.com", "password": "pass456"
})
test("Register bob", code == 201 and user2["username"] == "bob")

# Duplicate username
code, _ = req("POST", "/api/users/register", {
    "username": "alice", "email": "alice2@test.com", "password": "pass123"
})
test("Duplicate username rejected", code == 400)

# Duplicate email
code, _ = req("POST", "/api/users/register", {
    "username": "alice2", "email": "alice@test.com", "password": "pass123"
})
test("Duplicate email rejected", code == 400)


# ── 2. Login ───────────────────────────────────────────────
print("\n--- Login ---")

code, tok1 = req("POST", "/api/users/login", {"username": "alice", "password": "pass123"})
test("Login alice", code == 200 and "access_token" in tok1)
alice_token = tok1.get("access_token")

code, tok2 = req("POST", "/api/users/login", {"username": "bob", "password": "pass456"})
test("Login bob", code == 200 and "access_token" in tok2)
bob_token = tok2.get("access_token")

code, adm = req("POST", "/api/users/login", {"username": "admin", "password": "admin123"})
test("Login admin", code == 200 and "access_token" in adm)
admin_token = adm.get("access_token")

code, _ = req("POST", "/api/users/login", {"username": "alice", "password": "wrong"})
test("Wrong password rejected", code == 401)


# ── 3. Get Profile ─────────────────────────────────────────
print("\n--- User Profile ---")

code, me = req("GET", "/api/users/me", token=alice_token)
test("Get alice profile", code == 200 and me["username"] == "alice" and me["role"] == "user")


# ── 4. Search Users ────────────────────────────────────────
print("\n--- User Search ---")

code, found = req("GET", "/api/users/search?q=bob", token=alice_token)
test("Search for bob", code == 200 and len(found) == 1 and found[0]["username"] == "bob")

code, found = req("GET", "/api/users/search?q=admin", token=alice_token)
test("Admin excluded from search", code == 200 and len(found) == 0)

code, found = req("GET", "/api/users/search?q=alice", token=alice_token)
test("Self excluded from search", code == 200 and len(found) == 0)


# ── 5. Create ToDos ────────────────────────────────────────
print("\n--- Create ToDos ---")

code, todo1 = req("POST", "/api/todos/", {"title": "Buy groceries", "description": "Milk, eggs, bread"}, alice_token)
test("Create todo 1", code == 201 and todo1["title"] == "Buy groceries")

code, todo2 = req("POST", "/api/todos/", {"title": "Clean house"}, alice_token)
test("Create todo 2", code == 201)

code, todo3 = req("POST", "/api/todos/", {"title": "Buy gifts", "description": "Birthday party"}, alice_token)
test("Create todo 3", code == 201)

# Admin can't create
code, _ = req("POST", "/api/todos/", {"title": "Admin task"}, admin_token)
test("Admin blocked from creating todo", code == 403)


# ── 6. List ToDos (Paginated) ──────────────────────────────
print("\n--- Pagination ---")

code, page = req("GET", "/api/todos/?page=1&size=2", token=alice_token)
test("Page 1 size 2", code == 200 and len(page["items"]) == 2 and page["total"] == 3 and page["pages"] == 2)

code, page2 = req("GET", "/api/todos/?page=2&size=2", token=alice_token)
test("Page 2 size 2", code == 200 and len(page2["items"]) == 1)


# ── 7. Search ToDos ────────────────────────────────────────
print("\n--- ToDo Search ---")

code, sr = req("GET", "/api/todos/search?q=Buy", token=alice_token)
test("Search 'Buy' returns 2", code == 200 and sr["total"] == 2)

code, sr = req("GET", "/api/todos/search?q=Clean", token=alice_token)
test("Search 'Clean' returns 1", code == 200 and sr["total"] == 1)


# ── 8. Get Single ToDo ─────────────────────────────────────
print("\n--- Get Single ToDo ---")

code, got = req("GET", f"/api/todos/{todo1['id']}", token=alice_token)
test("Get own todo", code == 200 and got["title"] == "Buy groceries")

code, _ = req("GET", f"/api/todos/{todo1['id']}", token=bob_token)
test("Access denied for other user", code == 403)


# ── 9. Update ToDo ─────────────────────────────────────────
print("\n--- Update ToDo ---")

code, updated = req("PUT", f"/api/todos/{todo1['id']}", {"completed": True}, alice_token)
test("Mark as completed", code == 200 and updated["completed"] == True)

code, _ = req("PUT", f"/api/todos/{todo1['id']}", {"title": "Hacked"}, bob_token)
test("Non-owner can't update", code == 403)


# ── 10. Share ToDo ─────────────────────────────────────────
print("\n--- Sharing ---")

code, shared = req("POST", f"/api/todos/{todo1['id']}/share", {"user_ids": [user2["id"]]}, alice_token)
test("Share with bob", code == 200 and len(shared["shared_with"]) == 1)

code, got = req("GET", f"/api/todos/{todo1['id']}", token=bob_token)
test("Bob can now access shared todo", code == 200 and got["title"] == "Buy groceries")

code, shared_list = req("GET", "/api/todos/shared-with-me", token=bob_token)
test("Bob sees shared todos", code == 200 and len(shared_list) >= 1)

# Can't share with yourself
code, _ = req("POST", f"/api/todos/{todo2['id']}/share", {"user_ids": [user1["id"]]}, alice_token)
test("Can't share with yourself", code == 400)

# Unshare
code, unshared = req("DELETE", f"/api/todos/{todo1['id']}/share/{user2['id']}", token=alice_token)
test("Unshare from bob", code == 200 and len(unshared["shared_with"]) == 0)

code, _ = req("GET", f"/api/todos/{todo1['id']}", token=bob_token)
test("Bob can no longer access", code == 403)


# ── 11. Delete ToDo (Owner) ────────────────────────────────
print("\n--- Delete ToDo ---")

code, _ = req("DELETE", f"/api/todos/{todo3['id']}", token=bob_token)
test("Non-owner can't delete", code == 403)

code, _ = req("DELETE", f"/api/todos/{todo3['id']}", token=alice_token)
test("Owner deletes todo", code == 204)


# ── 12. Admin Operations ───────────────────────────────────
print("\n--- Admin Operations ---")

# Register a user to delete
code, victim = req("POST", "/api/users/register", {
    "username": "victim", "email": "victim@test.com", "password": "pass789"
})

# Admin deletes a todo
code, _ = req("DELETE", f"/api/admin/todos/{todo2['id']}", token=admin_token)
test("Admin deletes any todo", code == 204)

# Admin deletes a user
code, _ = req("DELETE", f"/api/admin/users/{victim['id']}", token=admin_token)
test("Admin deletes user", code == 204)

# Non-admin can't use admin endpoints
code, _ = req("DELETE", f"/api/admin/users/{user2['id']}", token=alice_token)
test("Non-admin rejected from admin endpoint", code == 403)


# ── Summary ─────────────────────────────────────────────────
print("\n" + "=" * 60)
passed = sum(1 for _, s in results if s == "PASS")
failed = sum(1 for _, s in results if s == "FAIL")
print(f"  RESULTS: {passed} passed, {failed} failed, {len(results)} total")
if failed:
    print("\n  FAILURES:")
    for name, s in results:
        if s == "FAIL":
            print(f"    - {name}")
print("=" * 60)
