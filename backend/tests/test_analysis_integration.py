"""Integration tests for ML analysis, URL SSRF protection, PDF/image upload, history, reports, dashboard, and profile."""
from __future__ import annotations

import io
from unittest.mock import AsyncMock, patch

import pymupdf
from PIL import Image, ImageDraw, ImageFont


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_and_login(client, email: str, name: str = "Test Student", password: str = "Student1234") -> str:
    reg = client.post(
        "/auth/register",
        json={"full_name": name, "email": email, "password": password, "confirm_password": password},
    )
    assert reg.status_code == 201, reg.text
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (120, 60), color=(255, 255, 255))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_analyze_requires_authentication(client):
    res = client.post("/analyze", json={"opportunity_type": "job", "description": "Software engineer role at a verified firm."})
    assert res.status_code == 401
    assert client.get("/history").status_code == 401
    assert client.get("/dashboard").status_code == 401
    assert client.get("/profile").status_code == 401


def test_legitimate_and_fraudulent_job_and_internship_detection(client):
    token = _register_and_login(client, "student1@example.edu")
    headers = _auth_headers(token)

    # 1. Legitimate job posting
    legit_job = client.post(
        "/analyze",
        headers=headers,
        json={
            "opportunity_type": "job",
            "title": "Junior Backend Developer",
            "company_name": "Zoho Corporation",
            "application_url": "https://careers.zohocorp.com/jobs/backend",
            "description": (
                "We are hiring a Junior Backend Developer to build Python and PostgreSQL services. "
                "Candidates will go through a coding assessment and two technical interviews. "
                "Competitive salary, health insurance, and structured onboarding provided."
            ),
        },
    )
    assert legit_job.status_code == 200, legit_job.text
    lj = legit_job.json()
    assert lj["prediction"] == "Legitimate"
    assert lj["risk_level"] == "low"
    assert lj["risk_score"] < 30
    assert lj["verification_summary"]["url"]["status"] == "verified"
    assert len(lj["positive_indicators"]) >= 2
    assert len(lj["top_ml_features"]) > 0

    # 2. Fraudulent internship posting (fee + WhatsApp + urgency + gmail)
    scam_intern = client.post(
        "/analyze",
        headers=headers,
        json={
            "opportunity_type": "internship",
            "title": "Urgent Remote Python Internship",
            "description": (
                "Urgent hiring! Limited slots left, apply within 2 hours. "
                "Pay registration fee of Rs 2000 via UPI/GPay to confirm your internship certificate. "
                "Message us on WhatsApp at https://wa.me/919999999999 or email hr.recruiter99@gmail.com."
            ),
        },
    )
    assert scam_intern.status_code == 200, scam_intern.text
    si = scam_intern.json()
    assert si["prediction"] == "Potentially Fraudulent"
    assert si["risk_level"] in ("high", "critical")
    assert si["risk_score"] >= 60
    assert len(si["suspicious_indicators"]) >= 3
    assert len(si["highlighted_segments"]) >= 2
    assert any(c["status"] == "fail" for c in si["verification_checks"])

    # 3. Fraudulent job posting (unrealistic pay + sensitive data)
    scam_job = client.post(
        "/analyze",
        headers=headers,
        json={
            "opportunity_type": "job",
            "title": "Data Entry Executive",
            "description": (
                "Earn Rs 50,000 per week working 1 hour daily from home with no interview required. "
                "Send your Aadhaar, PAN card, and bank account number with IFSC code to join today only."
            ),
        },
    )
    assert scam_job.status_code == 200, scam_job.text
    sj = scam_job.json()
    assert sj["prediction"] == "Potentially Fraudulent"
    assert sj["risk_score"] >= 60


