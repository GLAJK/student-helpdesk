import io
from pathlib import Path

import pymupdf

HANDBOOK = Path(__file__).resolve().parents[1] / "data" / "handbook"


def upload(client, name, data: bytes, content_type="application/octet-stream"):
    return client.post("/documents", files={"file": (name, io.BytesIO(data), content_type)})


def assert_error_shape(response, status, code):
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"error"} and set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code


# ---- health ----
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


# ---- uploads: the good ones ----
def test_upload_markdown_keeps_sections(client):
    r = upload(client, "fees.md", (HANDBOOK / "registration_and_fees.md").read_bytes())
    assert r.status_code == 201
    chunks = client.get(f"/documents/{r.json()['id']}/chunks").json()
    assert {c["section"] for c in chunks} >= {"Drop and add", "Tuition fees"}
    assert all(c["characters"] <= 800 for c in chunks)


def test_upload_txt_detects_capital_headings(client):
    r = upload(client, "housing.txt", (HANDBOOK / "housing.txt").read_bytes())
    chunks = client.get(f"/documents/{r.json()['id']}/chunks").json()
    assert "Housing Rules" in {c["section"] for c in chunks}


def test_upload_pdf_keeps_pages(client):
    r = upload(client, "scholarships.pdf", (HANDBOOK / "scholarships.pdf").read_bytes())
    assert r.status_code == 201 and r.json()["pages"] == 2
    assert {c["page"] for c in client.get(f"/documents/{r.json()['id']}/chunks").json()} == {1, 2}


def test_same_file_twice_gives_200_and_one_copy(client, settings):
    data = (HANDBOOK / "housing.txt").read_bytes()
    first, second = upload(client, "a.txt", data), upload(client, "b.txt", data)
    assert first.status_code == 201 and second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert len(client.get("/documents").json()) == 1
    assert len([p for p in settings.UPLOAD_DIR.iterdir() if p.suffix == ".txt"]) == 1


# ---- uploads: the bad ones ----
def test_wrong_extension_is_refused(client):
    assert_error_shape(upload(client, "virus.exe", b"MZ..."), 415, "unsupported_file")


def test_exe_renamed_to_txt_is_refused(client):
    assert_error_shape(
        upload(client, "notes.txt", b"MZ\x90\x00\x03\x00\x00"), 415, "unsupported_file"
    )


def test_text_renamed_to_pdf_is_refused(client):
    assert_error_shape(upload(client, "fees.pdf", b"just some words"), 415, "unsupported_file")


def test_non_utf8_text_is_refused(client):
    assert_error_shape(upload(client, "old.txt", "مرحبا".encode("cp1256")), 415, "unsupported_file")


def test_empty_file_is_refused(client):
    assert_error_shape(upload(client, "empty.md", b""), 422, "empty_document")


def test_too_big_file_is_refused_and_not_left_on_disk(client, settings):
    big = b"a " * (1024 * 1024)  # 2 MB, the limit in the tests is 1 MB
    assert_error_shape(upload(client, "big.txt", big), 413, "file_too_large")
    assert list(settings.UPLOAD_DIR.glob("*.txt")) == []


def test_damaged_pdf_is_refused(client):
    assert_error_shape(
        upload(client, "broken.pdf", b"%PDF-1.7\nthis is not really a pdf"), 415, "unsupported_file"
    )


def test_pdf_without_text_is_refused(client):
    doc = pymupdf.open()
    doc.new_page()
    assert_error_shape(upload(client, "blank.pdf", doc.tobytes()), 422, "empty_document")


def test_hostile_file_name_never_reaches_the_disk_path(client, settings):
    r = upload(client, "../../../etc/passwd.md", b"# Title\nhello there")
    assert r.status_code == 201 and r.json()["name"] == "passwd.md"
    saved = [p for p in settings.UPLOAD_DIR.iterdir() if p.suffix == ".md"]
    assert len(saved) == 1 and "passwd" not in saved[0].name and len(saved[0].stem) == 32


def test_response_never_shows_the_disk_name(client):
    r = upload(client, "a.md", b"# A\ntext here")
    assert "stored_as" not in r.json()


# ---- validation and errors ----
def test_bad_document_id_is_422_in_our_shape(client):
    r = client.get("/documents/not-an-id/chunks")
    assert_error_shape(r, 422, "validation_error")
    assert r.json()["error"]["details"][0]["field"] == "document_id"


def test_unknown_document_is_404(client):
    assert_error_shape(client.get("/documents/" + "0" * 32 + "/chunks"), 404, "not_found")


def test_unknown_url_and_wrong_method_use_our_shape(client):
    assert_error_shape(client.get("/nope"), 404, "http_error")
    assert_error_shape(client.delete("/health"), 405, "http_error")


def test_ask_validates_input_and_never_echoes_it(client):
    r = client.post("/ask", json={"question": "hi"})
    assert_error_shape(r, 422, "validation_error")
    assert "hi" not in r.text.replace("this", "").replace(
        "high", ""
    )  # the value is not echoed back
    assert_error_shape(client.post("/ask", json={}), 422, "validation_error")


# ---- /ask with a fake model ----
def test_ask_uses_the_uploaded_documents(client, llm):
    upload(client, "fees.md", (HANDBOOK / "registration_and_fees.md").read_bytes())
    r = client.post("/ask", json={"question": "When is the last day to drop?"})
    assert r.status_code == 200
    assert r.json() == {
        "question": "When is the last day to drop?",
        "answer": "Fake answer.",
        "documents_used": ["fees.md"],
    }
    system, user = llm.calls[0]
    assert "ONLY from the documents" in system["content"] and "end of week 3" in user["content"]


def test_llm_down_is_503_with_a_safe_message(client, llm):
    llm.fail = True
    r = client.post("/ask", json={"question": "anything at all"})
    assert_error_shape(r, 503, "unavailable")
    assert "Traceback" not in r.text


def test_unexpected_crash_is_500_without_details(client, llm, monkeypatch):
    def boom(messages):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(llm, "chat", boom)
    r = client.post("/ask", json={"question": "anything at all"})
    assert_error_shape(r, 500, "internal_error")
    assert "secret" not in r.text
