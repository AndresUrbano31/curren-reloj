"""
REST API — Flask on port 5001.

Exposes clock state as an HTTP resource for external clients
(mobile, integration, contract tests).

SOLID-S (SRP): this module is responsible ONLY for HTTP transport.
Business logic resides in the domain/application use cases.

OBSERVER PATTERN wiring:
  get_hora() emits TimezoneChangedEvent whenever a non-empty timezone is
  requested.  Observers (e.g. app.py) subscribed via EventBus receive
  notification without this module knowing who they are.

Manual CORS via @after_request (no flask-cors to keep deps minimal).

Endpoints:
  GET  /api/v1/hora?tz=<IANA>
  GET  /api/v1/zonas
  GET  /api/v1/reloj/estado
  GET  /api/v1/marcadores
  POST /api/v1/cronografo/toggle
  POST /api/v1/cronografo/reset
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone

from flask import Flask, jsonify, request

from ..domain.entities.clock import Chronograph
from ..domain.events import EventBus, TimezoneChangedEvent
from ..application.use_cases.get_current_time import GetCurrentTimeUseCase
from ..domain.services.angle_calculator import AngleCalculator
from ..domain.services.date_formatter import DateFormatter
from ..domain.services.marker_serializer import MarkerSerializer
from ..domain.clock_markers import build_clock_markers
from .system_time_repository import SystemTimeRepository
from .pytz_timezone_repository import PytzTimezoneRepository

# ── Shared singletons ────────────────────────────────────────
_chrono      = Chronograph()
_time_repo   = SystemTimeRepository()
_tz_repo     = PytzTimezoneRepository()
_angle_svc   = AngleCalculator()
_date_svc    = DateFormatter()
_marker_svc  = MarkerSerializer()
_marker_list = build_clock_markers()
_uc_time     = GetCurrentTimeUseCase(
    time_repo      = _time_repo,
    angle_service  = _angle_svc,
    date_service   = _date_svc,
    marker_service = _marker_svc,
    marker_list    = _marker_list,
)

# Tracks the last timezone seen by the REST API to populate the
# 'previous_timezone' field in TimezoneChangedEvent.
_last_timezone: str = ''

# ── Flask application ────────────────────────────────────────
_app = Flask(__name__)
_app.json.sort_keys = False


def _response(data: dict, status: int = 200):
    """Standard JSON envelope: {status, data, timestamp}."""
    body = {
        'status':    'ok' if status < 400 else 'error',
        'data':      data,
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }
    return jsonify(body), status


@_app.after_request
def _cors(response):
    """Adds CORS headers to all responses."""
    response.headers['Access-Control-Allow-Origin']  = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response


# ── Endpoints ────────────────────────────────────────────────
@_app.route('/api/v1/hora', methods=['GET'])
def get_hora():
    """
    Returns the current time with hand angles.

    Emits TimezoneChangedEvent (Observer Pattern) when a non-empty timezone
    is requested, so domain observers are notified of every user-initiated
    timezone switch that flows through the REST API.

    Query param: ?tz=America/Bogota  (optional, default = local)
    """
    global _last_timezone
    tz = request.args.get('tz', '')

    if tz and tz != _last_timezone:
        EventBus.emit(TimezoneChangedEvent(
            new_timezone      = tz,
            previous_timezone = _last_timezone,
        ))
        _last_timezone = tz

    try:
        dto = _uc_time.execute(tz)
        return _response({
            'hora':           dto.hora,
            'minuto':         dto.minuto,
            'segundo':        dto.segundo,
            'ms':             dto.ms,
            'ang_hora':       dto.ang_hora,
            'ang_minuto':     dto.ang_minuto,
            'ang_segundo':    dto.ang_segundo,
            'ang_24h':        dto.ang_24h,
            'zona':           dto.zona,
            'zona_abrev':     dto.zona_abrev,
            'offset':         dto.offset,
            'fecha_completa': dto.fecha_completa,
            'timestamp':      dto.timestamp,
        })
    except Exception as exc:
        return _response({'mensaje': str(exc)}, 500)


@_app.route('/api/v1/zonas', methods=['GET'])
def get_zonas():
    """Returns the curated timezone catalog grouped by region."""
    zones = _tz_repo.get_all()
    return _response({'zonas': zones, 'total': sum(len(v) for v in zones.values())})


@_app.route('/api/v1/reloj/estado', methods=['GET'])
def get_estado():
    """Full state: current time + chronograph."""
    tz = request.args.get('tz', '')
    try:
        dto = _uc_time.execute(tz)
        return _response({
            'reloj': {
                'zona_abrev':  dto.zona_abrev,
                'offset':      dto.offset,
                'fecha':       dto.fecha_completa,
                'timestamp':   dto.timestamp,
            },
            'cronografo': {
                'corriendo':        _chrono.running,
                'ms_transcurridos': _chrono.elapsed_ms(),
            },
        })
    except Exception as exc:
        return _response({'mensaje': str(exc)}, 500)


@_app.route('/api/v1/cronografo/toggle', methods=['POST'])
def post_crono_toggle():
    """Starts or stops the chronograph (toggle)."""
    if _chrono.running:
        _chrono.stop()
        action = 'detenido'
    else:
        _chrono.start()
        action = 'iniciado'
    return _response({
        'accion':           action,
        'corriendo':        _chrono.running,
        'ms_transcurridos': _chrono.elapsed_ms(),
    })


@_app.route('/api/v1/cronografo/reset', methods=['POST'])
def post_crono_reset():
    """Resets the chronograph (only works if stopped)."""
    if _chrono.running:
        return _response({'mensaje': 'Detén el cronógrafo antes de reiniciar'}, 409)
    _chrono.reset()
    return _response({'accion': 'reiniciado', 'ms_transcurridos': 0})


@_app.route('/api/v1/marcadores', methods=['GET'])
def get_marcadores():
    """Returns the serialized circular list markers."""
    markers = _marker_svc.serialize(_marker_list)
    return _response({'marcadores': markers, 'total': len(markers)})


# ── Daemon thread starter ─────────────────────────────────────
def start_api(port: int = 5001) -> threading.Thread:
    """
    Launches the Flask server in a daemon thread.

    daemon=True ensures the thread terminates automatically when the
    main process (Streamlit) exits — no explicit shutdown needed.
    """
    thread = threading.Thread(
        target = lambda: _app.run(host='0.0.0.0', port=port,
                                   debug=False, use_reloader=False),
        daemon = True,
        name   = 'curren-api',
    )
    thread.start()
    return thread
