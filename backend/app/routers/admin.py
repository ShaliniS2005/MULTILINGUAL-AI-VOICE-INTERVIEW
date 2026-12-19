"""Admin dashboard statistics, user management, and platform interview monitoring."""

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_database
from app.models.schemas import AdminUserUpdateRequest
from app.utils.security import require_admin
from app.utils.serializers import serialize_user, serialize_value

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/stats")
def get_admin_stats(admin_user: dict = Depends(require_admin)):
    db = get_database()
    total_users = db.users.count_documents({})
    total_resumes = db.resumes.count_documents({})
    total_interviews = db.interviews.count_documents({})
    completed_interviews = db.interviews.count_documents({"status": "completed"})

    results = list(db.results.find({}, {"percentage": 1}))
    avg_percentage = (
        round(sum(r.get("percentage", 0) for r in results) / len(results), 2)
        if results
        else 0.0
    )

    lang_pipeline = [
        {"$group": {"_id": "$language", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    language_breakdown = [
        {"language": row["_id"] or "English", "count": row["count"]}
        for row in db.interviews.aggregate(lang_pipeline)
    ]

    return {
        "total_users": total_users,
        "total_resumes": total_resumes,
        "total_interviews": total_interviews,
        "completed_interviews": completed_interviews,
        "completion_rate": round((completed_interviews / total_interviews) * 100, 1)
        if total_interviews
        else 0.0,
        "average_platform_score": avg_percentage,
        "language_breakdown": language_breakdown,
    }


@router.get("/users")
def list_all_users(admin_user: dict = Depends(require_admin)):
    db = get_database()
    users = list(db.users.find({}).sort("created_at", -1))
    output = []
    for u in users:
        uid = u["_id"]
        serialized = serialize_user(u)
        serialized["resume_count"] = db.resumes.count_documents({"user_id": uid})
        serialized["interview_count"] = db.interviews.count_documents({"user_id": uid})
        output.append(serialized)
    return {"users": output}


@router.patch("/users/{user_id}")
def update_user_role_or_status(
    user_id: str,
    payload: AdminUserUpdateRequest,
    admin_user: dict = Depends(require_admin),
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID.")

    db = get_database()
    target = db.users.find_one({"_id": ObjectId(user_id)})
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    updates = {}
    if payload.role is not None:
        updates["role"] = payload.role
    if payload.is_active is not None:
        if target["_id"] == admin_user["_id"] and payload.is_active is False:
            raise HTTPException(status_code=400, detail="You cannot disable your own admin account.")
        updates["is_active"] = payload.is_active

    if updates:
        db.users.update_one({"_id": target["_id"]}, {"$set": updates})
    updated = db.users.find_one({"_id": target["_id"]})
    return {"message": "User updated successfully.", "user": serialize_user(updated)}


@router.get("/interviews")
def list_all_interviews(admin_user: dict = Depends(require_admin)):
    db = get_database()
    interviews = list(db.interviews.find({}).sort("created_at", -1).limit(100))
    user_ids = list({i["user_id"] for i in interviews})
    users = {str(u["_id"]): u for u in db.users.find({"_id": {"$in": user_ids}})}
    results = {
        str(r["interview_id"]): r
        for r in db.results.find({"interview_id": {"$in": [i["_id"] for i in interviews]}})
    }

    items = []
    for i in interviews:
        uid = str(i["user_id"])
        iid = str(i["_id"])
        user = users.get(uid, {})
        res = results.get(iid)
        items.append(
            {
                "id": iid,
                "candidate_name": user.get("name", "Unknown"),
                "candidate_email": user.get("email", ""),
                "job_role": i.get("job_role", ""),
                "language": i.get("language", "English"),
                "interview_type": i.get("interview_type", "Mixed"),
                "difficulty": i.get("difficulty", "Intermediate"),
                "status": i.get("status", "configured"),
                "percentage": res.get("percentage") if res else None,
                "created_at": serialize_value(i.get("created_at")),
            }
        )
    return {"interviews": items}
