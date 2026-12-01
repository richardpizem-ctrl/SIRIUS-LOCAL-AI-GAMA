"""Local file import session and persistent/bundled knowledge overlay."""
import copy
from pathlib import Path
import time
import uuid
import sirius_knowledge_exchange as exchange
from sirius_pack_storage import PackManager


class LayeredPackManager:
    def __init__(self, bundled, persistent):
        self.bundled, self.persistent = bundled, persistent

    def load(self, name):
        return self.persistent.load(name) or self.bundled.load(name)

    def get_entry(self, name, key):
        pack = self.load(name)
        return pack['entries'].get(key) if pack else None

    def query_knowledge(self, entity, relation, language='sk'):
        result = self.persistent.query_knowledge(entity, relation, language)
        return result if result['status'] != 'not_found' else self.bundled.query_knowledge(entity, relation, language)

    def search_in_packs(self, key):
        value = self.persistent.search_in_packs(key)
        return value if value is not None else self.bundled.search_in_packs(key)

    def list_packs(self):
        return sorted(set(self.persistent.list_packs()) | set(self.bundled.list_packs()))


def attach_local_store(context, data_dir):
    persistent = PackManager(data_dir)
    context.pack_manager = LayeredPackManager(context.pack_manager, persistent)
    return persistent


class ImportSession:
    def __init__(self, manager, context, clock=time.monotonic):
        self.manager, self.context, self.clock = manager, context, clock
        self.pending = None

    def _allowed(self):
        permissions = self.context.permissions
        if (permissions.get_profile() not in ('OWNER', 'FAMILY')
                or permissions.is_restricted() or self.context.is_restricted_mode()
                or not permissions.is_allowed('knowledge_import')):
            raise exchange.ExchangeError('permission_denied')

    def prepare(self, filename):
        self.pending = None
        self._allowed()
        path = Path(filename)
        if path.stat().st_size > exchange.MAX_BYTES:
            raise exchange.ExchangeError('size_limit')
        with path.open('rb') as stream:
            raw = stream.read(exchange.MAX_BYTES + 1)
        return self.prepare_bytes(raw, display_name=str(path))

    def prepare_bytes(self, raw, *, display_name):
        """Accept bytes from a user-selected Android document; never treat a
        content URI as a filesystem path or keep access after importing it.
        """
        self.pending = None
        self._allowed()
        if not isinstance(display_name, str) or not display_name.strip():
            raise exchange.ExchangeError('invalid_document_name')
        package = exchange.strict_json(raw)
        info = self.manager.preview_exchange(package)
        if info['status'] != 'preview':
            raise exchange.ExchangeError(info.get('reason', 'invalid_pack'))
        info['removed_entities'] = 0
        info['removed_relations'] = 0
        if info['previous_checksum'] is not None:
            previous = self.manager.export_exchange(package['language'])
            info['removed_entities'] = len(set(previous['entities']) - set(package['entities']))
            old_edges = {exchange.canonical(e) for e in previous['edges']}
            new_edges = {exchange.canonical(e) for e in package['edges']}
            info['removed_relations'] = len(old_edges - new_edges)
        rid = str(uuid.uuid4())
        self.pending = {'request_id': rid, 'package': copy.deepcopy(package),
            'previous_checksum': info['previous_checksum'], 'deadline': self.clock() + 60}
        return dict(info, request_id=rid, filename=display_name, destination=str(Path(self.manager.base_path).resolve()))

    def cancel(self):
        self.pending = None

    def approve(self, request_id, approved):
        pending = self.pending
        if not pending or pending['request_id'] != request_id:
            raise exchange.ExchangeError('request_mismatch')
        self.pending = None  # one use, including errors and rejection
        if type(approved) is not bool:
            raise exchange.ExchangeError('invalid_approval')
        if not approved:
            return {'status': 'denied', 'message': 'Import bol odmietnutý. Nič sa neuložilo.'}
        self._allowed()
        if self.clock() >= pending['deadline']:
            raise exchange.ExchangeError('consent_expired')
        package = pending['package']
        result = self.manager.import_exchange(package, approved=True, expected_checksum=package['checksum'],
            expected_previous_checksum=pending['previous_checksum'])
        if result['status'] == 'error':
            raise exchange.ExchangeError(result.get('reason', 'import_failed'))
        if result['status'] in ('imported', 'unchanged'):
            result['message'] = ('Balík je uložený v GAME. Môžeš sa pýtať aj po zatvorení BETY '
                'a opätovnom spustení GAMY. Bežné otázky v paneli zatiaľ používajú slovenský graf.')
        return result
