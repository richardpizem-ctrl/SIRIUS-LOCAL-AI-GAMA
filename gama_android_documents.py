"""Android Storage Access Framework adapter. Native calls are lazy and injectable.

The system grants read access to the selected document. We copy bounded bytes,
close the descriptor, and import into app-private storage after confirmation.
No broad storage permission, URI persistence or network client is used here.
"""
import os
import secrets
from threading import Thread
from sirius_knowledge_exchange import MAX_BYTES, ExchangeError


def read_bounded(stream, limit=MAX_BYTES):
    raw = stream.read(limit + 1)
    if not isinstance(raw, bytes):
        raise ExchangeError('invalid_document_bytes')
    if len(raw) > limit:
        raise ExchangeError('size_limit')
    return raw


class AndroidDocumentPicker:
    def __init__(self, schedule, selected, failed, *, bindings=None, autoclass=None,
                 run_ui=None, start_worker=None):
        if bindings is None:
            from android import activity
            bindings = activity
        if autoclass is None:
            from jnius import autoclass
        if run_ui is None:
            from android.runnable import run_on_ui_thread
            run_ui = lambda callback: run_on_ui_thread(callback)()
        self.bindings, self.autoclass, self.run_ui = bindings, autoclass, run_ui
        self.schedule, self.selected, self.failed = schedule, selected, failed
        self.start_worker = start_worker or (lambda callback: Thread(target=callback, daemon=True).start())
        self.generation = 0
        self.request_code = None
        self.busy = False
        self.receiving = False
        self.closed = False
        self.bindings.bind(on_activity_result=self._on_result)

    def open(self):
        if self.closed or self.busy:
            raise ExchangeError('picker_unavailable')
        self.generation += 1
        token = self.generation
        previous_code = self.request_code
        while self.request_code is None or self.request_code == previous_code:
            self.request_code = secrets.randbelow(65534) + 1
        self.busy = True
        self.receiving = False
        def launch():
            if self.closed or token != self.generation:
                return
            try:
                Intent = self.autoclass('android.content.Intent')
                activity = self.autoclass('org.kivy.android.PythonActivity').mActivity
                intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                # Some Android file managers label JSON as text/plain or binary;
                # validate the bytes, not a provider-supplied filename/MIME type.
                intent.setType('*/*')
                intent.putExtra(Intent.EXTRA_LOCAL_ONLY, True)
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                activity.startActivityForResult(intent, self.request_code)
            except Exception:
                self._error(token, 'picker_launch_failed')
        self.run_ui(launch)

    def _deliver(self, token, raw, name):
        def callback():
            if self.closed or token != self.generation:
                return
            self.busy = False
            self.selected(raw, name)
        self.schedule(callback)

    def _error(self, token, reason):
        def callback():
            if self.closed or token != self.generation:
                return
            self.busy = False
            self.failed(reason)
        self.schedule(callback)

    def _on_result(self, request_code, result_code, data):
        if self.closed or not self.busy or self.receiving or request_code != self.request_code:
            return
        self.receiving = True
        token = self.generation
        if result_code != -1:
            self._deliver(token, None, '')
            return
        try:
            uri = data.getData() if data is not None else None
            text = str(uri.toString()) if uri is not None else ''
            if not text.startswith('content://'):
                raise ExchangeError('invalid_document_uri')
        except Exception:
            self._error(token, 'invalid_document_uri')
            return
        def read_document():
            descriptor = None
            try:
                Uri = self.autoclass('android.net.Uri')
                activity = self.autoclass('org.kivy.android.PythonActivity').mActivity
                resolver = activity.getContentResolver()
                descriptor = resolver.openFileDescriptor(Uri.parse(text), 'r')
                if descriptor is None:
                    raise ExchangeError('document_unavailable')
                # Duplicate the OS descriptor so Python owns only its own handle.
                # Works for local SAF documents and streams, without resolving paths.
                with os.fdopen(os.dup(descriptor.getFd()), 'rb') as stream:
                    raw = read_bounded(stream)
                self._deliver(token, raw, 'Vybraný lokálny balík')
            except Exception as exc:
                reason = str(exc) if isinstance(exc, ExchangeError) else 'document_read_failed'
                self._error(token, reason)
            finally:
                if descriptor is not None:
                    try:
                        descriptor.close()
                    except Exception:
                        pass
        self.start_worker(read_document)

    def close(self):
        if not self.closed:
            self.closed = True
            self.generation += 1
            self.busy = False
            self.bindings.unbind(on_activity_result=self._on_result)
