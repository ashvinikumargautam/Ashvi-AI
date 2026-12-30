import logging

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.database.mongodb import conversations_collection, users_collection

from app.agent.planner import plan
from app.agent.executor import execute_with_tools
from app.agent.response import generate_response

from app.memory.mem0_manager import add_memory

from app.project_memory.context_builder import build_project_context


router = APIRouter(
    prefix="/api",
    tags=["Chat"]
)

logger = logging.getLogger(__name__)


# ==========================================
# REQUEST MODEL
# ==========================================

class ChatRequest(BaseModel):

    message: str = Field(
        ...,
        min_length=1,
        max_length=10000
    )

    conversation_id: str | None = None


# ==========================================
# MAIN CHAT API
# ==========================================

@router.post("/chat")
async def chat(
    request: ChatRequest,
    current_user=Depends(get_current_user)
):

    user_id = current_user["_id"]
    user_memory_id = str(user_id)

    now = datetime.now(timezone.utc)

    try:

        conversation_history = []
        conversation_object_id = None

        # ==========================================
        # STEP 1: LOAD CONVERSATION
        # ==========================================

        if request.conversation_id:

            if not ObjectId.is_valid(request.conversation_id):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid conversation ID"
                )

            conversation_object_id = ObjectId(
                request.conversation_id
            )

            existing = await conversations_collection.find_one({
                "_id": conversation_object_id,
                "user_id": user_id
            })

            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

            conversation_history = existing.get(
                "messages",
                []
            )

        # ==========================================
        # STEP 2: BUILD PROJECT CONTEXT
        # ==========================================

        project_context_result = await build_project_context(
            user_id=user_memory_id,
            query=request.message,
            max_tokens=2500
        )

        project_context = project_context_result.get(
            "context",
            ""
        )

        logger.info(
            "Project context retrieved: project=%s, files=%s",
            project_context_result.get("project_name"),
            project_context_result.get("retrieved_file_count", 0)
        )

        # ==========================================
        # STEP 3: CREATE CONVERSATION IF NEW
        # ==========================================

        if conversation_object_id is None:

            conversation = {
                "user_id": user_id,
                "title": request.message[:60],
                "messages": [],
                "created_at": now,
                "updated_at": now
            }

            result = await conversations_collection.insert_one(
                conversation
            )

            conversation_object_id = result.inserted_id

            await users_collection.update_one(
                {"_id": user_id},
                {"$inc": {"total_conversations": 1}}
            )

        conversation_id = str(conversation_object_id)

        # ==========================================
        # STEP 4: CREATE AI PLAN
        # ==========================================

        steps = await plan(
            user_message=request.message,
            conversation_history=conversation_history,
            memory_context=project_context,
            user_id=user_id,
            conversation_id=conversation_id
        )

        # ==========================================
        # STEP 5: EXECUTE REQUIRED TOOLS
        # ==========================================

        tool_result, used_tools = await execute_with_tools(steps)

        # ==========================================
        # STEP 6: GENERATE FINAL RESPONSE
        # ==========================================

        answer = await generate_response(
            user_message=request.message,
            tool_result=tool_result,
            conversation_history=conversation_history,
            memory_context=project_context,
            user_id=user_id,
            conversation_id=conversation_id
        )

        # ==========================================
        # STEP 7: PREPARE CONVERSATION MESSAGES
        # ==========================================

        assistant_timestamp = datetime.now(timezone.utc)

        messages = [
            {
                "role": "user",
                "content": request.message,
                "timestamp": now
            },
            {
                "role": "assistant",
                "content": answer,
                "timestamp": assistant_timestamp
            }
        ]

        # ==========================================
        # STEP 8: SAVE CONVERSATION
        # ==========================================

        await conversations_collection.update_one(
            {
                "_id": conversation_object_id,
                "user_id": user_id
            },
            {
                "$push": {
                    "messages": {
                        "$each": messages
                    }
                },
                "$set": {
                    "updated_at": assistant_timestamp
                }
            }
        )

        # ==========================================
        # STEP 9: SAVE USEFUL INTERACTION IN MEM0
        # ==========================================

        try:

            await add_memory(
                user_id=user_memory_id,
                user_message=request.message,
                assistant_response=answer
            )

        except Exception:

            logger.exception("Mem0 storage failed")

        # ==========================================
        # STEP 10: RETURN RESPONSE
        # ==========================================

        return {
            "response": answer,
            "conversation_id": conversation_id,
            "tool": ", ".join(used_tools) if used_tools else None
        }

    except HTTPException:

        raise

    except Exception:

        logger.exception("Chat API error")

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your message."
        )


# ==========================================
# GET ALL CONVERSATIONS
# ==========================================

@router.get("/conversations")
async def get_conversations(
    current_user=Depends(get_current_user)
):

    conversations = conversations_collection.find(
        {
            "user_id": current_user["_id"]
        },
        {
            "messages": 0
        }
    ).sort("updated_at", -1).limit(50)

    result = []

    async for conversation in conversations:

        result.append({
            "conversation_id": str(conversation["_id"]),
            "title": conversation.get(
                "title",
                "New Conversation"
            ),
            "created_at": conversation.get("created_at"),
            "updated_at": conversation.get("updated_at")
        })

    return {
        "conversations": result
    }


# ==========================================
# GET SINGLE CONVERSATION
# ==========================================

@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    current_user=Depends(get_current_user)
):

    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    conversation = await conversations_collection.find_one({
        "_id": ObjectId(conversation_id),
        "user_id": current_user["_id"]
    })

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "conversation_id": str(conversation["_id"]),
        "title": conversation.get(
            "title",
            "New Conversation"
        ),
        "messages": conversation.get("messages", []),
        "created_at": conversation.get("created_at"),
        "updated_at": conversation.get("updated_at")
    }


# ==========================================
# DELETE CONVERSATION
# ==========================================

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user=Depends(get_current_user)
):

    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    result = await conversations_collection.delete_one({
        "_id": ObjectId(conversation_id),
        "user_id": current_user["_id"]
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully"
    }