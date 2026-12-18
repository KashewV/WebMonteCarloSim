# this is the "test/saved_simulations_test.py" file...


def save(client, name="My simulation", inputs="vol_eur=33&hedge_eur=50"):
    return client.post("/simulations", data={"name": name, "inputs": inputs}, follow_redirects=True)


def test_login_is_required(client, sheet):
    assert client.get("/simulations").location == "/"
    save(client)
    assert len(sheet.rows) == 1  # only the header


def test_save_and_list(login, sheet):
    page = save(login("a@example.com"), name="Half hedged").data
    assert b"Simulation saved." in page
    assert b"Half hedged" in page
    assert sheet.get_all_records()[0]["user_email"] == "a@example.com"


def test_reopening_gives_the_same_results(login, sheet):
    client = login("a@example.com")
    save(client)
    saved_inputs = sheet.get_all_records()[0]["inputs"]

    def results_table(query):
        return client.get(f"/simulate?{query}").data.split(b"<table")[1]

    assert results_table(saved_inputs) == results_table("vol_eur=33&hedge_eur=50")


def test_invalid_simulation_is_not_saved(login, sheet):
    save(login("a@example.com"), inputs="vol_eur=abc")
    assert len(sheet.rows) == 1


def test_names_are_shown_as_text_not_html(login):
    page = save(login("a@example.com"), name="<script>alert(1)</script>").data
    assert b"<script>alert" not in page


def test_delete(login, sheet):
    client = login("a@example.com")
    save(client)
    client.post("/simulations/1/delete")
    assert len(sheet.rows) == 1


def test_users_cannot_see_or_delete_each_others_simulations(login, sheet):
    save(login("a@example.com"), name="Private plan")
    other_user = login("b@example.com")

    assert b"Private plan" not in other_user.get("/simulations").data
    other_user.post("/simulations/1/delete")
    assert len(sheet.rows) == 2  # still there


def test_logout(login):
    client = login("a@example.com")
    client.post("/logout")
    assert client.get("/simulations").location == "/"