def test_url_analysis_and_ssrf_protection(client):
    token = _register_and_login(client, "urlstudent@example.edu")
    headers = _auth_headers(token)

    # SSRF targets must be rejected
    for unsafe_url in ("http://127.0.0.1:8000/health", "http://localhost:5173", "http://169.254.169.254/latest/meta-data"):
        res = client.post("/analyze/url", headers=headers, json={"opportunity_type": "job", "url": unsafe_url})
        assert res.status_code == 400, f"Expected 400 for {unsafe_url}, got {res.status_code}"

    # Mocked public URL fetch
    mocked_fetch = AsyncMock(
        return_value={
            "fetched": True,
            "final_url": "https://bit.ly/fake-intern-offer",
            "status_code": 200,
            "title": "Campus Internship Offer",
            "text": "Urgent opening! Pay a refundable deposit of Rs 1500 to confirm your seat via WhatsApp.",
            "links": ["https://wa.me/919000000000"],
            "error": None,
        }
    )
    with patch("app.routes.analyze.fetch_and_extract_url", mocked_fetch):
        res = client.post(
            "/analyze/url",
            headers=headers,
            json={"opportunity_type": "internship", "url": "https://bit.ly/fake-intern-offer"},
        )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["prediction"] == "Potentially Fraudulent"
    assert data["source_channel"] == "url"
    assert data["risk_score"] >= 60


def test_pdf_and_image_upload_analysis_and_validation(client):
    token = _register_and_login(client, "uploadstudent@example.edu")
    headers = _auth_headers(token)

    # Valid PDF with embedded scam text
    pdf_bytes = _make_pdf_bytes(
        "Official Internship Offer: Pay registration fee Rs 1999 via GPay today only. Contact hr.team@gmail.com."
    )
    res_pdf = client.post(
        "/analyze/upload",
        headers=headers,
        files={"file": ("offer_letter.pdf", pdf_bytes, "application/pdf")},
        data={"opportunity_type": "internship", "extract_only": "false"},
    )
    assert res_pdf.status_code == 200, res_pdf.text
    pdf_data = res_pdf.json()
    assert pdf_data["file_kind"] == "pdf"
    assert pdf_data["extraction_method"] == "pymupdf"
    assert "registration fee" in pdf_data["extracted_text"].lower()
    assert pdf_data["analysis"] is not None
    assert pdf_data["analysis"]["prediction"] == "Potentially Fraudulent"

    # Valid PNG upload with user-reviewed text
    png_bytes = _make_png_bytes()
    res_img = client.post(
        "/analyze/upload",
        headers=headers,
        files={"file": ("screenshot.png", png_bytes, "image/png")},
        data={
            "opportunity_type": "job",
            "extracted_text": "Software Engineer role at Acme Corp. Two technical interviews, no fees.",
            "extract_only": "false",
        },
    )
    assert res_img.status_code == 200, res_img.text
    img_data = res_img.json()
    assert img_data["file_kind"] == "image"
    assert img_data["analysis"] is not None
    assert img_data["analysis"]["prediction"] == "Legitimate"

    # Fake PNG (executable/text disguised as PNG) must be rejected
    bad_img = client.post(
        "/analyze/upload",
        headers=headers,
        files={"file": ("evil.png", b"not-a-real-png-header", "image/png")},
        data={"opportunity_type": "job"},
    )
    assert bad_img.status_code == 400

    # Real OCR on screenshot PNG and scanned (image-only) PDF when Tesseract is installed
    from app.services.ocr_service import _find_tesseract_binary
    if _find_tesseract_binary():
        img = Image.new("RGB", (900, 180), "white")
        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default(size=28)
        draw.text((30, 50), "Urgent Internship: Pay registration fee Rs 2000", fill="black", font=font)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        ocr_png = buf.getvalue()

        res_ocr_img = client.post(
            "/analyze/upload",
            headers=headers,
            files={"file": ("scam_shot.png", ocr_png, "image/png")},
            data={"opportunity_type": "internship", "extract_only": "false"},
        )
        assert res_ocr_img.status_code == 200, res_ocr_img.text
        assert res_ocr_img.json()["extraction_method"] == "tesseract_image"
        assert "registration fee" in res_ocr_img.json()["extracted_text"].lower()
        assert res_ocr_img.json()["analysis"]["prediction"] == "Potentially Fraudulent"

        doc = pymupdf.open()
        page = doc.new_page(width=900, height=200)
        page.insert_image(pymupdf.Rect(0, 0, 900, 180), stream=ocr_png)
        scanned_pdf = doc.tobytes()
        doc.close()

        res_scanned = client.post(
            "/analyze/upload",
            headers=headers,
            files={"file": ("scanned_offer.pdf", scanned_pdf, "application/pdf")},
            data={"opportunity_type": "internship", "extract_only": "false"},
        )
        assert res_scanned.status_code == 200, res_scanned.text
        assert res_scanned.json()["extraction_method"] == "tesseract_pdf"
        assert res_scanned.json()["analysis"]["prediction"] == "Potentially Fraudulent"


