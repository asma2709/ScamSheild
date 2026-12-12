"""End-to-end analysis persistence, history enrichment, dashboard aggregation, and report helpers."""
from __future__ import annotations

from typing import Any, Optional

from pymongo.database import Database

from app.database import collections as C
from app.services.exceptions import DuplicateRecordError, RecordNotFoundError
from app.services.ml_service import ml_manager
from app.services.opportunity_service import fingerprint
from app.utils.db_helpers import to_object_id, utc_now


def _derive_title(title: str, description: str, company_name: str, opp_type: str) -> str:
    if title.strip():
        return title.strip()[:150]
    first_line = next((line.strip() for line in description.splitlines() if line.strip()), "")
    if first_line:
        return first_line[:110]
    if company_name.strip():
        return f"{company_name.strip()} {opp_type.title()}"[:150]
    return f"Submitted {opp_type.title()} Check"


def _find_or_create_opportunity(
    db: Database,
    uid: Any,
    *,
    opportunity_type: str,
    title: str,
    company_name: str,
    description: str,
    application_url: str,
    source_channel: str,
) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "user_id": uid,
        "opportunity_type": opportunity_type,
        "opportunity_title": title,
        "company_name": company_name.strip() or None,
        "application_url": application_url.strip() or None,
        "description": description.strip(),
        "source_channel": source_channel,
    }
    fp = fingerprint(doc)
    existing = db[C.OPPORTUNITIES].find_one({"user_id": uid, "fingerprint": fp})
    if existing:
        return existing

    now = utc_now()
    doc["fingerprint"] = fp
    doc["submitted_at"] = now
    doc["created_at"] = now
    doc["updated_at"] = now
    res = db[C.OPPORTUNITIES].insert_one(doc)
    doc["_id"] = res.inserted_id
    return doc


