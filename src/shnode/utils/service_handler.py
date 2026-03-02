import os
import threading
import time
import psutil
from datetime import datetime
from starcraft_web_sniffer.utils.log_handler import logger
import requests

DB_INTERFACE_URL = os.getenv("STARCRAFT_DB_INTERFACE_URL")
API_KEY = os.getenv("INTERNAL_API_KEY")

# Global variable to control the health monitoring thread
_health_monitor_thread = None
_health_monitor_stop_event = None


def log_service_event(service_name, event_type, event_data=None):
    """
    Logs service events (health, errors, etc.) to an InfluxDB-compatible logging endpoint.
    """
    if not DB_INTERFACE_URL or not API_KEY:
        logger.warning("DB_INTERFACE_URL or API_KEY not configured, skipping InfluxDB log")
        return

    metadata = event_data.copy() if event_data else {}
    metadata["service"] = service_name

    log_data = {
        "event": f"service_{event_type}",
        "metadata": metadata
    }

    try:
        response = requests.post(
            f"{DB_INTERFACE_URL}/service-logs",
            headers={
                "Content-Type": "application/json",
                "API-KEY": API_KEY,
            },
            json=log_data,
            timeout=5,
        )
        response.raise_for_status()
        logger.info(f"Successfully logged {event_type} event for service {service_name}")
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to log to InfluxDB: {e}")
    except Exception as e:
        logger.error(f"Unexpected error logging to InfluxDB: {e}")


def log_service_health(service_name, health_data=None):
    """
    Logs health data for a given service.
    
    Parameters:
        service_name (str): The name of the service whose health data is being logged.
        health_data (dict, optional): A dictionary containing health-related metadata.
    """
    log_service_event(service_name, "health", health_data)


def log_service_error(service_name, error_data=None):
    """
    Logs error data for a given service.
    
    Parameters:
        service_name (str): The name of the service whose error is being logged.
        error_data (dict, optional): A dictionary containing error-related metadata.
    """
    log_service_event(service_name, "error", error_data)

def get_system_health():
    """
    Collects current system health metrics.
    
    Returns:
        dict: Dictionary containing system health data
    """
    try:
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage_percent": psutil.disk_usage('/').percent,
            "available_memory_mb": psutil.virtual_memory().available / (1024 * 1024),
            "process_count": len(psutil.pids()),
            "uptime_seconds": time.time() - psutil.boot_time()
        }
    except Exception as e:
        logger.error(f"Error collecting system health metrics: {e}")
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


def _health_monitor_worker(service_name, interval_seconds=300):
    """
    Background worker that sends health data at regular intervals.
    
    Parameters:
        service_name (str): The name of the service to monitor
        interval_seconds (int): Interval between health checks (default: 300 = 5 minutes)
    """
    logger.info(f"Starting health monitor for service '{service_name}' with {interval_seconds}s interval")
    
    while not _health_monitor_stop_event.wait(interval_seconds):
        try:
            health_data = get_system_health()
            log_service_health(service_name, health_data)
            logger.debug(f"Health data sent for service '{service_name}'")
        except Exception as e:
            logger.error(f"Error in health monitor worker: {e}")
    
    logger.info(f"Health monitor stopped for service '{service_name}'")


def start_health_monitoring(service_name, interval_minutes=5):
    """
    Starts background health monitoring for the specified service.
    
    Parameters:
        service_name (str): The name of the service to monitor
        interval_minutes (int): Interval between health checks in minutes (default: 5)
    """
    global _health_monitor_thread, _health_monitor_stop_event
    
    if _health_monitor_thread and _health_monitor_thread.is_alive():
        logger.warning("Health monitoring is already running. Stop it first before starting a new one.")
        return
    
    if not DB_INTERFACE_URL or not API_KEY:
        logger.warning("DB_INTERFACE_URL or API_KEY not configured, cannot start health monitoring")
        return
    
    # Send health data immediately on start
    try:
        health_data = get_system_health()
        log_service_health(service_name, health_data)
        logger.debug(f"Initial health data sent for service '{service_name}'")
    except Exception as e:
        logger.error(f"Error sending initial health data: {e}")
    

    _health_monitor_stop_event = threading.Event()
    _health_monitor_thread = threading.Thread(
        target=_health_monitor_worker,
        args=(service_name, interval_minutes * 60),
        daemon=True,
        name=f"HealthMonitor-{service_name}"
    )
    
    _health_monitor_thread.start()
    logger.info(f"Health monitoring started for service '{service_name}' (every {interval_minutes} minutes)")


def stop_health_monitoring():
    """
    Stops the background health monitoring.
    """
    global _health_monitor_thread, _health_monitor_stop_event
    
    if _health_monitor_stop_event:
        _health_monitor_stop_event.set()
    
    if _health_monitor_thread and _health_monitor_thread.is_alive():
        _health_monitor_thread.join(timeout=5)
        logger.info("Health monitoring stopped")
    else:
        logger.info("Health monitoring was not running")
    
    _health_monitor_thread = None
    _health_monitor_stop_event = None


def is_health_monitoring_active():
    """
    Checks if health monitoring is currently active.
    
    Returns:
        bool: True if health monitoring is running, False otherwise
    """
    return _health_monitor_thread and _health_monitor_thread.is_alive()