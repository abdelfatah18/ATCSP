
import logging
import os

import redis
from django.db import transaction


logger = logging.getLogger(__name__)

MAX_ACTIVE_USERS = 100

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=0,
    decode_responses=True,
)

ACTIVE_SESSIONS_KEY = "active_chat_sessions"
WAITING_QUEUE_KEY = "waiting_queue"
WAITING_SESSIONS_KEY = "waiting_chat_sessions"
ACTIVE_USERS_KEY = "active_users"


# Reserve result:
# 1 = active
# 0 = waiting
_RESERVE_SESSION_SCRIPT = """
local session_id = ARGV[1]
local max_active = tonumber(ARGV[2])

-- An active session must not be added to the waiting queue.
if redis.call('SISMEMBER', KEYS[1], session_id) == 1 then
    redis.call('SREM', KEYS[2], session_id)
    redis.call('LREM', KEYS[4], 0, session_id)
    redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))
    return 1
end

-- Repair a waiting session without duplicating its list entry.
if redis.call('SISMEMBER', KEYS[2], session_id) == 1 then
    if redis.call('LPOS', KEYS[4], session_id) == false then
        redis.call('RPUSH', KEYS[4], session_id)
    end
    redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))
    return 0
end

-- Repair a list entry whose waiting-set membership is missing.
if redis.call('LPOS', KEYS[4], session_id) ~= false then
    redis.call('SADD', KEYS[2], session_id)
    redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))
    return 0
end

local active = redis.call('SCARD', KEYS[1])

if active < max_active then
    redis.call('SADD', KEYS[1], session_id)
    redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))
    return 1
end

redis.call('SADD', KEYS[2], session_id)
redis.call('RPUSH', KEYS[4], session_id)
redis.call('SET', KEYS[3], active)

return 0
"""


_RELEASE_SESSION_SCRIPT = """
local session_id = ARGV[1]

local was_active = redis.call('SREM', KEYS[1], session_id)

redis.call('SREM', KEYS[2], session_id)
redis.call('LREM', KEYS[4], 0, session_id)

redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))

return was_active
"""


# Promotion result:
# 1 = a new active reservation was created
# 0 = capacity is full
# 2 = the session was already active
_PROMOTE_SESSION_SCRIPT = """
local session_id = ARGV[1]
local max_active = tonumber(ARGV[2])

if redis.call('SISMEMBER', KEYS[1], session_id) == 1 then
    return 2
end

local active = redis.call('SCARD', KEYS[1])

if active >= max_active then
    return 0
end

redis.call('SREM', KEYS[2], session_id)
redis.call('LREM', KEYS[4], 0, session_id)
redis.call('SADD', KEYS[1], session_id)

redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))

return 1
"""


# Compensation is used only after this promotion attempt created
# a new reservation and the corresponding database update failed.
_RESTORE_PROMOTED_SESSION_SCRIPT = """
local session_id = ARGV[1]

-- Do not overwrite a reservation that no longer exists.
if redis.call('SISMEMBER', KEYS[1], session_id) == 0 then
    return 0
end

redis.call('SREM', KEYS[1], session_id)
redis.call('SADD', KEYS[2], session_id)

-- Keep one queue entry and restore this candidate to the front.
redis.call('LREM', KEYS[4], 0, session_id)
redis.call('LPUSH', KEYS[4], session_id)

redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))

return 1
"""


def _redis_optional():
    """
    In development (DEBUG) the chat keeps working without Redis: capacity
    limits are simply not enforced. In production a Redis outage is still
    an error. Set REDIS_REQUIRED=1 to enforce Redis everywhere.
    """
    from django.conf import settings

    return settings.DEBUG and os.getenv("REDIS_REQUIRED", "0") != "1"


def reserve_chat_slot(session_id):
    """Reserve AI capacity or add the session to the FIFO waiting queue."""
    try:
        return _reserve_chat_slot(session_id)
    except redis.exceptions.ConnectionError:
        if not _redis_optional():
            raise

        logger.warning(
            "Redis is not reachable; chat capacity limits are disabled "
            "(development mode)."
        )
        return {"status": "active", "position": 0}


def _reserve_chat_slot(session_id):
    session_id = str(session_id)

    result = redis_client.eval(
        _RESERVE_SESSION_SCRIPT,
        4,
        ACTIVE_SESSIONS_KEY,
        WAITING_SESSIONS_KEY,
        ACTIVE_USERS_KEY,
        WAITING_QUEUE_KEY,
        session_id,
        MAX_ACTIVE_USERS,
    )

    if result == 1:
        return {
            "status": "active",
            "position": 0,
        }

    position = redis_client.lpos(
        WAITING_QUEUE_KEY,
        session_id,
    )

    return {
        "status": "waiting",
        "position": position + 1 if position is not None else 0,
    }


def release_chat_slot(session_id):
    """
    Release a session's AI reservation.

    Returns True if the session held an active AI slot.
    Promotes the next eligible AI waiter when capacity is released.
    """
    try:
        return _release_chat_slot(session_id)
    except redis.exceptions.ConnectionError:
        if not _redis_optional():
            raise
        return False