def _build_analysis_response(
    analysis_doc: dict[str, Any],
    opportunity_doc: dict[str, Any] | None,
    saved_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    opp_type = str((opportunity_doc or {}).get("opportunity_type") or analysis_doc.get("opportunity_type") or "job").lower()
    title = (opportunity_doc or {}).get("opportunity_title") or analysis_doc.get("title") or "Opportunity Check"
    return {
        "id": str(analysis_doc["_id"]),
        "opportunity_id": str(analysis_doc["opportunity_id"]),
        "opportunity_type": opp_type,
        "title": title,
        "company_name": (opportunity_doc or {}).get("company_name"),
        "application_url": (opportunity_doc or {}).get("application_url"),
        "source_channel": analysis_doc.get("source_channel") or (opportunity_doc or {}).get("source_channel") or "text",
        "analyzed_text": analysis_doc.get("analyzed_text") or (opportunity_doc or {}).get("description") or "",
        "prediction": analysis_doc.get("prediction") or ("Potentially Fraudulent" if analysis_doc.get("risk_level") in ("high", "critical") else "Legitimate"),
        "risk_score": int(analysis_doc.get("risk_score", 0)),
        "risk_level": analysis_doc.get("risk_level", "medium"),
        "confidence": float(analysis_doc.get("confidence", 0.0)),
        "ml_prediction": analysis_doc.get("ml_prediction", "legitimate"),
        "ml_fraud_probability": float(analysis_doc.get("ml_fraud_probability", 0.0)),
        "ml_risk_score": int(analysis_doc.get("ml_risk_score", 0)),
        "rule_risk_score": int(analysis_doc.get("rule_risk_score", 0)),
        "model_version": analysis_doc.get("model_version", ml_manager.model_version),
        "model_provider": analysis_doc.get("model_provider", "linear_svm"),
        "adaption_status": analysis_doc.get("adaption_status"),
        "suspicious_indicators": analysis_doc.get("suspicious_indicators", []),
        "highlighted_segments": analysis_doc.get("highlighted_segments", []),
        "verification_checks": analysis_doc.get("verification_checks", []),
        "verification_summary": analysis_doc.get("verification_summary"),
        "positive_indicators": analysis_doc.get("positive_indicators", []),
        "top_ml_features": analysis_doc.get("top_ml_features", []),
        "evidence": analysis_doc.get("evidence", []),
        "explanation": analysis_doc.get("explanation", ""),
        "next_steps": analysis_doc.get("next_steps", []),
        "is_saved": saved_report is not None,
        "saved_report_id": str(saved_report["_id"]) if saved_report else None,
        "analyzed_at": analysis_doc["analyzed_at"],
        "fetch_metadata": analysis_doc.get("fetch_metadata"),
    }


def run_and_store_analysis(
    db: Database,
    user_id: Any,
    *,
    opportunity_type: str,
    title: str,
    company_name: str,
    description: str,
    recruiter_name: str = "",
    recruiter_email: str = "",
    application_url: str = "",
    source_channel: str = "text",
    extra_urls: list[str] | None = None,
    fetch_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run ML + verification engine and persist both opportunity & analysis_result."""
    uid = to_object_id(user_id, "user_id")
    final_title = _derive_title(title, description, company_name, opportunity_type)

    ml_out = ml_manager.predict(
        title=final_title,
        description=description,
        opportunity_type=opportunity_type,
        company_name=company_name,
        recruiter_name=recruiter_name,
        recruiter_email=recruiter_email,
        application_url=application_url,
        extra_urls=extra_urls,
    )

    opp_doc = _find_or_create_opportunity(
        db,
        uid,
        opportunity_type=opportunity_type,
        title=final_title,
        company_name=company_name,
        description=description,
        application_url=application_url,
        source_channel=source_channel,
    )

    now = utc_now()
    analysis_doc: dict[str, Any] = {
        "user_id": uid,
        "opportunity_id": opp_doc["_id"],
        "opportunity_type": opportunity_type,
        "title": final_title,
        "source_channel": source_channel,
        "analyzed_text": description[:12000],
        "prediction": ml_out["prediction"],
        "risk_score": ml_out["risk_score"],
        "risk_level": ml_out["risk_level"],
        "confidence": ml_out["confidence"],
        "ml_prediction": ml_out["ml_prediction"],
        "ml_fraud_probability": ml_out["ml_fraud_probability"],
        "ml_decision_score": ml_out["ml_decision_score"],
        "ml_risk_score": ml_out["ml_risk_score"],
        "rule_risk_score": ml_out["rule_risk_score"],
        "model_version": ml_out["model_version"],
        "model_provider": ml_out["model_provider"],
        "adaption_status": ml_out["adaption_status"],
        "suspicious_indicators": ml_out["suspicious_indicators"],
        "highlighted_segments": ml_out["highlighted_segments"],
        "verification_checks": ml_out["verification_checks"],
        "verification_summary": ml_out["verification_summary"],
        "positive_indicators": ml_out["positive_indicators"],
        "top_ml_features": ml_out["top_ml_features"],
        "evidence": ml_out["evidence"],
        "explanation": ml_out["explanation"],
        "next_steps": ml_out["next_steps"],
        "flagged_phrases": [h["text"] for h in ml_out["highlighted_segments"]],
        "fetch_metadata": fetch_metadata,
        "analyzed_at": now,
        "created_at": now,
        "updated_at": now,
    }
    res = db[C.ANALYSIS_RESULTS].insert_one(analysis_doc)
    analysis_doc["_id"] = res.inserted_id

    saved_report = db[C.SAVED_REPORTS].find_one({"user_id": uid, "analysis_id": analysis_doc["_id"]})
    return _build_analysis_response(analysis_doc, opp_doc, saved_report)


def get_enriched_analysis(db: Database, user_id: Any, analysis_id: str) -> dict[str, Any]:
    uid = to_object_id(user_id, "user_id")
    aid = to_object_id(analysis_id, "analysis_id")
    doc = db[C.ANALYSIS_RESULTS].find_one({"_id": aid, "user_id": uid})
    if not doc:
        raise RecordNotFoundError("Analysis result")
    opp = db[C.OPPORTUNITIES].find_one({"_id": doc["opportunity_id"], "user_id": uid})
    saved = db[C.SAVED_REPORTS].find_one({"user_id": uid, "analysis_id": aid})
    return _build_analysis_response(doc, opp, saved)


def delete_history_item(db: Database, user_id: Any, analysis_id: str) -> None:
    uid = to_object_id(user_id, "user_id")
    aid = to_object_id(analysis_id, "analysis_id")
    deleted = db[C.ANALYSIS_RESULTS].delete_one({"_id": aid, "user_id": uid})
    if deleted.deleted_count == 0:
        raise RecordNotFoundError("Analysis result")
    db[C.SAVED_REPORTS].delete_many({"user_id": uid, "analysis_id": aid})


def list_history(
    db: Database,
    user_id: Any,
    *,
    q: str = "",
    opportunity_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    sort: str = "newest",
    skip: int = 0,
    limit: int = 20,
) -> dict[str, Any]:
    uid = to_object_id(user_id, "user_id")
    query: dict[str, Any] = {"user_id": uid}
    if opportunity_type in ("job", "internship", "hackathon"):
        query["opportunity_type"] = opportunity_type
    if risk_level in ("low", "medium", "high", "critical"):
        query["risk_level"] = risk_level

    docs = list(db[C.ANALYSIS_RESULTS].find(query))
    opp_ids = list({d["opportunity_id"] for d in docs if d.get("opportunity_id")})
    opp_map = {
        o["_id"]: o
        for o in db[C.OPPORTUNITIES].find({"_id": {"$in": opp_ids}, "user_id": uid})
    } if opp_ids else {}
    saved_ids = {
        r["analysis_id"]
        for r in db[C.SAVED_REPORTS].find({"user_id": uid}, {"analysis_id": 1})
    }

    items: list[dict[str, Any]] = []
    q_low = q.strip().lower()
    for d in docs:
        opp = opp_map.get(d.get("opportunity_id"))
        title = (opp or {}).get("opportunity_title") or d.get("title") or "Opportunity Check"
        company = (opp or {}).get("company_name")
        opp_type = str((opp or {}).get("opportunity_type") or d.get("opportunity_type") or "job").lower()
        if q_low and q_low not in title.lower() and q_low not in opp_type.lower() and q_low not in (company or "").lower():
            continue
        items.append({
            "id": str(d["_id"]),
            "opportunity_id": str(d["opportunity_id"]),
            "title": title,
            "company_name": company,
            "opportunity_type": opp_type,
            "prediction": d.get("prediction") or ("Potentially Fraudulent" if d.get("risk_level") in ("high", "critical") else "Legitimate"),
            "risk_score": int(d.get("risk_score", 0)),
            "risk_level": d.get("risk_level", "medium"),
            "source_channel": d.get("source_channel") or (opp or {}).get("source_channel") or "text",
            "analyzed_at": d["analyzed_at"],
            "is_saved": d["_id"] in saved_ids,
        })

    if sort == "oldest":
        items.sort(key=lambda x: x["analyzed_at"])
    elif sort == "score_desc":
        items.sort(key=lambda x: x["risk_score"], reverse=True)
    elif sort == "score_asc":
        items.sort(key=lambda x: x["risk_score"])
    else:
        items.sort(key=lambda x: x["analyzed_at"], reverse=True)

    total = len(items)
    return {"items": items[skip: skip + limit], "total": total, "skip": skip, "limit": limit}


def get_dashboard_summary(db: Database, user_id: Any) -> dict[str, Any]:
    uid = to_object_id(user_id, "user_id")
    history = list_history(db, uid, skip=0, limit=500)
    items = history["items"]

    dist = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    cat_counts: dict[str, dict[str, Any]] = {
        "job": {"category": "job", "name": "Jobs", "total": 0, "flagged": 0},
        "internship": {"category": "internship", "name": "Internships", "total": 0, "flagged": 0},
        "hackathon": {"category": "hackathon", "name": "Hackathons", "total": 0, "flagged": 0},
    }
    for item in items:
        lvl = item["risk_level"]
        if lvl in dist:
            dist[lvl] += 1
        cat = item["opportunity_type"]
        if cat in cat_counts:
            cat_counts[cat]["total"] += 1
            if lvl in ("medium", "high", "critical"):
                cat_counts[cat]["flagged"] += 1

    saved_count = db[C.SAVED_REPORTS].count_documents({"user_id": uid})
    return {
        "total_analyses": len(items),
        "safe_opportunities": dist["low"],
        "suspicious_opportunities": dist["medium"] + dist["high"] + dist["critical"],
        "saved_reports": saved_count,
        "risk_distribution": dist,
        "category_breakdown": list(cat_counts.values()),
        "recent_analyses": items[:5],
    }


def save_report_for_user(
    db: Database,
    user_id: Any,
    *,
    analysis_id: str,
    title: Optional[str] = None,
    notes: Optional[str] = None,
) -> dict[str, Any]:
    uid = to_object_id(user_id, "user_id")
    aid = to_object_id(analysis_id, "analysis_id")
    analysis = db[C.ANALYSIS_RESULTS].find_one({"_id": aid, "user_id": uid})
    if not analysis:
        raise RecordNotFoundError("Analysis result")

    existing = db[C.SAVED_REPORTS].find_one({"user_id": uid, "analysis_id": aid})
    if existing:
        raise DuplicateRecordError("This analysis is already in your saved reports.")

    opp = db[C.OPPORTUNITIES].find_one({"_id": analysis["opportunity_id"], "user_id": uid})
    report_title = (title or "").strip() or (opp or {}).get("opportunity_title") or analysis.get("title") or "Saved Report"
    now = utc_now()
    doc = {
        "user_id": uid,
        "analysis_id": aid,
        "title": report_title[:150],
        "notes": (notes or "").strip() or None,
        "created_at": now,
        "updated_at": now,
    }
    res = db[C.SAVED_REPORTS].insert_one(doc)
    doc["_id"] = res.inserted_id
    return enrich_saved_report(db, uid, doc, analysis, opp)


def enrich_saved_report(
    db: Database,
    uid: Any,
    report_doc: dict[str, Any],
    analysis_doc: dict[str, Any] | None = None,
    opp_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if analysis_doc is None:
        analysis_doc = db[C.ANALYSIS_RESULTS].find_one({"_id": report_doc["analysis_id"], "user_id": uid})
    if opp_doc is None and analysis_doc and analysis_doc.get("opportunity_id"):
        opp_doc = db[C.OPPORTUNITIES].find_one({"_id": analysis_doc["opportunity_id"], "user_id": uid})
    return {
        "id": str(report_doc["_id"]),
        "analysis_id": str(report_doc["analysis_id"]),
        "opportunity_id": str(analysis_doc["opportunity_id"]) if analysis_doc else None,
        "title": report_doc.get("title") or (opp_doc or {}).get("opportunity_title") or "Saved Report",
        "notes": report_doc.get("notes"),
        "opportunity_type": str((opp_doc or {}).get("opportunity_type") or (analysis_doc or {}).get("opportunity_type") or "job").lower(),
        "risk_score": int((analysis_doc or {}).get("risk_score", 0)),
        "risk_level": str((analysis_doc or {}).get("risk_level") or "medium").lower(),
        "prediction": (analysis_doc or {}).get("prediction") or (
            "Potentially Fraudulent"
            if str((analysis_doc or {}).get("risk_level") or "").lower() in ("high", "critical")
            else "Legitimate"
        ),
        "created_at": report_doc["created_at"],
    }
