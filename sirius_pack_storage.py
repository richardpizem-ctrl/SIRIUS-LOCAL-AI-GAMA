"""Validated local storage; caller still owns permissions and publisher trust."""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
from threading import RLock
import sirius_knowledge_exchange as exchange


class PackManager:
    PACK_MANAGER_VERSION = '3.2.0-test'

    def __init__(self, base_path):
        self.base_path = str(base_path)
        self.cache = {}
        self._lock = RLock()

    def _path(self, name):
        if not isinstance(name, str) or not exchange.NAME.fullmatch(name):
            raise exchange.ExchangeError('invalid_pack_name')
        root = Path(self.base_path).resolve()
        path = root / (name + '.json')
        if path.is_symlink() or path.resolve().parent != root:
            raise exchange.ExchangeError('pack_path_escape')
        return path

    def _read(self, name):
        path = self._path(name)
        if path.stat().st_size > exchange.MAX_BYTES:
            raise exchange.ExchangeError('size_limit')
        with path.open('rb') as stream:
            data = exchange.strict_json(stream.read(exchange.MAX_BYTES + 1))
        self._validate(data)
        self._apply_metadata_defaults(data)
        return data

    def load(self, name):
        try:
            with self._lock:
                self._path(name)
                if name not in self.cache:
                    self.cache[name] = self._read(name)
                return copy.deepcopy(self.cache[name])
        except (OSError, ValueError, TypeError, RecursionError):
            return None

    def list_packs(self):
        root = Path(self.base_path)
        return sorted(p.stem for p in root.glob('*.json') if exchange.NAME.fullmatch(p.stem) and not p.is_symlink()) if root.is_dir() else []

    def get_entry(self, name, key):
        pack = self.load(name)
        return pack['entries'].get(key) if pack else None

    def search_in_packs(self, key):
        packs = [p for name in self.list_packs() if (p := self.load(name)) is not None]
        return next((p['entries'][key] for p in sorted(packs, key=lambda p: p['priority'], reverse=True) if key in p['entries']), None)

    def _validate_pack(self, data):
        try:
            self._validate(data)
            return True
        except (ValueError, TypeError, RecursionError):
            return False

    def _validate(self, data):
        exchange.validate_json(data)
        if not isinstance(data, dict):
            raise exchange.ExchangeError('invalid_pack')
        if not isinstance(data.get('name'), str) or not exchange.NAME.fullmatch(data['name']):
            raise exchange.ExchangeError('invalid_name')
        if not isinstance(data.get('version'), str) or not re.fullmatch(r'\d+(?:\.\d+){0,3}(?:[-+][A-Za-z0-9.-]+)?', data['version']):
            raise exchange.ExchangeError('invalid_version')
        if not isinstance(data.get('entries'), dict) or len(data['entries']) > exchange.MAX_ENTITIES:
            raise exchange.ExchangeError('invalid_entries')
        priority = data.get('priority', 0)
        if type(priority) not in (int, float) or not -1000000 <= priority <= 1000000 or not math.isfinite(priority):
            raise exchange.ExchangeError('invalid_priority')
        if data.get('language', 'en') not in ('sk', 'en'):
            raise exchange.ExchangeError('invalid_language')
        if not isinstance(data.get('pack_id', data['name']), str) or not exchange.NAME.fullmatch(data.get('pack_id', data['name'])):
            raise exchange.ExchangeError('invalid_pack_id')
        if 'meta' in data and not isinstance(data['meta'], dict):
            raise exchange.ExchangeError('invalid_meta')
        if not isinstance(data.get('tags', []), list) or not all(isinstance(t, str) for t in data.get('tags', [])):
            raise exchange.ExchangeError('invalid_tags')
        for entry in data['entries'].values():
            if isinstance(entry, dict) and entry.get('format') == exchange.FORMAT:
                exchange.validate(entry)
            elif isinstance(entry, dict) and ('schema_version' in entry or 'graph' in entry):
                self._validate_school_graph(entry)
        if data.get('pack_type') == exchange.FORMAT:
            if data.get('language') not in ('sk', 'en'):
                raise exchange.ExchangeError('missing_exchange_language')
            key = 'kg.exchange.' + data['language']
            if set(data['entries']) != {key}:
                raise exchange.ExchangeError('invalid_exchange_entry')
            package = data['entries'][key]
            exchange.validate(package)
            if package['language'] != data['language'] or data['name'] != 'sirius_exchange_' + data['language']:
                raise exchange.ExchangeError('exchange_language_mismatch')
        supplied = data.get('checksum')
        if supplied not in (None, 'auto') and (not isinstance(supplied, str) or supplied != self._compute_checksum(data)):
            raise exchange.ExchangeError('pack_checksum_mismatch')
        if len(exchange.canonical(data)) > exchange.MAX_BYTES:
            raise exchange.ExchangeError('size_limit')

    @staticmethod
    def _validate_school_graph(kg):
        if type(kg.get('schema_version')) is not int or kg['schema_version'] != 1:
            raise exchange.ExchangeError('unsupported_school_schema')
        if not all(isinstance(kg.get(k), dict) for k in ('graph', 'entities', 'relations', 'sources', 'lexicon')):
            raise exchange.ExchangeError('invalid_school_graph')
        nodes, edges = kg['graph'].get('nodes'), kg['graph'].get('edges')
        if not isinstance(nodes, list) or not isinstance(edges, list) or len(nodes) > exchange.MAX_ENTITIES or len(edges) > exchange.MAX_EDGES:
            raise exchange.ExchangeError('invalid_school_nodes')
        if any(type(n) is not int or n <= 0 for n in nodes) or len(nodes) != len(set(nodes)):
            raise exchange.ExchangeError('duplicate_or_invalid_node')
        entities, relations, sources = kg['entities'], kg['relations'], kg['sources']
        if set(entities) != {str(n) for n in nodes}:
            raise exchange.ExchangeError('node_entity_mismatch')
        for table in (entities, relations, sources):
            if not all(k.isdigit() and isinstance(v, str) and v.strip() for k, v in table.items()):
                raise exchange.ExchangeError('invalid_school_table')
        if len(set(relations.values())) != len(relations):
            raise exchange.ExchangeError('duplicate_relation_label')
        for edge in edges:
            if not isinstance(edge, dict) or not all(type(edge.get(k)) is int for k in ('source', 'target', 'rel', 'provenance')):
                raise exchange.ExchangeError('invalid_school_edge')
            if str(edge['source']) not in entities or str(edge['target']) not in entities or str(edge['rel']) not in relations or str(edge['provenance']) not in sources:
                raise exchange.ExchangeError('dangling_school_edge')
        for alias, ids in kg['lexicon'].items():
            if not alias.strip() or not isinstance(ids, list) or not ids or any(type(i) is not int or str(i) not in entities for i in ids) or len(ids) != len(set(ids)):
                raise exchange.ExchangeError('invalid_lexicon')

    def _apply_metadata_defaults(self, data):
        for key, value in [('priority', 0), ('pack_type', 'static'), ('language', 'en'), ('tags', []), ('pack_id', data['name'])]:
            data.setdefault(key, value)
        data['entries_count'] = len(data['entries'])
        data['checksum'] = self._compute_checksum(data)

    def _compute_checksum(self, data):
        return hashlib.sha256(json.dumps(data['entries'], sort_keys=True, allow_nan=False).encode('utf-8')).hexdigest()

    def reload(self, name):
        try:
            with self._lock:
                candidate = self._read(name)
                self.cache[name] = candidate
                return copy.deepcopy(candidate)
        except (OSError, ValueError, TypeError, RecursionError):
            return None  # preserve previous validated in-memory data

    def reload_all(self):
        return [self.reload(name) for name in self.list_packs()]

    def preview_exchange(self, package):
        try:
            info = exchange.preview(package)
            with self._lock:
                old = self.load('sirius_exchange_' + package['language'])
                info['previous_checksum'] = old['entries']['kg.exchange.' + package['language']]['checksum'] if old else None
            return info
        except (ValueError, TypeError, KeyError) as exc:
            return {'status': 'error', 'reason': str(exc)}

    @staticmethod
    def _atomic_write(path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix='.sirius-', suffix='.tmp', dir=path.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def import_exchange(self, package, *, approved=False, expected_checksum=None, expected_previous_checksum=None):
        try:
            package = copy.deepcopy(package)
            exchange.require_approval(package, approved, expected_checksum)
            candidate = exchange.to_pack(package)
            self._validate(candidate); self._apply_metadata_defaults(candidate)
            name = candidate['name']
            with self._lock:
                path = self._path(name)
                previous = self._read(name) if path.exists() else None
                old = previous['entries']['kg.exchange.' + package['language']] if previous else None
                digest = old['checksum'] if old else None
                if digest == package['checksum']:
                    return dict(exchange.preview(package), status='unchanged')
                if old and old['graph_id'] != package['graph_id']:
                    raise exchange.ExchangeError('graph_identity_conflict')
                if digest != expected_previous_checksum:
                    raise exchange.ExchangeError('previous_version_conflict')
                if previous is not None:
                    backup = path.with_suffix('.previous')
                    if backup.is_symlink():
                        raise exchange.ExchangeError('backup_path_escape')
                    self._atomic_write(backup, exchange.canonical(previous))
                self._atomic_write(path, exchange.canonical(candidate))
                self.cache[name] = candidate
            return dict(exchange.preview(package), status='imported')
        except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
            return {'status': 'error', 'reason': str(exc)}

    import_pack = import_exchange

    def export_exchange(self, language):
        if language not in ('sk', 'en'):
            raise exchange.ExchangeError('invalid_language')
        pack = self.load('sirius_exchange_' + language)
        if not pack:
            raise exchange.ExchangeError('exchange_pack_unavailable')
        return copy.deepcopy(exchange.validate(pack['entries']['kg.exchange.' + language]))

    def export_bundled_exchange(self, pack_name, entry_key, graph_id):
        pack = self.load(pack_name)
        if not pack or entry_key not in pack['entries']:
            raise exchange.ExchangeError('native_graph_unavailable')
        self._validate_school_graph(pack['entries'][entry_key])
        return exchange.from_school_pack(pack, entry_key, graph_id)

    def restore_previous(self, language, *, approved=False, expected_checksum=None, expected_previous_checksum=None):
        try:
            if language not in ('sk', 'en'):
                raise exchange.ExchangeError('invalid_language')
            with self._lock:
                path = self._path('sirius_exchange_' + language).with_suffix('.previous')
                if path.is_symlink() or path.stat().st_size > exchange.MAX_BYTES:
                    raise exchange.ExchangeError('invalid_backup')
                pack = exchange.strict_json(path.read_bytes()); self._validate(pack)
                return self.import_exchange(pack['entries']['kg.exchange.' + language], approved=approved,
                    expected_checksum=expected_checksum, expected_previous_checksum=expected_previous_checksum)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            return {'status': 'error', 'reason': str(exc)}

    def query_knowledge(self, entity, relation, language='sk'):
        if language not in ('sk', 'en'):
            return {'status': 'error', 'reason': 'invalid_language'}
        name = 'sirius_exchange_' + language
        with self._lock:
            if name not in self.cache and self.load(name) is None:
                return {'status': 'not_found'}
            return exchange.query(self.cache[name]['entries']['kg.exchange.' + language], entity, relation)

    def get_info(self):
        return {'pack_manager_version': self.PACK_MANAGER_VERSION, 'base_path': self.base_path, 'cached_packs': list(self.cache)}
