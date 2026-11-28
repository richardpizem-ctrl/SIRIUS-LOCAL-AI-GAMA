"""Same-PC BETA bridge. No send without explicit bound approval."""
import json
import os
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from gama_bridge_protocol import BridgeError, ConsentClient, canonical


class HTTPTransport:
    def __init__(self, port=8766):
        if type(port) is not int or not 1 <= port <= 65535:
            raise BridgeError('invalid_port')
        self.port = port

    def __call__(self, packet):
        connection = HTTPConnection('127.0.0.1', self.port, timeout=2)
        try:
            body = canonical(packet)
            if len(body) > 16384:
                raise BridgeError('request_too_large')
            connection.request('POST', '/v2/gama', body=body,
                               headers={'Content-Type': 'application/json', 'Connection': 'close'})
            response = connection.getresponse()
            raw = response.read(32769)
            if len(raw) > 32768:
                raise BridgeError('response_too_large')
            if response.status != 200:
                raise BridgeError('bridge_rejected_request')
            return json.loads(raw)
        except (OSError, HTTPException) as exc:
            raise BridgeError('beta_unavailable') from exc
        except (ValueError, UnicodeError) as exc:
            if isinstance(exc, BridgeError):
                raise
            raise BridgeError('invalid_response') from exc
        finally:
            connection.close()


def create_beta_client(context):
    default = Path(__file__).resolve().parents[1] / 'private-data' / 'beta-bridge.json'
    config_file = Path(os.environ.get('SIRIUS_GAMA_PAIRING_FILE', str(default)))
    try:
        if config_file.stat().st_size > 16384:
            raise BridgeError('invalid_pairing')
        credentials = json.loads(config_file.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError) as exc:
        raise BridgeError('pairing_required') from exc

    def allowed():
        return (context.permissions.get_profile() in ('OWNER', 'FAMILY')
                and not context.permissions.is_restricted()
                and not context.is_restricted_mode()
                and context.permissions.is_allowed('beta_lookup'))

    return ConsentClient(credentials, allowed, HTTPTransport())


def lookup_beta_entity(entity):
    """Fail closed for old callers; use the two-consent client API."""
    return {'status': 'consent_required', 'message': 'Čítanie z BETA vyžaduje spárovanie a potvrdenie konkrétnej požiadavky.'}