def test_history_reports_dashboard_and_user_isolation(client):
    token_a = _register_and_login(client, "alice@example.edu", name="Alice Student")
    token_b = _register_and_login(client, "bob@example.edu", name="Bob Student")
    h_a = _auth_headers(token_a)
    h_b = _auth_headers(token_b)

    created = client.post(
        "/analyze",
        headers=h_a,
        json={
            "opportunity_type": "internship",
            "title": "Paid Security Deposit Internship",
            "description": "Pay Rs 1000 registration fee via PhonePe and message on Telegram to join immediately.",
        },
    )
    assert created.status_code == 200
    analysis_id = created.json()["id"]

    # History & Dashboard for Alice
    hist = client.get("/history", headers=h_a)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    assert hist.json()["items"][0]["id"] == analysis_id

    dash = client.get("/dashboard", headers=h_a)
    assert dash.status_code == 200
    assert dash.json()["total_analyses"] == 1
    assert dash.json()["suspicious_opportunities"] == 1

    # Save report, rename, download & duplicate check
    rep = client.post("/reports", headers=h_a, json={"analysis_id": analysis_id, "title": "Saved Scam Check"})
    assert rep.status_code == 201, rep.text
    report_id = rep.json()["id"]

    renamed = client.patch(f"/reports/{report_id}", headers=h_a, json={"title": "Renamed Scam Report"})
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Renamed Scam Report"

    dl = client.get(f"/reports/{report_id}/download", headers=h_a)
    assert dl.status_code == 200
    assert "Renamed Scam Report" in dl.text

    dup = client.post("/reports", headers=h_a, json={"analysis_id": analysis_id})
    assert dup.status_code == 409

    # Isolation: Bob cannot see Alice's history, report, or dashboard
    assert client.get("/history", headers=h_b).json()["total"] == 0
    assert client.get(f"/history/{analysis_id}", headers=h_b).status_code == 404
    assert client.get(f"/reports/{report_id}", headers=h_b).status_code == 404
    assert client.delete(f"/reports/{report_id}", headers=h_b).status_code == 404
    assert client.get("/dashboard", headers=h_b).json()["total_analyses"] == 0

    # Alice deletes her saved report, then deletes her history item
    assert client.delete(f"/reports/{report_id}", headers=h_a).status_code == 200
    assert client.delete(f"/history/{analysis_id}", headers=h_b).status_code == 404
    assert client.delete(f"/history/{analysis_id}", headers=h_a).status_code == 200
    assert client.get("/history", headers=h_a).json()["total"] == 0
    assert client.delete(f"/analyses/{analysis_id}", headers=h_a).status_code == 404


def test_profile_update_change_password_and_delete(client):
    token = _register_and_login(client, "profileuser@example.edu", password="OldPassword1")
    headers = _auth_headers(token)

    prof = client.get("/profile", headers=headers)
    assert prof.status_code == 200
    assert prof.json()["email"] == "profileuser@example.edu"

    upd = client.put(
        "/profile",
        headers=headers,
        json={
            "institution": "PSG College of Technology",
            "course": "B.E. CSE",
            "year_of_study": "3rd year",
            "preferred_language": "ta",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["institution"] == "PSG College of Technology"
    assert upd.json()["preferred_language"] == "ta"

    pw = client.post(
        "/profile/change-password",
        headers=headers,
        json={"current_password": "OldPassword1", "new_password": "NewPassword2", "confirm_password": "NewPassword2"},
    )
    assert pw.status_code == 200

    # Login with new password works
    relogin = client.post("/auth/login", json={"email": "profileuser@example.edu", "password": "NewPassword2"})
    assert relogin.status_code == 200

    # Delete account
    deleted = client.request("DELETE", "/profile", headers=headers, json={"confirm_text": "DELETE"})
    assert deleted.status_code == 200
    assert client.get("/profile", headers=headers).status_code == 401
