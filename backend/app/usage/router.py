from fastapi import APIRouter, Depends, HTTPException, Query

from bson import ObjectId
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from app.auth.dependencies import get_current_user
from app.database.mongodb import token_usage_collection


router = APIRouter(
    prefix="/api/usage",
    tags=["Usage Statistics"]
)

IST = ZoneInfo("Asia/Kolkata")


# ==========================================
# DATE RANGE HELPERS
# ==========================================

def get_period_start(days: int | None = None):
    """
    Returns the start of the selected date range in IST.
    None means all-time usage.
    """

    if days is None:
        return None

    start_date = (
        datetime.now(IST).date()
        - timedelta(days=days - 1)
    )

    return datetime.combine(
        start_date,
        time.min,
        tzinfo=IST
    )


def build_usage_match(user_id, days: int | None = None):
    """
    Creates a MongoDB filter for user-specific usage.
    """

    match = {
        "user_id": user_id
    }

    start_datetime = get_period_start(days)

    if start_datetime is not None:
        match["created_at"] = {
            "$gte": start_datetime
        }

    return match


# ==========================================
# USAGE SUMMARY
# ==========================================

@router.get("/summary")
async def get_usage_summary(
    days: int | None = Query(default=None, ge=1, le=365),
    current_user=Depends(get_current_user)
):

    pipeline = [
        {
            "$match": build_usage_match(
                current_user["_id"],
                days
            )
        },
        {
            "$group": {
                "_id": None,

                "total_requests": {
                    "$sum": 1
                },

                "total_input_tokens": {
                    "$sum": "$input_tokens"
                },

                "total_output_tokens": {
                    "$sum": "$output_tokens"
                },

                "total_tokens": {
                    "$sum": "$total_tokens"
                },

                "estimated_cost_usd": {
                    "$sum": {
                        "$ifNull": [
                            "$estimated_cost_usd",
                            0
                        ]
                    }
                }
            }
        }
    ]

    cursor = await token_usage_collection.aggregate(pipeline)

    results = []

    async for document in cursor:
        results.append(document)

    if not results:
        return {
            "total_requests": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_tokens": 0,
            "estimated_cost_usd": 0
        }

    result = results[0]

    return {
        "total_requests": result["total_requests"],
        "total_input_tokens": result["total_input_tokens"],
        "total_output_tokens": result["total_output_tokens"],
        "total_tokens": result["total_tokens"],
        "estimated_cost_usd": round(
            result["estimated_cost_usd"],
            8
        )
    }


# ==========================================
# CONVERSATION-WISE USAGE
# ==========================================

@router.get("/conversations/{conversation_id}")
async def get_conversation_usage(
    conversation_id: str,
    current_user=Depends(get_current_user)
):

    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    pipeline = [
        {
            "$match": {
                "user_id": current_user["_id"],
                "conversation_id": conversation_id
            }
        },
        {
            "$group": {
                "_id": "$request_type",

                "requests": {
                    "$sum": 1
                },

                "input_tokens": {
                    "$sum": "$input_tokens"
                },

                "output_tokens": {
                    "$sum": "$output_tokens"
                },

                "total_tokens": {
                    "$sum": "$total_tokens"
                },

                "estimated_cost_usd": {
                    "$sum": {
                        "$ifNull": [
                            "$estimated_cost_usd",
                            0
                        ]
                    }
                }
            }
        }
    ]

    cursor = await token_usage_collection.aggregate(pipeline)

    usage = []

    async for document in cursor:

        usage.append({
            "request_type": document["_id"],
            "requests": document["requests"],
            "input_tokens": document["input_tokens"],
            "output_tokens": document["output_tokens"],
            "total_tokens": document["total_tokens"],
            "estimated_cost_usd": round(
                document["estimated_cost_usd"],
                8
            )
        })

    return {
        "conversation_id": conversation_id,
        "usage": usage
    }


# ==========================================
# RECENT USAGE HISTORY
# ==========================================

@router.get("/history")
async def get_usage_history(
    limit: int = Query(default=50, ge=1, le=500),
    days: int | None = Query(default=None, ge=1, le=365),
    current_user=Depends(get_current_user)
):

    cursor = token_usage_collection.find(
        build_usage_match(
            current_user["_id"],
            days
        ),
        {
            "user_id": 0
        }
    ).sort(
        "created_at",
        -1
    ).limit(limit)

    records = []

    async for document in cursor:

        records.append({
            "id": str(document["_id"]),

            "conversation_id": document.get(
                "conversation_id"
            ),

            "model": document.get("model"),

            "request_type": document.get(
                "request_type"
            ),

            "input_tokens": document.get(
                "input_tokens",
                0
            ),

            "output_tokens": document.get(
                "output_tokens",
                0
            ),

            "total_tokens": document.get(
                "total_tokens",
                0
            ),

            "cached_input_tokens": document.get(
                "cached_input_tokens",
                0
            ),

            "estimated_cost_usd": document.get(
                "estimated_cost_usd"
            ),

            "created_at": document.get(
                "created_at"
            )
        })

    return {
        "total_records": len(records),
        "records": records
    }


