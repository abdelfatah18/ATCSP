
from queue_manager.queue_service import get_queue_status


def get_system_status():
    return get_queue_status()