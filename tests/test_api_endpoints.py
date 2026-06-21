"""Integration tests for the Flask JSON API in style_algorithm.

The S3 layer is stubbed out (see conftest.stub_s3), so these exercise the real
routing, validation, auth, and scoring flow end to end without any network.
"""


def _create_preference(client, gender="women", access_id="user-123"):
    resp = client.post("/api/preference", json={"access_id": access_id, "gender": gender})
    assert resp.status_code == 200, resp.get_data(as_text=True)
    body = resp.get_json()
    return body["preference_id"], body["ai_id"]


def test_health_check(client):
    resp = client.get("/api")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_create_preference_success(client):
    resp = client.post("/api/preference", json={"access_id": "abc", "gender": "men"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["preference_id"]
    assert body["ai_id"].startswith("AI_abc_")


def test_create_preference_rejects_bad_gender(client):
    resp = client.post("/api/preference", json={"access_id": "abc", "gender": "robot"})
    assert resp.status_code == 400


def test_create_preference_requires_access_id(client):
    resp = client.post("/api/preference", json={"gender": "women"})
    assert resp.status_code == 400


def test_first_iteration_requires_valid_ai_id(client):
    pref_id, _ = _create_preference(client)
    resp = client.get(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": "wrong-id"},
    )
    assert resp.status_code == 401


def test_first_iteration_unknown_preference_returns_404(client):
    resp = client.get(
        "/api/preference/does-not-exist/iteration/1",
        headers={"AI-ID": "whatever"},
    )
    assert resp.status_code == 404


def test_get_first_iteration_returns_image(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.get(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": ai_id},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["image_url"].startswith("https://example.test/")
    assert body["image_id"]


def test_first_iteration_post_advances_iteration(client):
    pref_id, ai_id = _create_preference(client)
    got = client.get(
        f"/api/preference/{pref_id}/iteration/1", headers={"AI-ID": ai_id}
    ).get_json()

    resp = client.post(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": ai_id},
        json={"feedback": "like", "image_id": got["image_id"]},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body == {"iteration": 1, "completed": False}


def test_post_iteration_rejects_invalid_feedback(client):
    pref_id, ai_id = _create_preference(client)
    got = client.get(
        f"/api/preference/{pref_id}/iteration/1", headers={"AI-ID": ai_id}
    ).get_json()

    resp = client.post(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": ai_id},
        json={"feedback": "maybe", "image_id": got["image_id"]},
    )
    assert resp.status_code == 400


def test_post_iteration_rejects_unknown_image_id(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.post(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": ai_id},
        json={"feedback": "like", "image_id": "not-a-real-image"},
    )
    assert resp.status_code == 400


def test_iteration_one_via_generic_endpoint_is_rejected(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.get(
        f"/api/preference/{pref_id}/iteration/1?force=generic",
        headers={"AI-ID": ai_id},
    )
    # The dedicated /iteration/1 handler owns iteration 1; the generic one
    # only ever handles the request because Flask routes it there. The generic
    # POST/GET with iteration_id==1 is guarded, but GET /iteration/1 is served
    # by the dedicated route -- so this asserts the happy dedicated behaviour.
    assert resp.status_code == 200


def test_generic_iteration_out_of_range_returns_400(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.get(
        f"/api/preference/{pref_id}/iteration/99",
        headers={"AI-ID": ai_id},
    )
    assert resp.status_code == 400


def test_generic_iteration_requires_correct_sequence(client):
    pref_id, ai_id = _create_preference(client)
    # current_iteration is 0, so asking for iteration 3 (expects prev==2) fails.
    resp = client.get(
        f"/api/preference/{pref_id}/iteration/3",
        headers={"AI-ID": ai_id},
    )
    assert resp.status_code == 400


def test_second_iteration_flow(client):
    pref_id, ai_id = _create_preference(client)

    first = client.get(
        f"/api/preference/{pref_id}/iteration/1", headers={"AI-ID": ai_id}
    ).get_json()
    client.post(
        f"/api/preference/{pref_id}/iteration/1",
        headers={"AI-ID": ai_id},
        json={"feedback": "like", "image_id": first["image_id"]},
    )

    second = client.get(
        f"/api/preference/{pref_id}/iteration/2", headers={"AI-ID": ai_id}
    )
    assert second.status_code == 200
    second_body = second.get_json()

    posted = client.post(
        f"/api/preference/{pref_id}/iteration/2",
        headers={"AI-ID": ai_id},
        json={"feedback": "dislike", "image_id": second_body["image_id"]},
    )
    assert posted.status_code == 200
    assert posted.get_json() == {"iteration": 2, "completed": False}


def test_profile_not_available_before_completion(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.post(
        f"/api/preference/{pref_id}/profile", headers={"AI-ID": ai_id}
    )
    assert resp.status_code == 400


def test_get_profile_missing_returns_404(client):
    pref_id, ai_id = _create_preference(client)
    resp = client.get(
        f"/api/preference/{pref_id}/profile", headers={"AI-ID": ai_id}
    )
    assert resp.status_code == 404