def _release_chat_slot(session_id):
    session_id = str(session_id)

    was_active = redis_client.eval(
        _RELEASE_SESSION_SCRIPT,
        4,
        ACTIVE_SESSIONS_KEY,
        WAITING_SESSIONS_KEY,
        ACTIVE_USERS_KEY,
        WAITING_QUEUE_KEY,
        session_id,
    ) == 1

    if was_active:
        try:
            promote_next_waiting_session()
        except Exception:
            logger.exception(
                "Failed to promote the next waiting chat session."
            )

    return was_active


def promote_next_waiting_session():
    """
    Promote the earliest eligible AI waiter.

    Human-handoff sessions and sessions assigned to agents must not
    consume AI capacity.
    """
    from chat.models import ChatSession

    while True:
        candidate_id = redis_client.lindex(
            WAITING_QUEUE_KEY,
            0,
        )

        if candidate_id is None:
            return None

        # Claim this queue entry. Redis commands here are not one
        # atomic operation, so database eligibility is checked again
        # under a row lock before the database status is changed.
        removed = redis_client.lrem(
            WAITING_QUEUE_KEY,
            1,
            candidate_id,
        )

        if removed == 0:
            continue

        redis_client.srem(
            WAITING_SESSIONS_KEY,
            candidate_id,
        )

        try:
            with transaction.atomic():
                try:
                    candidate = (
                        ChatSession.objects
                        .select_for_update()
                        .get(pk=candidate_id)
                    )
                except (ChatSession.DoesNotExist, ValueError):
                    # This queue entry refers to an obsolete session.
                    continue

                eligible = (
                    candidate.status == "waiting"
                    and not candidate.handoff_requested
                    and candidate.assigned_agent_id is None
                )

                if not eligible:
                    # Do not reserve capacity for an ineligible session.
                    continue

                promoted = redis_client.eval(
                    _PROMOTE_SESSION_SCRIPT,
                    4,
                    ACTIVE_SESSIONS_KEY,
                    WAITING_SESSIONS_KEY,
                    ACTIVE_USERS_KEY,
                    WAITING_QUEUE_KEY,
                    str(candidate_id),
                    MAX_ACTIVE_USERS,
                )

                if promoted == 0:
                    # Capacity is full. Restore this candidate to the
                    # front to preserve FIFO order.
                    _restore_waiting_session(candidate_id)
                    return None

                if promoted == 2:
                    # Redis already considers this session active.
                    # Do not create a second reservation or compensate
                    # by deleting an existing active reservation.
                    logger.warning(
                        "Session %s was already active during promotion.",
                        candidate_id,
                    )
                    continue

                try:
                    candidate.status = "active"
                    candidate.save(update_fields=["status"])
                except Exception:
                    # Undo only the newly created reservation.
                    # This compensation does not run recursively.
                    try:
                        release_promoted_reservation(candidate_id)
                    except Exception:
                        logger.exception(
                            "Could not compensate for failed promotion "
                            "of session %s.",
                            candidate_id,
                        )
                    raise

        except Exception:
            logger.exception(
                "Failed to promote waiting chat session %s.",
                candidate_id,
            )
            return None

        return candidate_id


def _restore_waiting_session(session_id):
    """
    Restore a candidate that could not acquire capacity.

    Use one Redis script to keep the set/list changes together.
    This helper is intended for a candidate whose promotion attempt
    did not create a new active reservation.
    """
    session_id = str(session_id)

    script = """
    local session_id = ARGV[1]

    -- Never remove an active reservation here.
    if redis.call('SISMEMBER', KEYS[1], session_id) == 1 then
        redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))
        return 0
    end

    redis.call('SADD', KEYS[2], session_id)
    redis.call('LREM', KEYS[4], 0, session_id)
    redis.call('LPUSH', KEYS[4], session_id)

    redis.call('SET', KEYS[3], redis.call('SCARD', KEYS[1]))

    return 1
    """

    return redis_client.eval(
        script,
        4,
        ACTIVE_SESSIONS_KEY,
        WAITING_SESSIONS_KEY,
        ACTIVE_USERS_KEY,
        WAITING_QUEUE_KEY,
        session_id,
    )


def release_promoted_reservation(session_id):
    """
    Compensate for a database update failure after a new Redis
    reservation was created during promotion.
    """
    session_id = str(session_id)

    return redis_client.eval(
        _RESTORE_PROMOTED_SESSION_SCRIPT,
        4,
        ACTIVE_SESSIONS_KEY,
        WAITING_SESSIONS_KEY,
        ACTIVE_USERS_KEY,
        WAITING_QUEUE_KEY,
        session_id,
    )


def get_queue_status():
    """Return the current Redis active and waiting counts."""
    active_users = redis_client.scard(ACTIVE_SESSIONS_KEY)
    waiting_users = redis_client.llen(WAITING_QUEUE_KEY)

    redis_client.set(
        ACTIVE_USERS_KEY,
        active_users,
    )

    return {
        "active_users": active_users,
        "waiting_users": waiting_users,
    }