# ==========================================
# DAILY TOKEN USAGE
# ==========================================

@router.get("/daily")
async def get_daily_usage(
    days: int = Query(default=30, ge=1, le=365),
    current_user=Depends(get_current_user)
):

    today = datetime.now(IST).date()

    start_date = today - timedelta(
        days=days - 1
    )

    start_datetime = datetime.combine(
        start_date,
        time.min,
        tzinfo=IST
    )

    pipeline = [
        {
            "$match": {
                "user_id": current_user["_id"],

                "created_at": {
                    "$gte": start_datetime
                }
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {
                        "format": "%Y-%m-%d",
                        "date": "$created_at",
                        "timezone": "Asia/Kolkata"
                    }
                },

                "input_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$input_tokens",
                            0
                        ]
                    }
                },

                "output_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$output_tokens",
                            0
                        ]
                    }
                },

                "total_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$total_tokens",
                            0
                        ]
                    }
                },

                "estimated_cost_usd": {
                    "$sum": {
                        "$ifNull": [
                            "$estimated_cost_usd",
                            0
                        ]
                    }
                },

                "requests": {
                    "$sum": 1
                }
            }
        },
        {
            "$sort": {
                "_id": 1
            }
        }
    ]

    cursor = await token_usage_collection.aggregate(pipeline)

    daily_results = {}

    async for document in cursor:

        daily_results[document["_id"]] = document

    records = []

    for offset in range(days):

        current_date = start_date + timedelta(
            days=offset
        )

        date_key = current_date.isoformat()

        document = daily_results.get(
            date_key,
            {}
        )

        records.append({
            "date": date_key,

            "input_tokens": document.get(
                "input_tokens",
                0
            ),

            "output_tokens": document.get(
                "output_tokens",
                0
            ),

            "total_tokens": document.get(
                "total_tokens",
                0
            ),

            "estimated_cost_usd": round(
                document.get(
                    "estimated_cost_usd",
                    0
                ),
                8
            ),

            "requests": document.get(
                "requests",
                0
            )
        })

    return {
        "days": days,
        "records": records
    }


# ==========================================
# MODEL-WISE USAGE
# ==========================================

@router.get("/models")
async def get_model_usage(
    days: int | None = Query(default=None, ge=1, le=365),
    current_user=Depends(get_current_user)
):

    pipeline = [
        {
            "$match": build_usage_match(
                current_user["_id"],
                days
            )
        },
        {
            "$group": {
                "_id": "$model",

                "requests": {
                    "$sum": 1
                },

                "input_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$input_tokens",
                            0
                        ]
                    }
                },

                "output_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$output_tokens",
                            0
                        ]
                    }
                },

                "total_tokens": {
                    "$sum": {
                        "$ifNull": [
                            "$total_tokens",
                            0
                        ]
                    }
                },

                "estimated_cost_usd": {
                    "$sum": {
                        "$ifNull": [
                            "$estimated_cost_usd",
                            0
                        ]
                    }
                }
            }
        },
        {
            "$sort": {
                "total_tokens": -1
            }
        }
    ]

    cursor = await token_usage_collection.aggregate(pipeline)

    models = []

    grand_total_tokens = 0

    async for document in cursor:

        grand_total_tokens += document["total_tokens"]

        models.append(document)

    records = []

    for document in models:

        total_tokens = document["total_tokens"]

        percentage = (
            (total_tokens / grand_total_tokens) * 100
            if grand_total_tokens > 0
            else 0
        )

        records.append({
            "model": document["_id"] or "Unknown",

            "requests": document["requests"],

            "input_tokens": document["input_tokens"],

            "output_tokens": document["output_tokens"],

            "total_tokens": total_tokens,

            "estimated_cost_usd": round(
                document["estimated_cost_usd"],
                8
            ),

            "usage_percentage": round(
                percentage,
                2
            )
        })

    return {
        "total_models": len(records),
        "total_tokens": grand_total_tokens,
        "models": records
    }